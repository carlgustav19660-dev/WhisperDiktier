# 🎙️ WhisperDiktier

**Diktieren statt tippen – komplett offline.**
WhisperDiktier ist ein kleines Windows-Programm, das gesprochene Sprache in Text
umwandelt und ihn direkt dort einfügt, wo gerade dein Cursor steht: in Word, Outlook,
im Browser, in WhatsApp Web, im Editor – überall.

Taste drücken, sprechen, Taste loslassen – fertig.

> 🔒 **100 % offline und privat:** Die Spracherkennung läuft vollständig auf deinem
> eigenen PC. Es werden **keine Aufnahmen ins Internet gesendet**, es gibt **kein Konto,
> kein Abo und keine Cloud**. Internet wird nur ein einziges Mal beim Installieren
> gebraucht, um das Sprachmodell herunterzuladen.

<p align="center">
  <img src="docs/screenshots/aufnahme-overlay.png" alt="Aufnahme-Anzeige" width="420">
</p>

---

## ⬇️ Download & Installation

1. **[Neueste Version herunterladen](https://github.com/carlgustav19660-dev/WhisperDiktier/releases/latest)** → `WhisperDiktier-Setup-x.y.z.exe`
2. Installer starten und das **Sprachmodell** auswählen (Empfehlung: *Small*).
3. Fertig – unten rechts in der Taskleiste erscheint ein 🎙️ Mikrofon-Symbol.

Du brauchst **kein Python und nichts anderes** – alles ist im Installer enthalten.
Voraussetzung: Windows 10 oder 11 (64-Bit) und ein Mikrofon.

---

## ✨ Was kann WhisperDiktier?

| | |
|---|---|
| 🔒 **Offline** | Spracherkennung mit [Whisper](https://github.com/openai/whisper) (über [faster-whisper](https://github.com/SYSTRAN/faster-whisper)) direkt auf deinem PC – nichts verlässt den Rechner. |
| ⌨️ **Globaler Hotkey** | Standard `Strg + Alt + Leertaste`, frei einstellbar. Funktioniert in jedem Programm. Modus *Umschalten* oder *Gedrückt halten*. |
| 📋 **Text landet direkt im Fenster** | Der erkannte Text wird ins aktive Fenster eingefügt – mit korrekten Umlauten und Satzzeichen. Deine Zwischenablage bleibt erhalten. |
| 🔴 **Aufnahme-Anzeige** | Während der Aufnahme pulsiert oben am Bildschirm ein rotes Mikrofon. Es blockiert keine Klicks. |
| 🎚️ **Mikrofontest** | Live-Pegelanzeige in den Einstellungen – so siehst du sofort, ob das richtige Mikrofon aktiv ist. |
| 🌍 **Mehrere Sprachen** | Deutsch, Englisch, Französisch, Spanisch, Italienisch oder automatische Erkennung. |
| 🧠 **Fachbegriffe** | Häufige Namen und Fachwörter eintragen, damit sie richtig geschrieben werden. |
| ⚡ **Grafikkarte** | Nutzt automatisch eine NVIDIA-Grafikkarte (CUDA), falls vorhanden – sonst die CPU. |
| 🚀 **Autostart** | Auf Wunsch startet WhisperDiktier mit Windows und wartet unsichtbar im Hintergrund. |
| 🧹 **Keine Phantomtexte** | Typische Whisper-Fehler bei Stille („Untertitel im Auftrag des ZDF …") werden herausgefiltert. |

---

## 🖼️ Screenshots

<table>
  <tr>
    <td align="center"><b>Einstellungen</b></td>
    <td align="center"><b>Info</b></td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/screenshots/einstellungen.png" alt="Einstellungsfenster" width="380"></td>
    <td valign="top"><img src="docs/screenshots/info.png" alt="Info-Fenster" width="400"></td>
  </tr>
</table>

---

## 🗣️ So benutzt du es

1. Klicke in das Feld, in das der Text soll (z. B. eine E-Mail).
2. Drücke `Strg + Alt + Leertaste` – das rote Mikrofon erscheint.
3. Sprich ganz normal, Satzzeichen setzt Whisper meist selbst.
4. Drücke die Tasten erneut – nach ein, zwei Sekunden steht der Text da.

**Einstellungen** öffnest du mit einem Klick auf das 🎙️-Symbol in der Taskleiste
(evtl. hinter dem kleinen Pfeil `^`). **Beenden** per Rechtsklick auf das Symbol.

### Welches Sprachmodell?

| Modell | Größe | Geschwindigkeit | Genauigkeit | Empfehlung |
|---|---|---|---|---|
| Tiny | ~75 MB | ⚡⚡⚡⚡ | ★☆☆☆ | sehr alte PCs |
| Base | ~145 MB | ⚡⚡⚡ | ★★☆☆ | schwache PCs |
| **Small** | ~480 MB | ⚡⚡ | ★★★☆ | **die meisten PCs** |
| Medium | ~1,5 GB | ⚡ | ★★★★ | schnelle PCs / Grafikkarte |
| Large v3 | ~3 GB | 🐢 | ★★★★★ | mit NVIDIA-Grafikkarte |

Das Modell lässt sich jederzeit in den Einstellungen wechseln.

---

## 🔒 Datenschutz im Detail

- Aufnahmen werden **nur im Arbeitsspeicher** verarbeitet und nicht gespeichert.
- Es gibt **keine Telemetrie**, keine Nutzungsstatistik, keine Anmeldung.
- Internetzugriff gibt es nur beim **Herunterladen des Sprachmodells**
  (einmalig bei der Installation oder beim Wechsel auf ein neues Modell, von Hugging Face).
- Einstellungen und ein Fehlerprotokoll liegen lokal unter `%APPDATA%\WhisperDiktier`.

---

## ❓ Probleme?

- **Kein Text erscheint:** Mikrofontest in den Einstellungen machen. Im Info-Fenster
  steht, wo das Protokoll (`log.txt`) liegt – dort stehen Fehlermeldungen.
- **Text erscheint nicht in einem bestimmten Programm:** Programme, die als Administrator
  laufen, nehmen keine Eingaben von normalen Programmen an (Windows-Schutz).
- **Fehler melden:** [Issue erstellen](https://github.com/carlgustav19660-dev/WhisperDiktier/issues)
  – am besten mit dem Text aus *Info → Versionsinfo kopieren*.

---

## 🛠️ Selbst bauen (für Entwickler)

Voraussetzungen: Python 3.14 (oder 3.11–3.13), 64-Bit, und für den Installer
[Inno Setup 6](https://jrsoftware.org/isdl.php).

```bat
git clone https://github.com/carlgustav19660-dev/WhisperDiktier.git
cd WhisperDiktier
build.bat
```

`build.bat` legt eine virtuelle Umgebung an, installiert alle Pakete, baut mit
PyInstaller die EXE und mit Inno Setup den Installer (`installer\WhisperDiktier-Setup-x.y.z.exe`).
Version und GitHub-Link stehen zentral in `src/version.py`.

Direkt aus dem Quellcode starten:

```bat
py -3.14 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python src\main.py
```

<details>
<summary>Projektstruktur</summary>

```
src/
  main.py             Start, Tray-Symbol, Verdrahtung
  engine.py           Ablauf: Hotkey → Aufnahme → Erkennung → Einfügen
  audio.py            Mikrofonaufnahme, Pegelmesser, Geräteauswahl
  transcribe.py       Whisper (faster-whisper), Phantomtext-Filter
  output.py           Einfügen, Zwischenablage, Autostart, Einzelinstanz
  settings_window.py  Einstellungsfenster
  about_dialog.py     Info-Fenster
  hotkey_edit.py      Hotkey per Tastendruck aufnehmen
  overlay.py          Aufnahme-Anzeige
  config.py           Einstellungen laden/speichern
  version.py          Version und Projekt-Link
  model_downloader.py Modell-Download während der Installation
tools/screenshots.py  erzeugt die Bilder in docs/screenshots
build.bat             Ein-Klick-Build
installer.iss         Inno-Setup-Installer mit Modellauswahl
WhisperDiktier.spec   PyInstaller-Konfiguration
```
</details>

---

## 📝 Änderungen in Version 1.2.0

- Einfügen über die Zwischenablage (schnell, Umlaute immer korrekt), alte Zwischenablage bleibt erhalten
- Keine falschen Sonderzeichen mehr, wenn der Hotkey noch gedrückt ist
- Programm läuft nur einmal (kein doppeltes Einfügen bei Autostart)
- Im Installer gewähltes Modell wird übernommen
- Phantomtexte bei Stille werden verworfen
- Automatischer Wechsel auf CPU, wenn die Grafikkarte nicht funktioniert
- Mikrofon wird per Name gemerkt; Feld für Fachbegriffe; Protokolldatei
- Info-Fenster mit Version und GitHub-Link

---

Lizenz: [GNU GPL v3](LICENSE) – frei nutzbar, veränderbar und weitergebbar, solange Änderungen ebenfalls unter der GPL bleiben.

Entwickelt von Ralf. Spracherkennung: [OpenAI Whisper](https://github.com/openai/whisper) über
[faster-whisper](https://github.com/SYSTRAN/faster-whisper) / [CTranslate2](https://github.com/OpenNMT/CTranslate2).
