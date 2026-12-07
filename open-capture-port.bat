@echo off
REM Run as Administrator. Opens Windows Firewall for real devices: 5027 (Teltonika GPS), 5050 (any device capture) and 8000 on the LAN (phone SMS forwarding)
netsh advfirewall firewall add rule name="Hauloop Teltonika 5027" dir=in action=allow protocol=TCP localport=5027
netsh advfirewall firewall add rule name="Hauloop device capture 5050" dir=in action=allow protocol=TCP localport=5050
netsh advfirewall firewall add rule name="Hauloop backend 8000 (LAN)" dir=in action=allow protocol=TCP localport=8000 profile=private,domain
pause
