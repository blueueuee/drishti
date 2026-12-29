@echo off
cd /d "%~dp0"
echo Keep Ollama running with qwen3:4b installed. If unavailable, check the fallback in Approval.
python -B producer.py fanout --rows 92 --db rehearsal-demo.sqlite
if errorlevel 1 goto failed
echo In Investigate choose Capture latest batch. See How Drishti checked this in Approval.
python -B server.py --model qwen3:4b --model-calls 1 --telemetry rehearsal-demo.sqlite --journal rehearsal-reviews.sqlite --port 8771 --open
if errorlevel 1 goto failed
exit /b 0
:failed
echo Check Python and port 8771. See the message above.
pause
exit /b 1
