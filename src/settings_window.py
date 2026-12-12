"""Einstellungsfenster: Mikrofon, Modell, Hotkey, Autostart, Mikrofontest."""
import os
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QComboBox,
    QCheckBox, QPushButton, QProgressBar, QGroupBox, QSpinBox, QLineEdit,
    QMessageBox,
)

import audio
import output
from about_dialog import AboutDialog
from config import LOG_FILE
from version import APP_NAME, VERSION
from hotkey_edit import HotkeyEdit
from transcribe import installed_model_path

MODEL_CHOICES = [
    ("tiny", "Tiny – schnellstes, geringste Genauigkeit"),
    ("base", "Base – schnell"),
    ("small", "Small – gute Balance (empfohlen)"),
    ("medium", "Medium – genauer, langsamer"),
    ("large-v3", "Large v3 – beste Genauigkeit, am langsamsten"),
]

LANGUAGES = [
    ("de", "Deutsch"),
    ("en", "Englisch"),
    ("fr", "Französisch"),
    ("es", "Spanisch"),
    ("it", "Italienisch"),
    ("auto", "Automatisch erkennen"),
]

_SAFE_SINGLE_KEYS = {f"f{i}" for i in range(1, 25)} | {"pause", "scroll_lock", "insert"}


class SettingsWindow(QWidget):
    def __init__(self, config, engine):
        super().__init__()
        self.config = config
        self.engine = engine
        self.setWindowTitle(f"{APP_NAME} {VERSION} – Einstellungen")
        self.setMinimumWidth(480)

        self._level_meter = None
        self._level_timer = QTimer(self)
        self._level_timer.timeout.connect(self._update_level)

        self._build_ui()
        self._load_values()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        # Status
        top = QHBoxLayout()
        self.status_label = QLabel("Status: –")
        self.status_label.setStyleSheet("font-weight: bold;")
        top.addWidget(self.status_label, 1)
        ver = QLabel(f"Version {VERSION}")
        ver.setStyleSheet("color: gray;")
        top.addWidget(ver)
        layout.addLayout(top)

        # --- Mikrofon ---
        mic_box = QGroupBox("Mikrofon")
        mic_layout = QVBoxLayout(mic_box)
        form = QFormLayout()
        self.device_combo = QComboBox()
        form.addRow("Eingabegerät:", self.device_combo)
        mic_layout.addLayout(form)

        test_layout = QHBoxLayout()
        self.test_btn = QPushButton("Mikrofontest starten")
        self.test_btn.setCheckable(True)
        self.test_btn.toggled.connect(self._toggle_mic_test)
        self.level_bar = QProgressBar()
        self.level_bar.setRange(0, 100)
        self.level_bar.setTextVisible(False)
        test_layout.addWidget(self.test_btn)
        test_layout.addWidget(self.level_bar, 1)
        mic_layout.addLayout(test_layout)
        self.test_hint = QLabel("Sprich ins Mikrofon – der Balken sollte ausschlagen.")
        self.test_hint.setStyleSheet("color: gray;")
        mic_layout.addWidget(self.test_hint)
        layout.addWidget(mic_box)

        # --- Erkennung ---
        rec_box = QGroupBox("Spracherkennung")
        rec_form = QFormLayout(rec_box)
        self.model_combo = QComboBox()
        rec_form.addRow("Modell:", self.model_combo)
        self.model_hint = QLabel("")
        self.model_hint.setStyleSheet("color: gray;")
        self.model_hint.setWordWrap(True)
        rec_form.addRow("", self.model_hint)
        self.model_combo.currentIndexChanged.connect(self._update_model_hint)

        self.lang_combo = QComboBox()
        for val, label in LANGUAGES:
            self.lang_combo.addItem(label, val)
        rec_form.addRow("Sprache:", self.lang_combo)

        self.device_compute = QComboBox()
        for val, label in [("auto", "Automatisch"), ("cpu", "CPU"), ("cuda", "Grafikkarte (CUDA)")]:
            self.device_compute.addItem(label, val)
        rec_form.addRow("Recheneinheit:", self.device_compute)

        self.prompt_edit = QLineEdit()
        self.prompt_edit.setPlaceholderText("z. B. Firmennamen, Fachwörter, Personennamen …")
        self.prompt_edit.setToolTip(
            "Fachbegriffe und Namen, die oft vorkommen. Whisper schreibt sie dann richtig."
        )
        rec_form.addRow("Fachbegriffe:", self.prompt_edit)
        layout.addWidget(rec_box)

        # --- Hotkey ---
        hk_box = QGroupBox("Hotkey")
        hk_form = QFormLayout(hk_box)
        self.hotkey_edit = HotkeyEdit()
        hk_form.addRow("Aufnahme-Taste:", self.hotkey_edit)
        self.hotkey_mode = QComboBox()
        self.hotkey_mode.addItem("Umschalten (1x drücken = Start, erneut = Stopp)", "toggle")
        self.hotkey_mode.addItem("Gedrückt halten", "hold")
        hk_form.addRow("Modus:", self.hotkey_mode)
        layout.addWidget(hk_box)

        # --- Ausgabe ---
        out_box = QGroupBox("Textausgabe")
        out_layout = QVBoxLayout(out_box)
        self.type_check = QCheckBox("Text ins aktive Fenster einfügen")
        method_layout = QHBoxLayout()
        method_layout.addWidget(QLabel("Methode:"))
        self.method_combo = QComboBox()
        self.method_combo.addItem("Einfügen über Zwischenablage (schnell, empfohlen)", "paste")
        self.method_combo.addItem("Zeichen für Zeichen tippen", "type")
        self.method_combo.currentIndexChanged.connect(self._update_enabled)
        self.type_check.toggled.connect(self._update_enabled)
        method_layout.addWidget(self.method_combo, 1)
        self.clip_check = QCheckBox("Erkannten Text danach in der Zwischenablage behalten")
        self.period_check = QCheckBox("Schlusspunkt automatisch entfernen")
        delay_layout = QHBoxLayout()
        delay_layout.addWidget(QLabel("Tippverzögerung (ms/Zeichen):"))
        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(0, 100)
        delay_layout.addWidget(self.delay_spin)
        delay_layout.addStretch()
        out_layout.addWidget(self.type_check)
        out_layout.addLayout(method_layout)
        out_layout.addLayout(delay_layout)
        out_layout.addWidget(self.clip_check)
        out_layout.addWidget(self.period_check)
        layout.addWidget(out_box)

        # --- Allgemein ---
        gen_box = QGroupBox("Allgemein")
        gen_layout = QVBoxLayout(gen_box)
        self.autostart_check = QCheckBox("Mit Windows starten (Autostart)")
        self.sound_check = QCheckBox("Akustisches Signal bei Start/Stopp")
        gen_layout.addWidget(self.autostart_check)
        gen_layout.addWidget(self.sound_check)
        layout.addWidget(gen_box)

        # --- Buttons ---
        btn_layout = QHBoxLayout()
        self.info_btn = QPushButton("ⓘ Info")
        self.info_btn.setToolTip(f"Version {VERSION}, GitHub-Link und Hilfe")
        self.info_btn.clicked.connect(self.show_about)
        btn_layout.addWidget(self.info_btn)
        self.log_btn = QPushButton("Protokoll öffnen")
        self.log_btn.clicked.connect(self._open_log)
        btn_layout.addWidget(self.log_btn)
        btn_layout.addStretch()
        self.save_info = QLabel("")
        self.save_info.setStyleSheet("color: green;")
        btn_layout.addWidget(self.save_info)
        self.save_btn = QPushButton("Speichern")
        self.save_btn.setDefault(True)
        self.save_btn.clicked.connect(self._save)
        self.close_btn = QPushButton("Schließen")
        self.close_btn.clicked.connect(self.close)  # über closeEvent -> stoppt Mikrofontest
        btn_layout.addWidget(self.save_btn)
        btn_layout.addWidget(self.close_btn)
        layout.addLayout(btn_layout)

    # ----- Werte -----
    def _populate_devices(self):
        current = self.config.get("input_device_name")
        self.device_combo.clear()
        self.device_combo.addItem("Standardmikrofon (Windows)", None)
        for _idx, name in audio.list_input_devices():
            self.device_combo.addItem(name, name)
        if current and self.device_combo.findData(current) < 0:
            self.device_combo.addItem(f"{current} (nicht angeschlossen)", current)
        self._select_data(self.device_combo, current)

    def _populate_models(self):
        current = self.model_combo.currentData() or self.config.get("model_size")
        self.model_combo.blockSignals(True)
        self.model_combo.clear()
        for val, label in MODEL_CHOICES:
            mark = "  ✓ installiert" if installed_model_path(val) else ""
            self.model_combo.addItem(label + mark, val)
        self._select_data(self.model_combo, current)
        self.model_combo.blockSignals(False)
        self._update_model_hint()

    def _update_model_hint(self):
        val = self.model_combo.currentData()
        missing = bool(val) and not installed_model_path(val)
        self.model_hint.setText(
            "Dieses Modell ist noch nicht installiert und wird beim Speichern "
            "einmalig aus dem Internet geladen." if missing else ""
        )
        self.model_hint.setVisible(missing)

    def _load_values(self):
        c = self.config
        self._populate_devices()
        self._populate_models()
        self._select_data(self.lang_combo, c.get("language"))
        self._select_data(self.device_compute, c.get("device"))
        self.prompt_edit.setText(c.get("initial_prompt") or "")
        self.hotkey_edit.set_value(c.get("hotkey"))
        self._select_data(self.hotkey_mode, c.get("hotkey_mode"))
        self.type_check.setChecked(c.get("type_text"))
        self._select_data(self.method_combo, c.get("insert_method"))
        self.clip_check.setChecked(c.get("copy_to_clipboard"))
        self.period_check.setChecked(c.get("remove_trailing_period"))
        self.delay_spin.setValue(c.get("typing_delay_ms"))
        self.autostart_check.setChecked(output.is_autostart_enabled())
        self.sound_check.setChecked(c.get("play_sound"))
        self._update_enabled()

    def _update_enabled(self):
        inserting = self.type_check.isChecked()
        self.method_combo.setEnabled(inserting)
        self.delay_spin.setEnabled(inserting and self.method_combo.currentData() == "type")

    @staticmethod
    def _select_data(combo, value):
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def showEvent(self, event):
        # Geräteliste/Modellstatus aktualisieren (z. B. Headset neu eingesteckt)
        if not self.test_btn.isChecked():
            self._populate_devices()
        self._populate_models()
        self.save_info.setText("")
        super().showEvent(event)

    # ----- Mikrofontest -----
    def _toggle_mic_test(self, on):
        if on:
            self.test_btn.setText("Mikrofontest stoppen")
            idx = audio.resolve_device(self.device_combo.currentData())
            self._level_meter = audio.LevelMeter(device_index=idx)
            try:
                self._level_meter.start()
                self._level_timer.start(50)
            except Exception as e:
                self._level_meter = None
                self.test_btn.setChecked(False)
                QMessageBox.warning(self, "Fehler", f"Mikrofon konnte nicht geöffnet werden:\n{e}")
        else:
            self.test_btn.setText("Mikrofontest starten")
            self._level_timer.stop()
            if self._level_meter:
                self._level_meter.stop()
                self._level_meter = None
            self.level_bar.setValue(0)

    def _update_level(self):
        if self._level_meter:
            self.level_bar.setValue(int(self._level_meter.level() * 100))

    def set_status(self, text):
        self.status_label.setText(f"Status: {text}")

    def show_about(self):
        AboutDialog(self.config, self).exec()

    def _open_log(self):
        try:
            if LOG_FILE.exists() and sys.platform == "win32":
                os.startfile(str(LOG_FILE))
            else:
                QMessageBox.information(self, "Protokoll", f"Noch kein Protokoll vorhanden:\n{LOG_FILE}")
        except Exception as e:
            QMessageBox.warning(self, "Protokoll", f"Konnte Protokoll nicht öffnen:\n{e}")

    # ----- Speichern -----
    def _validate_hotkey(self, hk):
        parts = hk.split("+")
        has_modifier = any(p in ("ctrl", "alt", "win") for p in parts[:-1])
        if not has_modifier and parts[-1] not in _SAFE_SINGLE_KEYS:
            QMessageBox.warning(
                self, "Hotkey",
                "Bitte eine Kombination mit Strg, Alt oder Win wählen (z. B. Strg+Alt+Leertaste) "
                "oder eine F-Taste.\n\nEine einzelne Taste würde bei jedem normalen Tippen "
                "die Aufnahme auslösen.",
            )
            return False
        return True

    def _save(self):
        c = self.config
        hk = self.hotkey_edit.value().strip() or "ctrl+alt+space"
        if not self._validate_hotkey(hk):
            return

        reload_model = (
            c.get("model_size") != self.model_combo.currentData()
            or c.get("device") != self.device_compute.currentData()
        )

        if self.test_btn.isChecked():
            self.test_btn.setChecked(False)

        c.set("input_device_name", self.device_combo.currentData())
        c.set("input_device_index", None)
        c.set("model_size", self.model_combo.currentData())
        c.set("language", self.lang_combo.currentData())
        c.set("device", self.device_compute.currentData())
        c.set("initial_prompt", self.prompt_edit.text().strip())
        c.set("hotkey", hk)
        c.set("hotkey_mode", self.hotkey_mode.currentData())
        c.set("type_text", self.type_check.isChecked())
        c.set("insert_method", self.method_combo.currentData())
        c.set("copy_to_clipboard", self.clip_check.isChecked())
        c.set("remove_trailing_period", self.period_check.isChecked())
        c.set("typing_delay_ms", self.delay_spin.value())
        c.set("play_sound", self.sound_check.isChecked())
        c.set("autostart", self.autostart_check.isChecked())
        try:
            c.save()
        except Exception as e:
            QMessageBox.warning(self, "Fehler", f"Einstellungen konnten nicht gespeichert werden:\n{e}")
            return

        output.set_autostart(self.autostart_check.isChecked())
        self.engine.reload_settings(reload_model=reload_model)
        self.save_info.setText("✓ Gespeichert")
        QTimer.singleShot(3000, lambda: self.save_info.setText(""))

    def _stop_test(self):
        if self.test_btn.isChecked():
            self.test_btn.setChecked(False)

    def hideEvent(self, event):
        self._stop_test()
        super().hideEvent(event)

    def closeEvent(self, event):
        # Fenster nur verstecken statt schließen – App läuft im Tray weiter
        self._stop_test()
        event.ignore()
        self.hide()
