@echo off
REM Run this on Windows, inside the html2apk-wizard folder.
REM Produces dist\html2apk-wizard.exe

python -m pip install --upgrade pyinstaller pillow

pyinstaller ^
  --noconsole ^
  --onefile ^
  --name html2apk-wizard ^
  --add-data "template;template" ^
  app\main.py

echo.
echo Build complete. Find the exe at dist\html2apk-wizard.exe
pause
