"""Info-Fenster: Version, GitHub-Link, Modell und Protokollpfad."""
import os
import platform
import sys

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QApplication,
)

from config import LOG_FILE, CONFIG_DIR
from tray_icon import make_icon
from transcribe import MODEL_CACHE, installed_model_path
from version import APP_NAME, VERSION, AUTHOR, GITHUB_URL, DESCRIPTION


def version_text(config=None):
    """Kurzfassung zum Kopieren, z. B. für Fehlermeldungen auf GitHub."""
    lines = [
        f"{APP_NAME} {VERSION}",
        f"Windows {platform.release()} ({platform.version()})",
        f"Python {platform.python_version()}",
    ]
    try:
        import PySide6
        lines.append(f"PySide6 {PySide6.__version__}")
    except Exception:
        pass
    try:
        import faster_whisper
        lines.append(f"faster-whisper {getattr(faster_whisper, '__version__', '?')}")
    except Exception:
        pass
    try:
        import ctranslate2
        lines.append(f"ctranslate2 {ctranslate2.__version__}")
    except Exception:
        pass
    if config is not None:
        lines.append(f"Modell: {config.get('model_size')} / Sprache: {config.get('language')} "
                     f"/ Recheneinheit: {config.get('device')}")
    return "\n".join(lines)


class AboutDialog(QDialog):
    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle(f"Über {APP_NAME}")
        self.setWindowIcon(make_icon("idle"))
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)

        head = QHBoxLayout()
        icon = QLabel()
        icon.setPixmap(make_icon("idle").pixmap(64, 64))
        head.addWidget(icon)
        title = QLabel(
            f"<div style='font-size:18pt; font-weight:bold'>{APP_NAME}</div>"
            f"<div style='font-size:11pt'>Version {VERSION}</div>"
            f"<div style='color:gray'>{DESCRIPTION}</div>"
        )
        head.addWidget(title, 1)
        layout.addLayout(head)

        model = config.get("model_size") if config else "–"
        model_state = "installiert" if config and installed_model_path(model) else "noch nicht installiert"
        info = QLabel(
            f"<p>Entwickelt von {AUTHOR}.</p>"
            f"<p><b>GitHub:</b> <a href='{GITHUB_URL}'>{GITHUB_URL}</a><br>"
            f"Dort gibt es Updates (unter „Releases“), den Quellcode und die Möglichkeit, Fehler zu melden („Issues“).</p>"
            f"<p><b>Sprachmodell:</b> {model} ({model_state})<br>"
            f"<b>Einstellungen:</b> {CONFIG_DIR}<br>"
            f"<b>Modelle:</b> {MODEL_CACHE}<br>"
            f"<b>Protokoll:</b> {LOG_FILE}</p>"
            f"<p style='color:gray'>Die Spracherkennung läuft vollständig lokal auf diesem PC – "
            f"es werden keine Aufnahmen ins Internet gesendet.</p>"
        )
        info.setTextFormat(Qt.RichText)
        info.setOpenExternalLinks(True)
        info.setTextInteractionFlags(Qt.TextBrowserInteraction)
        info.setWordWrap(True)
        layout.addWidget(info)

        btns = QHBoxLayout()
        gh_btn = QPushButton("GitHub öffnen")
        gh_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(GITHUB_URL)))
        copy_btn = QPushButton("Versionsinfo kopieren")
        copy_btn.setToolTip("Für Fehlermeldungen: kopiert Version und Systemdaten in die Zwischenablage")
        copy_btn.clicked.connect(self._copy)
        self.copied = QLabel("")
        self.copied.setStyleSheet("color: green;")
        close_btn = QPushButton("Schließen")
        close_btn.setDefault(True)
        close_btn.clicked.connect(self.accept)
        btns.addWidget(gh_btn)
        btns.addWidget(copy_btn)
        btns.addWidget(self.copied)
        btns.addStretch()
        btns.addWidget(close_btn)
        layout.addLayout(btns)

    def _copy(self):
        QApplication.clipboard().setText(version_text(self.config))
        self.copied.setText("✓ kopiert")
