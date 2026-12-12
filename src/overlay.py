"""Halbtransparentes Aufnahme-Overlay.

Zeigt während der Aufnahme ein rotes Mikrofon-Symbol oben mittig-rechts auf dem
Bildschirm. Das Fenster ist klick-transparent (blockiert keine Eingaben), rahmenlos,
immer im Vordergrund und taucht nicht in der Taskleiste auf.
"""
from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QPainter, QColor, QBrush, QPen, QCursor
from PySide6.QtWidgets import QWidget, QApplication


class RecordingOverlay(QWidget):
    def __init__(self):
        super().__init__()
        # Rahmenlos, immer oben, Werkzeugfenster (nicht in Taskleiste)
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput   # Klicks gehen durch das Fenster hindurch
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)  # stiehlt nicht den Fokus

        self._size = 120
        self.setFixedSize(self._size, self._size)

        # Sanftes Pulsieren des Symbols als Lebenszeichen
        self._pulse = 0.0
        self._growing = True
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def _position(self):
        """Oben, etwas rechts der Mitte – verdeckt nichts Wichtiges."""
        # Auf dem Bildschirm, auf dem gerade die Maus ist (wichtig bei mehreren Monitoren)
        scr = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        screen = scr.availableGeometry()
        x = int(screen.x() + screen.width() * 0.62)
        y = int(screen.y() + screen.height() * 0.06)
        self.move(x, y)

    def show_overlay(self):
        self._pulse = 0.0
        self._growing = True
        self._position()
        self.show()
        self.raise_()
        self._timer.start(40)

    def hide_overlay(self):
        self._timer.stop()
        self.hide()

    def _tick(self):
        step = 0.06
        if self._growing:
            self._pulse += step
            if self._pulse >= 1.0:
                self._pulse = 1.0
                self._growing = False
        else:
            self._pulse -= step
            if self._pulse <= 0.0:
                self._pulse = 0.0
                self._growing = True
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        cx = self.width() / 2
        cy = self.height() / 2

        # Halbtransparenter runder Hintergrund
        bg = QColor(0, 0, 0, 90)
        p.setBrush(QBrush(bg))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(8, 8, self.width() - 16, self.height() - 16))

        # Pulsierender roter Ring
        ring_alpha = int(120 + 100 * self._pulse)
        ring = QColor(239, 68, 68, ring_alpha)
        pen = QPen(ring, 4)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        r = 44 + 6 * self._pulse
        p.drawEllipse(QRectF(cx - r, cy - r, r * 2, r * 2))

        # Rotes Mikrofon (halbtransparent)
        mic = QColor(239, 68, 68, 210)
        p.setBrush(QBrush(mic))
        p.setPen(QPen(mic.darker(120), 2))

        # Mikrofonkapsel
        cap_w, cap_h = 22, 38
        p.drawRoundedRect(QRectF(cx - cap_w / 2, cy - 26, cap_w, cap_h), 11, 11)

        # Bügel
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(mic, 4))
        p.drawArc(QRectF(cx - 20, cy - 18, 40, 42), 200 * 16, 140 * 16)

        # Ständer
        p.setPen(QPen(mic, 4))
        p.drawLine(int(cx), int(cy + 20), int(cx), int(cy + 32))
        p.drawLine(int(cx - 12), int(cy + 32), int(cx + 12), int(cy + 32))

        p.end()
