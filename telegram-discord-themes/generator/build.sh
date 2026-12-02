#!/bin/sh
# Rebuild everything: themes, validation, preview images. Then copy the results into place.
#   ./build.sh            build into ./out and install into the theme folder
#   ./build.sh --no-install
set -e
cd "$(dirname "$0")"
[ -f src/ThemeColors.java ] || python3 fetch_sources.py
python3 gen.py out
python3 check.py out
for s in preview details darkui swatch bubbles circles; do python3 "$s.py" out >/dev/null; done
if [ "$1" != "--no-install" ]; then
    cp out/*.attheme out/*.tgios-theme out/*.tdesktop-theme ..
    mkdir -p ../previews && cp out/*.png ../previews/
    echo "installed into $(cd .. && pwd)"
fi
