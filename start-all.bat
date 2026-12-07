@echo off
start "Hauloop Backend" cmd /k "%~dp0start-backend.bat"
timeout /t 8 >nul
start "Hauloop Frontend" cmd /k "%~dp0start-frontend.bat"
timeout /t 10 >nul
start "Hauloop E-Lock (Bluetooth)" cmd /k "%~dp0elock-live.bat"
start http://localhost:5173
