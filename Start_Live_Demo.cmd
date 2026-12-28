@echo off
cd /d "%~dp0"
echo Creating a fresh synthetic batch in the separate demo database...
python -B producer.py fanout --rows 92
if errorlevel 1 goto failed
echo In Studio choose Investigate, then Capture latest batch.
python -B server.py --open
if errorlevel 1 goto failed
exit /b 0
:failed
echo Check Python 3.10 or newer and the availability of port 8770.
pause
exit /b 1
