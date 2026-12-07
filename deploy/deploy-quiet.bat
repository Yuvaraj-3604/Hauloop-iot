@echo off
REM Same as deploy-to-server.bat but writes everything to deploy\deploy-log.txt and closes by itself.
cd /d "%~dp0"
call :run > deploy-log.txt 2>&1
exit
:run
echo ===== %date% %time%
set SERVER=frappe@164.52.215.82
cd /d "%~dp0.."
tar -czf "%TEMP%\hauloop-iot-server.tar.gz" --exclude=.venv --exclude=__pycache__ --exclude=data --exclude=*.db --exclude=*.log --exclude=*.txt backend deploy
echo tar exit %errorlevel%
ssh -o BatchMode=yes -o ConnectTimeout=15 %SERVER% "cat > ~/hauloop-iot-server.tar.gz" < "%TEMP%\hauloop-iot-server.tar.gz"
echo upload exit %errorlevel%
ssh -o BatchMode=yes -o ConnectTimeout=15 %SERVER% "tar -xzOf ~/hauloop-iot-server.tar.gz deploy/install.sh | bash"
echo install exit %errorlevel%
exit /b
