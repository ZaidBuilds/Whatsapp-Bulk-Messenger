@echo off
echo ===================================================
echo   Building WhatsApp Bulk Sender PRO (.exe)
echo ===================================================
echo.
echo Installing PyInstaller...
pip install pyinstaller

echo.
echo Building executable...
echo This may take a few minutes...

pyinstaller --noconfirm --onefile --windowed --name "WhatsAppSenderPRO" ^
    --add-data "templates;templates" ^
    --add-data "static;static" ^
    --icon=NONE ^
    app.py

echo.
echo ===================================================
echo   BUILD COMPLETE!
echo ===================================================
echo.
echo Your app is ready in the 'dist' folder.
echo You can give the 'dist/WhatsAppSenderPRO.exe' file to your client.
echo.
echo NOTE: Ensure the client also gets the 'config.json' and 'templates.json' 
echo files in the same folder as the .exe for first-time setup.
echo.
pause
