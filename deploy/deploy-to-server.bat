@echo off
REM ==== Hauloop IoT -> dev server. Uses your normal SSH login (same as: ssh frappe@164.52.215.82) ====
REM Installs ONLY into /home/frappe/hauloop-iot. frappe-bench and everything else is not touched.
set SERVER=frappe@164.52.215.82
cd /d "%~dp0.."
echo Packing...
tar -czf "%TEMP%\hauloop-iot-server.tar.gz" --exclude=.venv --exclude=__pycache__ --exclude=data --exclude=*.db --exclude=*.log backend deploy
if errorlevel 1 goto fail
echo Checking SSH login...
ssh %SERVER% "echo SSH OK"
if errorlevel 1 goto fail
REM Upload through plain ssh (this server has scp/sftp file transfer disabled)
echo Uploading...
ssh %SERVER% "cat > ~/hauloop-iot-server.tar.gz" < "%TEMP%\hauloop-iot-server.tar.gz"
if errorlevel 1 goto fail
if exist backend\data\hauloop_iot.db (
  echo Uploading your onboarding database - used only if the server has none yet...
  ssh %SERVER% "cat > ~/hauloop-iot-seed.db" < backend\data\hauloop_iot.db
)
echo Installing...
ssh %SERVER% "tar -xzOf ~/hauloop-iot-server.tar.gz deploy/install.sh | bash"
if errorlevel 1 goto fail
echo.
echo DONE. Now set "active": "dev" in frontend\server.config.json and run start-frontend.bat
pause
exit /b 0
:fail
echo FAILED - see the message above.
pause
exit /b 1
