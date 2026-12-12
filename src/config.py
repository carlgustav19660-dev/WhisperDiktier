"""Konfiguration: laden, speichern, Standardwerte."""
import json
import os
from pathlib import Path

APP_NAME = "WhisperDiktier"

# Konfig liegt im Roaming-Profil des Nutzers, damit sie pro Benutzer gilt
CONFIG_DIR = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME
CONFIG_FILE = CONFIG_DIR / "config.json"
LOG_FILE = CONFIG_DIR / "log.txt"

DEFAULTS = {
    "model_size": "small",          # tiny, base, small, medium, large-v3
    "language": "de",               # Sprachcode oder "auto"
    "device": "auto",               # auto, cpu, cuda
    "hotkey": "ctrl+alt+space",     # globaler Hotkey
    "hotkey_mode": "toggle",        # toggle oder hold (gedrückt halten)
    "input_device_index": None,     # veraltet, nur noch als Rückfall gelesen
    "input_device_name": None,      # None = Standardmikrofon
    "type_text": True,              # Text ins aktive Fenster einfügen
    "insert_method": "paste",       # paste (Zwischenablage + Strg+V) oder type (Tippen)
    "copy_to_clipboard": False,     # Text danach in der Zwischenablage behalten
    "autostart": False,             # mit Windows starten
    "play_sound": True,             # akustisches Feedback
    "typing_delay_ms": 5,           # Verzögerung pro Zeichen beim Tippen
    "remove_trailing_period": False,
    "max_record_seconds": 600,      # Sicherheitsstopp, falls Aufnahme vergessen wird
    "initial_prompt": "",           # Fachbegriffe/Namen, die Whisper kennen soll
}


class Config:
    def __init__(self):
        self.data = dict(DEFAULTS)
        self.load()

    def load(self):
        try:
            if CONFIG_FILE.exists():
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                # Nur bekannte Schlüssel übernehmen, Rest bleibt Default
                for k, v in saved.items():
                    if k in DEFAULTS:
                        self.data[k] = v
        except Exception:
            # Beschädigte Konfig -> Defaults
            self.data = dict(DEFAULTS)

    def save(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        # Erst in Temp-Datei schreiben, dann ersetzen: kein halb geschriebenes JSON
        tmp = CONFIG_FILE.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, CONFIG_FILE)

    def get(self, key):
        return self.data.get(key, DEFAULTS.get(key))

    def set(self, key, value):
        self.data[key] = value


def write_model_choice(model):
    """Vom Installer/Downloader genutzt: gewähltes Modell in die Konfig eintragen,
    ohne andere bereits vorhandene Einstellungen zu überschreiben."""
    cfg = Config()
    cfg.set("model_size", model)
    cfg.save()
