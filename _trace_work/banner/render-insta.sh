#!/bin/bash
# Renders insta.html (versions 1-4) to insta-1.png ... insta-4.png at 1080x1350 (Instagram 4:5), with headless Chrome.
cd "$(dirname "$0")" || exit 1
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
for v in ${@:-1 2 3 4}; do
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --allow-file-access-from-files --force-device-scale-factor=1 \
    --window-size=1080,1350 --virtual-time-budget=8000 --screenshot="$PWD/insta-$v.png" "file://$PWD/insta.html?v=$v" 2>/dev/null
  echo "insta-$v.png"
done
