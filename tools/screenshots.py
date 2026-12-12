"""Erzeugt die Screenshots für die README (docs/screenshots/*.png).

Aufruf (Windows):  make_screenshots.bat
Startet keinen Hotkey und lädt kein Modell – zeigt nur die Fenster und speichert sie.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "docs" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)

from PySide6.QtCore import Qt, QTimer, QRect, QPoint
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QPixmap, QFont
from PySide6.QtWidgets import QApplication, QLabel

app = QApplication(sys.argv)

from config import Config
from engine import DictationEngine
from settings_window import SettingsWindow
from about_dialog import AboutDialog
from overlay import RecordingOverlay

HOME = str(Path.home())


def anonymize(widget):
    """Benutzernamen aus Pfaden entfernen (Screenshots landen öffentlich auf GitHub)."""
    for lbl in widget.findChildren(QLabel):
        t = lbl.text()
        if HOME in t:
            lbl.setText(t.replace(HOME, r"C:\Users\Benutzer"))


def save(widget, name):
    widget.adjustSize()
    app.processEvents()
    pm = widget.grab()
    pm.save(str(OUT / name))
    print("gespeichert:", OUT / name)


cfg = Config()
# Für die README Standardwerte zeigen statt der persönlichen Einstellungen (nicht gespeichert)
from config import DEFAULTS
for k, v in DEFAULTS.items():
    if k not in ("model_size",):
        cfg.set(k, v)
cfg.set("model_size", "small")
engine = DictationEngine(cfg)          # kein start_hotkey / kein Modell-Laden

w = SettingsWindow(cfg, engine)
w.set_status("Bereit")
w.show()
app.processEvents()
save(w, "einstellungen.png")

d = AboutDialog(cfg, w)
anonymize(d)
d.show()
app.processEvents()
save(d, "info.png")
d.close()

# Aufnahme-Overlay auf einem dunklen "Bildschirm"-Ausschnitt zeigen
ov = RecordingOverlay()
ov._pulse = 0.7
ov.show()
app.processEvents()
ov_pm = ov.grab()
bg = QPixmap(420, 220)
p = QPainter(bg)
g = QLinearGradient(0, 0, 420, 220)
g.setColorAt(0, QColor("#1f2937"))
g.setColorAt(1, QColor("#374151"))
p.fillRect(bg.rect(), g)
p.setPen(QColor("#e5e7eb"))
f = QFont()
f.setPointSize(11)
p.setFont(f)
p.drawText(QRect(20, 150, 260, 60), Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap,
           "Während der Aufnahme erscheint oben am Bildschirm das pulsierende Mikrofon.")
p.drawPixmap(QPoint(285, 50), ov_pm)
p.end()
bg.save(str(OUT / "aufnahme-overlay.png"))
print("gespeichert:", OUT / "aufnahme-overlay.png")
ov.hide_overlay()

w.hide()
QTimer.singleShot(0, app.quit)
app.exec()
print("FERTIG")
