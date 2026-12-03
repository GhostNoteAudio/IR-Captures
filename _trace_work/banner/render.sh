#!/bin/bash
# Renders banner.html (versions 1-4) to banner-1.png ... banner-4.png at 2880x1130, with headless Chrome.
cd "$(dirname "$0")" || exit 1
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
for v in ${@:-1 2 3 4}; do
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --allow-file-access-from-files --force-device-scale-factor=2 \
    --window-size=1440,565 --virtual-time-budget=8000 --screenshot="$PWD/banner-$v.png" "file://$PWD/banner.html?v=$v" 2>/dev/null
  echo "banner-$v.png"
done
