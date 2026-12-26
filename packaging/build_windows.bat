@echo off
REM Builds the program and the installer on Windows.
REM Requires: Python 3.11+ and Inno Setup 6 (https://jrsoftware.org/isinfo.php).
REM Run from the project folder: packaging\build_windows.bat

cd /d "%~dp0\.."

if not exist .venv (
    python -m venv .venv || goto :error
)
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt pyinstaller || goto :error

pyinstaller packaging\ck3manager.spec --noconfirm || goto :error

set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% set ISCC="%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% (
    echo Inno Setup 6 no encontrado. El programa esta en dist\CK3CharacterManager.
    goto :end
)
%ISCC% packaging\installer.iss || goto :error
echo Instalador creado en installer_output\
goto :end

:error
echo Error durante la compilacion.
exit /b 1

:end
