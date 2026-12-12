"""Eingabefeld, das eine Tastenkombination per Tastendruck aufnimmt.

Der Nutzer klickt auf "Aufnehmen", drückt die gewünschte Kombination
(z. B. Strg+Alt+D) und sie wird im internen Format gespeichert,
das die Engine versteht (z. B. "ctrl+alt+d").
"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLineEdit, QPushButton

# Qt-Tasten -> interne Namen (passend zu engine._to_pynput_hotkey)
_SPECIAL_KEYS = {
    Qt.Key_Space: "space",
    Qt.Key_Return: "enter",
    Qt.Key_Enter: "enter",
    Qt.Key_Tab: "tab",
    Qt.Key_Escape: "esc",
    Qt.Key_Backspace: "backspace",
    Qt.Key_Delete: "delete",
    Qt.Key_Insert: "insert",
    Qt.Key_Home: "home",
    Qt.Key_End: "end",
    Qt.Key_PageUp: "page_up",
    Qt.Key_PageDown: "page_down",
    Qt.Key_Up: "up",
    Qt.Key_Down: "down",
    Qt.Key_Left: "left",
    Qt.Key_Right: "right",
    Qt.Key_F1: "f1", Qt.Key_F2: "f2", Qt.Key_F3: "f3", Qt.Key_F4: "f4",
    Qt.Key_F5: "f5", Qt.Key_F6: "f6", Qt.Key_F7: "f7", Qt.Key_F8: "f8",
    Qt.Key_F9: "f9", Qt.Key_F10: "f10", Qt.Key_F11: "f11", Qt.Key_F12: "f12",
}


class HotkeyEdit(QWidget):
    changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = ""
        self._recording = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.field = QLineEdit()
        self.field.setReadOnly(True)
        self.field.setPlaceholderText("Auf »Aufnehmen« klicken …")

        self.record_btn = QPushButton("Aufnehmen")
        self.record_btn.setCheckable(True)
        self.record_btn.toggled.connect(self._toggle_record)

        layout.addWidget(self.field, 1)
        layout.addWidget(self.record_btn)

    def set_value(self, value):
        self._value = value or ""
        self.field.setText(self._pretty(self._value))

    def value(self):
        return self._value

    def _toggle_record(self, on):
        self._recording = on
        if on:
            self.record_btn.setText("Drücke Tasten …")
            self.field.setText("Warte auf Tastenkombination …")
            self.field.setFocus()
            self.grabKeyboard()
        else:
            self.record_btn.setText("Aufnehmen")
            self.releaseKeyboard()
            self.field.setText(self._pretty(self._value))

    def keyPressEvent(self, event):
        if not self._recording:
            super().keyPressEvent(event)
            return

        key = event.key()
        # Reine Modifier-Tasten allein ignorieren – auf echte Taste warten
        if key in (Qt.Key_Control, Qt.Key_Alt, Qt.Key_Shift, Qt.Key_Meta):
            return

        mods = event.modifiers()
        parts = []
        if mods & Qt.ControlModifier:
            parts.append("ctrl")
        if mods & Qt.AltModifier:
            parts.append("alt")
        if mods & Qt.ShiftModifier:
            parts.append("shift")
        if mods & Qt.MetaModifier:
            parts.append("win")

        main = self._key_name(key, event.text())
        if not main:
            return
        parts.append(main)

        self._value = "+".join(parts)
        self.record_btn.setChecked(False)  # Aufnahme beenden
        self.changed.emit(self._value)

    @staticmethod
    def _key_name(key, text):
        if key in _SPECIAL_KEYS:
            return _SPECIAL_KEYS[key]
        # Buchstaben/Ziffern
        if Qt.Key_A <= key <= Qt.Key_Z:
            return chr(key).lower()
        if Qt.Key_0 <= key <= Qt.Key_9:
            return chr(key)
        t = (text or "").strip().lower()
        if len(t) == 1 and t.isprintable():
            return t
        return ""

    @staticmethod
    def _pretty(value):
        if not value:
            return ""
        label = {
            "ctrl": "Strg", "alt": "Alt", "shift": "Umschalt", "win": "Win",
            "space": "Leertaste", "enter": "Enter", "esc": "Esc",
        }
        return " + ".join(label.get(p, p.upper()) for p in value.split("+"))
