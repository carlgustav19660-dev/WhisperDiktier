@echo off
REM ============================================================
REM  WhisperDiktier - Komplett-Build
REM  Erstellt die EXE und den Installer in einem Rutsch.
REM  Voraussetzung: Python 3.14 (64-Bit) auf DEINEM PC
REM  (3.13 / 3.12 / 3.11 werden als Rueckfall ebenfalls gefunden).
REM ============================================================
setlocal enabledelayedexpansion

cd /d "%~dp0"

echo.
echo [0/4] Passende Python-Version suchen (3.14 bevorzugt, dann 3.13 / 3.12 / 3.11)...
set "PYCMD="
for %%V in (3.14 3.13 3.12 3.11) do (
    if not defined PYCMD (
        py -%%V -c "import sys" >nul 2>&1 && set "PYCMD=py -%%V"
    )
)
if not defined PYCMD (
    echo Kein passendes Python ueber den Launcher gefunden. Versuche Standard-python...
    python -c "import sys; v=sys.version_info; exit(0 if (3,11)<=v[:2]<=(3,14) else 1)" >nul 2>&1
    if errorlevel 1 (
        echo.
        echo ============================================================
        echo  FEHLER: Es wurde keine kompatible Python-Version gefunden.
        echo  Bitte Python 3.14 ^(64-Bit^) installieren:
        echo    https://www.python.org/downloads/
        echo  Bei der Installation "Add Python to PATH" anhaken.
        echo ============================================================
        pause
        exit /b 1
    )
    set "PYCMD=python"
)
echo Verwende: !PYCMD!
!PYCMD! --version

echo.
echo [1/4] Virtuelle Umgebung anlegen...
if exist ".venv" rmdir /s /q ".venv"
!PYCMD! -m venv .venv
if errorlevel 1 ( echo FEHLER beim Anlegen der venv. & pause & exit /b 1 )
call .venv\Scripts\activate.bat

echo.
echo [2/4] Abhaengigkeiten installieren...
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo ============================================================
    echo  FEHLER bei der Installation der Abhaengigkeiten.
    echo  Falls ein Paket fuer Python 3.14 noch fehlt, hilft oft:
    echo    - kurz warten und spaeter erneut versuchen, oder
    echo    - Python 3.12 ^(64-Bit^) installieren und erneut bauen.
    echo ============================================================
    pause
    exit /b 1
)

echo.
echo Pruefe, dass die wichtigsten Pakete wirklich in der venv liegen...
python -c "import PySide6, faster_whisper, ctranslate2, sounddevice, numpy, pynput; print('OK: alle Kernpakete importierbar')"
if errorlevel 1 (
    echo.
    echo ============================================================
    echo  FEHLER: Mindestens ein Kernpaket laesst sich nicht importieren.
    echo  Der Build wird abgebrochen, damit keine unvollstaendige
    echo  Anwendung entsteht. Bitte Meldung oben pruefen.
    echo ============================================================
    pause
    exit /b 1
)

echo.
echo [3/4] EXE und Modell-Downloader mit PyInstaller bauen...
echo      (Das Sprachmodell wird NICHT eingebaut - der Installer laedt es spaeter.)
pyinstaller --noconfirm --clean WhisperDiktier.spec
if errorlevel 1 (
    echo FEHLER beim Bauen der EXE.
    pause
    exit /b 1
)

echo.
echo [4/4] Installer mit Inno Setup bauen...
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ISCC%" (
    for /f "usebackq delims=" %%i in (`python -c "import sys; sys.path.insert(0,'src'); import version; print(version.VERSION)"`) do set "APPVER=%%i"
    for /f "usebackq delims=" %%i in (`python -c "import sys; sys.path.insert(0,'src'); import version; print(version.GITHUB_URL)"`) do set "APPURL=%%i"
    echo Version: !APPVER!   GitHub: !APPURL!
    "%ISCC%" /DMyAppVersion=!APPVER! /DMyAppURL=!APPURL! installer.iss
    if errorlevel 1 ( echo FEHLER beim Bauen des Installers. & pause & exit /b 1 )
    echo.
    echo FERTIG - Der Installer liegt in:  installer\WhisperDiktier-Setup-!APPVER!.exe
) else (
    echo Inno Setup wurde nicht gefunden.
    echo Die fertige App liegt trotzdem in:  dist\WhisperDiktier\
    echo Fuer einen echten Installer bitte Inno Setup installieren:
    echo   https://jrsoftware.org/isdl.php
)

echo.
pause
