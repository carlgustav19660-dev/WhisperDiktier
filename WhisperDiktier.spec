# -*- mode: python ; coding: utf-8 -*-
# PyInstaller-Spezifikation fuer WhisperDiktier.
# Baut die Haupt-App UND einen kleinen Modell-Downloader in EIN Paket
# (One-Folder). Das Sprachmodell wird NICHT eingebuendelt, sondern vom
# Installer per model_downloader.exe nachgeladen -> schlankes Paket.

import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_dynamic_libs, collect_data_files

block_cipher = None
ROOT = Path(os.getcwd())

# Native Bibliotheken fuer faster-whisper / ctranslate2 / onnxruntime
binaries = []
binaries += collect_dynamic_libs("ctranslate2")
binaries += collect_dynamic_libs("onnxruntime")

datas = []
datas += collect_data_files("faster_whisper")

hiddenimports = [
    "sounddevice",
    "numpy",
    "ctranslate2",
    "onnxruntime",
    "pynput.keyboard._win32",
    "pynput.mouse._win32",
]

icon = str(ROOT / "assets" / "app.ico") if (ROOT / "assets" / "app.ico").exists() else None

# --- Versionsangaben aus src/version.py -> EXE-Eigenschaften (Rechtsklick > Details) ---
_v = {}
exec((ROOT / "src" / "version.py").read_text(encoding="utf-8"), _v)
_nums = (list(map(int, _v["VERSION"].split("."))) + [0, 0, 0, 0])[:4]


def _version_file(internal_name, description):
    path = ROOT / "build" / f"version_{internal_name}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    t = tuple(_nums)
    path.write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={t}, prodvers={t}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040704B0', [
      StringStruct('CompanyName', {_v['AUTHOR']!r}),
      StringStruct('FileDescription', {description!r}),
      StringStruct('FileVersion', {_v['VERSION']!r}),
      StringStruct('InternalName', {internal_name!r}),
      StringStruct('OriginalFilename', {internal_name + '.exe'!r}),
      StringStruct('ProductName', {_v['APP_NAME']!r}),
      StringStruct('ProductVersion', {_v['VERSION']!r}),
      StringStruct('Comments', {_v['GITHUB_URL']!r})])]),
    VarFileInfo([VarStruct('Translation', [0x0407, 1200])])
  ]
)
""", encoding="utf-8")
    return str(path)

# --- Haupt-App ---
a_app = Analysis(
    ['src\\main.py'],
    pathex=['src'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=['tkinter', 'matplotlib', 'PyQt5', 'PyQt6'],
    cipher=block_cipher,
    noarchive=False,
)
pyz_app = PYZ(a_app.pure, a_app.zipped_data, cipher=block_cipher)
exe_app = EXE(
    pyz_app, a_app.scripts, [],
    exclude_binaries=True,
    name='WhisperDiktier',
    debug=False, strip=False, upx=True,
    console=False,          # Hintergrund-App, kein Konsolenfenster
    icon=icon,
    version=_version_file("WhisperDiktier", _v["DESCRIPTION"]),
)

# --- Modell-Downloader (kleine Begleit-EXE, mit Konsole fuer Fortschritt) ---
a_dl = Analysis(
    ['src\\model_downloader.py'],
    pathex=['src'],
    binaries=[],
    datas=collect_data_files("faster_whisper"),
    hiddenimports=["faster_whisper", "ctranslate2", "huggingface_hub", "config"],
    excludes=['tkinter', 'matplotlib', 'PyQt5', 'PyQt6', 'PySide6'],
    cipher=block_cipher,
    noarchive=False,
)
pyz_dl = PYZ(a_dl.pure, a_dl.zipped_data, cipher=block_cipher)
exe_dl = EXE(
    pyz_dl, a_dl.scripts, [],
    exclude_binaries=True,
    name='model_downloader',
    debug=False, strip=False, upx=True,
    console=True,           # zeigt Download-Fortschritt
    icon=icon,
    version=_version_file("model_downloader", "WhisperDiktier Modell-Download"),
)

# Beide EXEs in einen gemeinsamen Ordner sammeln (geteilte Bibliotheken)
coll = COLLECT(
    exe_app, a_app.binaries, a_app.zipfiles, a_app.datas,
    exe_dl, a_dl.binaries, a_dl.zipfiles, a_dl.datas,
    strip=False, upx=True, upx_exclude=[],
    name='WhisperDiktier',
)
