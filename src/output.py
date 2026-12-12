"""Windows-spezifisches: Text einfügen, Zwischenablage, Autostart, Einzelinstanz."""
import logging
import sys
import time

log = logging.getLogger(__name__)

MUTEX_NAME = "WhisperDiktier_SingleInstance"   # muss zu AppMutex im installer.iss passen
_mutex_handle = None


# ----- Hilfsfunktionen -----

def _modifiers_down():
    """True, solange Strg/Alt/Umschalt/Win noch gedrückt sind (nur Windows)."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        get = ctypes.windll.user32.GetAsyncKeyState
        return any(get(vk) & 0x8000 for vk in (0x10, 0x11, 0x12, 0x5B, 0x5C))
    except Exception:
        return False


def wait_for_modifiers_released(timeout=2.0):
    """Wartet, bis der Hotkey losgelassen ist.
    Sonst wird z. B. aus 'q' bei gedrücktem Strg+Alt ein '@' (AltGr)."""
    end = time.time() + timeout
    while _modifiers_down() and time.time() < end:
        time.sleep(0.02)
    time.sleep(0.05)


# ----- Text ausgeben -----

def insert_text(text, method="paste", delay_ms=5, keep_in_clipboard=False):
    """Fügt Text ins aktive Fenster ein. Läuft in einem Hintergrund-Thread."""
    if not text:
        return
    wait_for_modifiers_released()
    if method == "type":
        if not _type(text, delay_ms):
            _paste_text(text, keep_in_clipboard=True)
        elif keep_in_clipboard:
            copy_to_clipboard(text)
    else:
        _paste_text(text, keep_in_clipboard)


def _type(text, delay_ms):
    try:
        from pynput.keyboard import Controller
        kb = Controller()
        delay = max(0, delay_ms) / 1000.0
        for ch in text:
            kb.type(ch)
            if delay:
                time.sleep(delay)
        return True
    except Exception:
        log.exception("Tippen fehlgeschlagen – nutze Einfügen")
        return False


def _paste_text(text, keep_in_clipboard):
    """Schnell und umlautsicher: über die Zwischenablage + Strg+V.
    Der vorherige Text in der Zwischenablage wird danach wiederhergestellt."""
    previous = None
    if not keep_in_clipboard:
        try:
            import pyperclip
            previous = pyperclip.paste()
        except Exception:
            previous = None
    copy_to_clipboard(text)
    time.sleep(0.05)
    _press_ctrl_v()
    if previous:  # nur Text kann wiederhergestellt werden
        time.sleep(0.4)  # Zielprogramm muss erst einfügen
        copy_to_clipboard(previous)


def _press_ctrl_v():
    try:
        from pynput.keyboard import Controller, Key
        kb = Controller()
        with kb.pressed(Key.ctrl):
            kb.press("v")
            kb.release("v")
    except Exception:
        log.exception("Strg+V konnte nicht gesendet werden")


def copy_to_clipboard(text):
    try:
        import pyperclip
        pyperclip.copy(text)
    except Exception:
        log.exception("Zwischenablage nicht verfügbar")


# ----- Nur eine Instanz -----

def acquire_single_instance():
    """True, wenn diese Instanz die einzige ist. Verhindert doppeltes Einfügen,
    wenn das Programm per Autostart läuft und zusätzlich gestartet wird."""
    global _mutex_handle
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        _mutex_handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
        return kernel32.GetLastError() != 183  # ERROR_ALREADY_EXISTS
    except Exception:
        return True


# ----- Autostart über die Windows-Registry (HKCU Run) -----
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_VALUE = "WhisperDiktier"


def _executable_command():
    """Befehl, der beim Start ausgeführt wird (gefrorene exe oder python script)."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    # Im Entwicklungsmodus: python + Skriptpfad
    import os
    script = os.path.abspath(sys.argv[0])
    return f'"{sys.executable}" "{script}"'


def set_autostart(enabled):
    if sys.platform != "win32":
        return False
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
            winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE,
        )
        if enabled:
            winreg.SetValueEx(key, APP_VALUE, 0, winreg.REG_SZ, _executable_command())
        else:
            try:
                winreg.DeleteValue(key, APP_VALUE)
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
        return True
    except Exception:
        log.exception("Autostart konnte nicht gesetzt werden")
        return False


def is_autostart_enabled():
    if sys.platform != "win32":
        return False
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_QUERY_VALUE)
        try:
            winreg.QueryValueEx(key, APP_VALUE)
            return True
        except FileNotFoundError:
            return False
        finally:
            winreg.CloseKey(key)
    except Exception:
        return False
