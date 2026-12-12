"""WhisperDiktier – Hauptanwendung.

Läuft im Hintergrund mit Tray-Symbol. Klick aufs Symbol öffnet die Einstellungen.
Globaler Hotkey startet/stoppt das Diktieren; erkannter Text wird ins aktive
Fenster getippt.
"""
import logging
import sys
from logging.handlers import RotatingFileHandler

from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QMessageBox
from PySide6.QtGui import QAction

from config import Config, CONFIG_DIR, LOG_FILE
import output
from engine import DictationEngine
from settings_window import SettingsWindow
from tray_icon import make_icon
from overlay import RecordingOverlay
from about_dialog import AboutDialog
from version import APP_NAME, VERSION

log = logging.getLogger("main")

STATUS_TEXT = {
    "loading": "Modell wird geladen …",
    "ready": "Bereit",
    "idle": "Bereit",
    "recording": "Nimmt auf …",
    "transcribing": "Erkenne Text …",
    "error": "Fehler",
}

STATUS_ICON = {
    "loading": "busy",
    "ready": "idle",
    "idle": "idle",
    "recording": "recording",
    "transcribing": "busy",
    "error": "error",
}


class WhisperDiktierApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        self.app.setApplicationName(APP_NAME)
        self.app.setApplicationVersion(VERSION)

        self.config = Config()
        self.engine = DictationEngine(self.config)

        self.settings_window = SettingsWindow(self.config, self.engine)
        self.overlay = RecordingOverlay()

        self._build_tray()
        self._connect_engine()

        # Autostart-Eintrag mit Konfiguration abgleichen
        if self.config.get("autostart") and not output.is_autostart_enabled():
            output.set_autostart(True)

        # Engine starten
        self.engine.start_loading_model()
        self.engine.start_hotkey()

    def _build_tray(self):
        self.tray = QSystemTrayIcon(make_icon("busy"))
        self.tray.setToolTip(f"{APP_NAME} {VERSION} – wird gestartet …")

        # Menü und Aktionen an self binden, sonst kann der GC sie entfernen
        self.menu = QMenu()
        self.status_action = QAction("Status: startet …", self.menu)
        self.status_action.setEnabled(False)
        self.menu.addAction(self.status_action)
        self.menu.addSeparator()

        self.settings_action = QAction("Einstellungen öffnen", self.menu)
        self.settings_action.triggered.connect(self.show_settings)
        self.menu.addAction(self.settings_action)

        self.toggle_action = QAction("Diktat starten/stoppen", self.menu)
        self.toggle_action.triggered.connect(self.engine.toggle_recording)
        self.menu.addAction(self.toggle_action)

        self.about_action = QAction(f"Info (Version {VERSION}) …", self.menu)
        self.about_action.triggered.connect(self.show_about)
        self.menu.addAction(self.about_action)

        self.menu.addSeparator()
        self.quit_action = QAction("Beenden", self.menu)
        self.quit_action.triggered.connect(self.quit)
        self.menu.addAction(self.quit_action)

        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason):
        # Linksklick oder Doppelklick öffnet die Einstellungen
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.show_settings()

    def _connect_engine(self):
        self.engine.status_changed.connect(self._on_status)
        self.engine.text_ready.connect(self._on_text)
        self.engine.error.connect(self._on_error)

    def _on_status(self, status):
        text = STATUS_TEXT.get(status, status)
        self.tray.setIcon(make_icon(STATUS_ICON.get(status, "idle")))
        self.tray.setToolTip(f"{APP_NAME} {VERSION} – {text}")
        self.status_action.setText(f"Status: {text}")
        self.settings_window.set_status(text)
        # Aufnahme-Overlay nur während der Aufnahme anzeigen
        if status == "recording":
            self.overlay.show_overlay()
        else:
            self.overlay.hide_overlay()

    def _on_text(self, text):
        short = (text[:60] + "…") if len(text) > 60 else text
        self.tray.showMessage("WhisperDiktier", short, QSystemTrayIcon.Information, 2000)

    def _on_error(self, msg):
        self.tray.showMessage("WhisperDiktier – Fehler", msg, QSystemTrayIcon.Critical, 4000)

    def show_settings(self):
        self.settings_window.show()
        self.settings_window.raise_()
        self.settings_window.activateWindow()

    def show_about(self):
        if getattr(self, "_about", None) is not None and self._about.isVisible():
            self._about.raise_()
            self._about.activateWindow()
            return
        self._about = AboutDialog(self.config)
        self._about.show()
        self._about.raise_()
        self._about.activateWindow()

    def quit(self):
        log.info("Programm wird beendet")
        try:
            self.engine.shutdown()
        except Exception:
            pass
        try:
            self.overlay.hide_overlay()
        except Exception:
            pass
        self.tray.hide()
        self.app.quit()

    def run(self):
        # Hinweis falls kein Tray verfügbar
        if not QSystemTrayIcon.isSystemTrayAvailable():
            QMessageBox.warning(None, "WhisperDiktier",
                                "Kein System-Tray verfügbar. Das Fenster wird geöffnet.")
            self.show_settings()
        sys.exit(self.app.exec())


def _setup_logging():
    """Protokoll nach %APPDATA%\\WhisperDiktier\\log.txt – ohne Konsole sieht man
    Fehler sonst nirgends."""
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        root = logging.getLogger()
        root.setLevel(logging.INFO)
        root.addHandler(handler)
    except Exception:
        pass

    def excepthook(exc_type, exc, tb):
        logging.getLogger("unhandled").error("Unbehandelter Fehler", exc_info=(exc_type, exc, tb))
        sys.__excepthook__(exc_type, exc, tb)
    sys.excepthook = excepthook


def main():
    _setup_logging()
    log.info("%s %s startet", APP_NAME, VERSION)
    if not output.acquire_single_instance():
        # Läuft schon (z. B. per Autostart) -> nicht ein zweites Mal starten,
        # sonst würde jeder Text doppelt eingefügt.
        log.info("Läuft bereits – zweite Instanz beendet sich")
        app = QApplication(sys.argv)
        QMessageBox.information(
            None, "WhisperDiktier",
            "WhisperDiktier läuft bereits.\n\n"
            "Du findest es als Mikrofon-Symbol unten rechts in der Taskleiste "
            "(ggf. hinter dem Pfeil ^).",
        )
        return
    app = WhisperDiktierApp()
    app.run()


if __name__ == "__main__":
    main()
