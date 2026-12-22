#!/bin/sh
# Renders the pictures from the HTML mocks next to this file:
#   docs/images/triage.png      triage.html at 960×836, 2×
#   docs/images/triage.ru.png   the same page in Russian (triage.html#ru)
#   docs/social-preview.png     social-preview.html at 1280×640, 1×
# Needs Google Chrome (headless) and ImageMagick (`magick`).
#   sh docs/shots/render.sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
docs=$(dirname "$here")
# CHROME wins; then a Chrome or Chromium on PATH (Linux); then the macOS app.
chrome=${CHROME:-$(command -v google-chrome || command -v chromium || command -v chromium-browser ||
  echo "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$docs/images"

shot() { # page width height scale out
  "$chrome" --headless --disable-gpu --hide-scrollbars --user-data-dir="$tmp/profile" \
    --force-device-scale-factor="$4" --window-size="$2,$3" \
    --screenshot="$tmp/raw.png" "file://$here/$1" 2>/dev/null
  magick "$tmp/raw.png" -strip +dither -colors 256 "PNG8:$5"
  echo "$5: $(magick identify -format '%wx%h' "$5"), $(($(wc -c <"$5") / 1024)) KB"
}

shot triage.html 960 836 2 "$docs/images/triage.png"
shot 'triage.html#ru' 960 836 2 "$docs/images/triage.ru.png"
shot social-preview.html 1280 640 1 "$docs/social-preview.png"
