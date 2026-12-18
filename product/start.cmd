@echo off
cd /d "%~dp0"
if not exist env\Scripts\python.exe (
 echo Run setup.cmd first.
 exit /b 1
)
env\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8742 --workers 1 --no-access-log
