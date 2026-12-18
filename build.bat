@echo off
REM Compile app.py en "PDF Image\PDF Image.exe" (mode dossier : pas d'extraction dans %%TEMP%% au lancement)
cd /d "%~dp0"
python -m pip install -q flask pymupdf pyinstaller
python -m PyInstaller --noconfirm --clean --onedir --console --name "PDF Image" ^
  --add-data "%~dp0index.html;." --distpath . --workpath "%TEMP%\pdfimage_build" --specpath "%TEMP%\pdfimage_build" app.py
echo.
echo Termine : "PDF Image\PDF Image.exe"
pause
