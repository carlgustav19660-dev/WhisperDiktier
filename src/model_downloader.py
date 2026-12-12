"""Lädt ein Whisper-Modell in den App-Datenordner.

Wird vom Installer mit dem gewünschten Modellnamen aufgerufen, z. B.:
    model_downloader.exe small

Das Modell landet im selben Ordner, den die App zur Laufzeit durchsucht
(%APPDATA%\\WhisperDiktier\\models\\<name>), sodass danach alles offline läuft.
Außerdem wird die Auswahl in die Konfiguration eingetragen – sonst würde die App
mit dem Standardmodell starten und dieses zusätzlich herunterladen.
"""
import os
import sys
from pathlib import Path

VALID = {"tiny", "base", "small", "medium", "large-v3"}


def main():
    model = sys.argv[1] if len(sys.argv) > 1 else "small"
    if model not in VALID:
        print(f"Unbekanntes Modell '{model}', nehme 'small'.", flush=True)
        model = "small"
    target = Path(os.environ.get("APPDATA", Path.home())) / "WhisperDiktier" / "models" / model

    # Auswahl merken (bestehende Einstellungen bleiben erhalten)
    try:
        from config import write_model_choice
        write_model_choice(model)
    except Exception as e:
        print(f"Hinweis: Modellauswahl konnte nicht gespeichert werden: {e}", flush=True)

    if (target / "model.bin").exists():
        print(f"Sprachmodell '{model}' ist bereits installiert.", flush=True)
        return 0

    print(f"Lade Sprachmodell '{model}' herunter ...", flush=True)
    print("Bitte warten – je nach Modellgröße und Internetverbindung kann das dauern.", flush=True)
    print("Dieses Fenster schließt sich danach von selbst.", flush=True)

    try:
        from faster_whisper import download_model
        target.mkdir(parents=True, exist_ok=True)
        download_model(model, output_dir=str(target))
        print("OK: Sprachmodell wurde erfolgreich installiert.", flush=True)
        return 0
    except Exception as e:
        print(f"FEHLER: Modell konnte nicht geladen werden: {e}", flush=True)
        print("Das Programm lädt das Modell beim ersten Start automatisch nach,", flush=True)
        print("sofern dann eine Internetverbindung besteht.", flush=True)
        try:
            input("Weiter mit Enter …")
        except Exception:
            pass
        # Kein harter Fehler: Installation soll trotzdem abschließen
        return 0


if __name__ == "__main__":
    sys.exit(main())
