@echo off
rem Serves this folder on http://localhost:8770 and opens the app. The browser only allows audio input, audio worklets and
rem folder access on localhost or https, so the page cannot be opened straight from the file. Close this window to stop.
cd /d "%~dp0"
start "" http://localhost:8770/
python -m http.server 8770 --bind 127.0.0.1
