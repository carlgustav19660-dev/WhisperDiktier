"""Lädt ein Whisper-Modell herunter und bündelt es in den models-Ordner,
damit die fertige App komplett offline funktioniert.

Nutzung:
    python download_model.py small
"""
import sys
from pathlib import Path
from faster_whisper import download_model

MODEL = sys.argv[1] if len(sys.argv) > 1 else "small"
TARGET = Path(__file__).parent / "models" / MODEL

print(f"Lade Whisper-Modell '{MODEL}' nach {TARGET} ...")
TARGET.mkdir(parents=True, exist_ok=True)
download_model(MODEL, output_dir=str(TARGET))
print("Fertig. Modell ist gebündelt und wird offline verwendet.")
