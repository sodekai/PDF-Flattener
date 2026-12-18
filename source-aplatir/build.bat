@echo off
REM Compile app.py en "..\Aplatir PDF\Aplatir PDF.exe" (mode dossier : pas d'extraction dans %%TEMP%% au lancement)
cd /d "%~dp0"
python -m pip install -q flask pymupdf pyinstaller
python -m PyInstaller --noconfirm --clean --onedir --console --name "Aplatir PDF" ^
  --add-data "%~dp0index.html;." --distpath .. --workpath "%TEMP%\aplatir_build" --specpath "%TEMP%\aplatir_build" app.py
echo.
echo Termine : "..\Aplatir PDF\Aplatir PDF.exe"
pause
