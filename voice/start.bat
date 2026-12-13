@echo off
REM Double-click to start the yourweather.live voice server. Leave the window open while streaming.
cd /d "%USERPROFILE%\yourweather-voice"
.venv\Scripts\python.exe server.py
pause
