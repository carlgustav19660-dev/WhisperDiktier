"""Diktier-Engine: verbindet Hotkey, Aufnahme, Whisper und Textausgabe.

Der globale Hotkey meldet sich aus einem eigenen pynput-Thread. Damit nichts
gleichzeitig aus zwei Threads an Aufnahme und Qt-Objekten dreht, werden alle
Hotkey-Ereignisse per Signal in den Qt-Hauptthread weitergereicht.
"""
import logging
import threading

from PySide6.QtCore import QObject, Signal, QThread, QTimer, Qt

from audio import Recorder, resolve_device
from transcribe import Transcriber
import output

log = logging.getLogger(__name__)


class TranscribeWorker(QThread):
    """Transkribiert eine Audioaufnahme im Hintergrund."""
    finished_text = Signal(str)
    error = Signal(str)

    def __init__(self, transcriber, audio):
        super().__init__()
        self.transcriber = transcriber
        self.audio = audio

    def run(self):
        try:
            text = self.transcriber.transcribe(self.audio)
            self.finished_text.emit(text)
        except Exception as e:
            log.exception("Erkennung fehlgeschlagen")
            self.error.emit(f"Erkennung fehlgeschlagen: {e}")


class ModelLoader(QThread):
    """Lädt das Whisper-Modell beim Start im Hintergrund."""
    loaded = Signal()
    error = Signal(str)

    def __init__(self, transcriber):
        super().__init__()
        self.transcriber = transcriber

    def run(self):
        try:
            self.transcriber.load()
            self.loaded.emit()
        except Exception as e:
            log.exception("Modell konnte nicht geladen werden")
            self.error.emit(
                f"Sprachmodell konnte nicht geladen werden: {e}\n"
                "Ist das Modell installiert bzw. eine Internetverbindung vorhanden?"
            )


class DictationEngine(QObject):
    """Steuert den gesamten Diktierablauf."""
    status_changed = Signal(str)       # "recording", "transcribing", "loading", "ready", "error"
    text_ready = Signal(str)
    error = Signal(str)

    # interne Signale: pynput-Thread -> Qt-Hauptthread
    _hk_toggle = Signal()
    _hk_press = Signal()
    _hk_release = Signal()

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.transcriber = self._new_transcriber()
        self.recorder = None
        self._hotkey_listener = None
        self._recording = False
        self._workers = []
        self._loader = None

        self._hk_toggle.connect(self.toggle_recording, Qt.QueuedConnection)
        self._hk_press.connect(self.start_recording, Qt.QueuedConnection)
        self._hk_release.connect(self.stop_recording, Qt.QueuedConnection)

        # Sicherheitsstopp, falls eine Aufnahme versehentlich weiterläuft
        self._max_timer = QTimer(self)
        self._max_timer.setSingleShot(True)
        self._max_timer.timeout.connect(self._on_max_duration)

    def _new_transcriber(self):
        return Transcriber(
            model_size=self.config.get("model_size"),
            device=self.config.get("device"),
            language=self.config.get("language"),
            initial_prompt=self.config.get("initial_prompt"),
        )

    # ----- Modell -----
    def start_loading_model(self):
        self.status_changed.emit("loading")
        self._loader = ModelLoader(self.transcriber)
        self._loader.loaded.connect(self._on_model_loaded)
        self._loader.error.connect(self._on_model_error)
        self._loader.start()

    def _on_model_loaded(self):
        if not self._recording:
            self.status_changed.emit("ready")

    def _on_model_error(self, msg):
        self.status_changed.emit("error")
        self.error.emit(msg)

    def reload_settings(self, reload_model=True):
        """Nach Einstellungsänderung neu konfigurieren.
        Das Modell wird nur neu geladen, wenn sich Modell/Recheneinheit geändert haben."""
        self.stop_hotkey()
        if reload_model:
            self.transcriber = self._new_transcriber()
            self.start_loading_model()
        else:
            self.transcriber.language = self.config.get("language")
            self.transcriber.initial_prompt = self.config.get("initial_prompt") or None
        self.start_hotkey()

    # ----- Hotkey -----
    def start_hotkey(self):
        self.stop_hotkey()
        try:
            from pynput import keyboard
            hotkey_str = self._to_pynput_hotkey(self.config.get("hotkey"))
            if self.config.get("hotkey_mode") == "hold":
                self._setup_hold_listener(hotkey_str)
            else:
                self._hotkey_listener = keyboard.GlobalHotKeys(
                    {hotkey_str: self._hk_toggle.emit}
                )
                self._hotkey_listener.start()
            log.info("Hotkey aktiv: %s (%s)", hotkey_str, self.config.get("hotkey_mode"))
        except Exception as e:
            log.exception("Hotkey konnte nicht registriert werden")
            self.error.emit(
                f"Hotkey '{self.config.get('hotkey')}' ist ungültig: {e}\n"
                "Bitte in den Einstellungen eine andere Tastenkombination wählen."
            )

    def _setup_hold_listener(self, hotkey_str):
        from pynput import keyboard
        combo = set(keyboard.HotKey.parse(hotkey_str))
        pressed = set()
        state = {"active": False}
        listener_ref = {}

        def on_press(key):
            k = listener_ref["l"].canonical(key)
            pressed.add(k)
            if combo.issubset(pressed) and not state["active"]:
                state["active"] = True
                self._hk_press.emit()

        def on_release(key):
            k = listener_ref["l"].canonical(key)
            pressed.discard(k)
            if k in combo and state["active"]:
                state["active"] = False
                self._hk_release.emit()

        listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        listener_ref["l"] = listener
        self._hotkey_listener = listener
        listener.start()

    def stop_hotkey(self):
        if self._hotkey_listener is not None:
            try:
                self._hotkey_listener.stop()
            except Exception:
                pass
            self._hotkey_listener = None

    @staticmethod
    def _to_pynput_hotkey(hotkey):
        """'ctrl+alt+space' -> '<ctrl>+<alt>+<space>' für pynput."""
        parts = []
        for p in (hotkey or "").lower().replace(" ", "").split("+"):
            if not p:
                continue
            if p in ("ctrl", "alt", "shift", "cmd", "win"):
                name = "cmd" if p == "win" else p
                parts.append(f"<{name}>")
            elif len(p) == 1:
                parts.append(p)
            else:
                parts.append(f"<{p}>")
        if not parts:
            raise ValueError("leere Tastenkombination")
        return "+".join(parts)

    # ----- Aufnahme (läuft immer im Qt-Hauptthread) -----
    def toggle_recording(self):
        if self._recording:
            self.stop_recording()
        else:
            self.start_recording()

    def start_recording(self):
        if self._recording:
            return
        device = resolve_device(
            self.config.get("input_device_name"),
            self.config.get("input_device_index"),
        )
        recorder = Recorder(device_index=device)
        try:
            recorder.start()
        except Exception as e:
            log.exception("Aufnahme konnte nicht gestartet werden")
            self.error.emit(f"Mikrofon konnte nicht geöffnet werden: {e}")
            return
        self.recorder = recorder
        self._recording = True
        self.status_changed.emit("recording")
        self._max_timer.start(int(self.config.get("max_record_seconds")) * 1000)
        if self.config.get("play_sound"):
            _beep(880, 80)

    def stop_recording(self):
        if not self._recording:
            return
        self._recording = False
        self._max_timer.stop()
        audio = self.recorder.stop() if self.recorder else None
        self.recorder = None
        if self.config.get("play_sound"):
            _beep(440, 80)
        self.status_changed.emit("transcribing")

        worker = TranscribeWorker(self.transcriber, audio)
        worker.finished_text.connect(self._on_text)
        worker.error.connect(self._on_worker_error)
        worker.finished.connect(lambda w=worker: self._cleanup_worker(w))
        self._workers.append(worker)
        worker.start()

    def _on_max_duration(self):
        if self._recording:
            log.warning("Maximale Aufnahmedauer erreicht – Aufnahme wird beendet")
            self.error.emit("Maximale Aufnahmedauer erreicht – Aufnahme wurde beendet.")
            self.stop_recording()

    def _cleanup_worker(self, worker):
        if worker in self._workers:
            self._workers.remove(worker)
        worker.deleteLater()

    def _on_worker_error(self, msg):
        if not self._recording:
            self.status_changed.emit("ready")
        self.error.emit(msg)

    def _on_text(self, text):
        if not self._recording:
            self.status_changed.emit("ready")
        if not text:
            return
        if self.config.get("remove_trailing_period") and text.endswith("."):
            text = text[:-1]
        if self.config.get("type_text"):
            threading.Thread(
                target=output.insert_text,
                kwargs=dict(
                    text=text,
                    method=self.config.get("insert_method"),
                    delay_ms=self.config.get("typing_delay_ms"),
                    keep_in_clipboard=self.config.get("copy_to_clipboard"),
                ),
                daemon=True,
            ).start()
        elif self.config.get("copy_to_clipboard"):
            output.copy_to_clipboard(text)
        self.text_ready.emit(text)

    def shutdown(self):
        self.stop_hotkey()
        self._max_timer.stop()
        if self.recorder:
            try:
                self.recorder.stop()
            except Exception:
                pass
            self.recorder = None
        self._recording = False


def _beep(freq, dur_ms):
    # winsound.Beep blockiert -> im Hintergrund abspielen
    def play():
        try:
            import winsound
            winsound.Beep(freq, dur_ms)
        except Exception:
            pass
    threading.Thread(target=play, daemon=True).start()
