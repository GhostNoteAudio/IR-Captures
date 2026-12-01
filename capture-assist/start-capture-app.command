#!/bin/bash
# Serves this folder on http://localhost:8770 and opens the app. The browser only allows audio input, audio worklets and
# folder access on localhost or https, so the page cannot be opened straight from the file. Close this window (or press
# Ctrl+C) to stop. Double-click in Finder to run, or run it from a terminal.
cd "$(dirname "$0")" || exit 1
(sleep 1 && open "http://localhost:8770/") &
exec python3 -m http.server 8770 --bind 127.0.0.1
