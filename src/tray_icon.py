"""Erzeugt die Tray-Icons (Mikrofon) zur Laufzeit, je nach Status eingefärbt."""
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QBrush, QPen
from PySide6.QtCore import Qt, QRectF


def make_icon(state="idle"):
    """state: idle (grau/blau), recording (rot), busy (orange)."""
    colors = {
        "idle": QColor("#3b82f6"),
        "recording": QColor("#ef4444"),
        "busy": QColor("#f59e0b"),
        "error": QColor("#6b7280"),
    }
    color = colors.get(state, colors["idle"])

    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)

    # Mikrofonkapsel
    p.setBrush(QBrush(color))
    p.setPen(QPen(color.darker(120), 2))
    p.drawRoundedRect(QRectF(24, 10, 16, 28), 8, 8)

    # Bügel
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(color, 3))
    p.drawArc(QRectF(18, 16, 28, 30), 200 * 16, 140 * 16)

    # Ständer
    p.setPen(QPen(color, 3))
    p.drawLine(32, 46, 32, 54)
    p.drawLine(24, 54, 40, 54)

    p.end()
    return QIcon(pix)
