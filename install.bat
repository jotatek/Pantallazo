@echo off
cd /d "%~dp0"
set PY=
where py >nul 2>nul && set PY=py
if not defined PY where python >nul 2>nul && set PY=python
if not defined PY goto :nopy

echo Instalando PyPrintScreen...
%PY% -m venv .venv || goto :err
.venv\Scripts\python -m pip install -q -r requirements.txt || goto :err
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\PyPrintScreen.lnk');$s.TargetPath='%~dp0.venv\Scripts\pythonw.exe';$s.Arguments='\"%~dp0pyprintscreen.py\"';$s.WorkingDirectory='%~dp0';$s.Save()"
echo.
echo LISTO. Tienes un acceso directo "PyPrintScreen" en el escritorio.
pause
exit /b 0

:nopy
echo Python no esta instalado. Instalandolo con winget...
winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
echo.
echo Cierra esta ventana y vuelve a hacer doble clic en install.bat
pause
exit /b 1

:err
echo Algo fallo durante la instalacion.
pause
exit /b 1
