#!/usr/bin/env bash
# Render a .pptx to PDF and per-slide JPGs for visual QA.
# Usage: render.sh deck.pptx [dpi]   -> deck.pdf and slide-N.jpg next to the deck.
# Uses the system LibreOffice when it has Impress; otherwise a LibreOffice AppImage
# downloaded once into $SIMPLE_SLIDES_LO (default ~/.cache/simple-slides/libreoffice).
set -euo pipefail
deck=$(readlink -f "$1"); dpi=${2:-110}
dir=$(dirname "$deck"); base=$(basename "${deck%.*}")
profile=$(mktemp -d)
lo_home=${SIMPLE_SLIDES_LO:-$HOME/.cache/simple-slides/libreoffice}
pdf="${dir:?}/${base:?}.pdf"

convert() { timeout 300 "$1" -env:UserInstallation=file://"$profile" --headless --norestore \
              --convert-to pdf --outdir "$dir" "$deck" >/dev/null 2>&1 && [ -f "$pdf" ]; }

[ -f "$pdf" ] && rm -f "$pdf"
if ! command -v soffice >/dev/null || ! convert soffice; then
  soffice_bin=$(ls "$lo_home"/squashfs-root/opt/libreoffice*/program/soffice 2>/dev/null | head -1 || true)
  if [ -z "$soffice_bin" ]; then
    echo "system LibreOffice cannot convert (no Impress?); fetching a LibreOffice AppImage into $lo_home" >&2
    mkdir -p "$lo_home" && cd "$lo_home"
    curl -sL --max-time 900 -o LibreOffice.AppImage \
      "https://appimages.libreitalia.org/LibreOffice-fresh.basic-x86_64.AppImage"
    chmod +x LibreOffice.AppImage && ./LibreOffice.AppImage --appimage-extract >/dev/null
    soffice_bin=$(ls "$lo_home"/squashfs-root/opt/libreoffice*/program/soffice | head -1)
  fi
  convert "$soffice_bin" || { echo "conversion failed" >&2; exit 1; }
fi
find "${dir:?}" -maxdepth 1 -name 'slide-*.jpg' -delete
pdftoppm -jpeg -r "$dpi" "$pdf" "$dir/slide"
ls -1 "$dir"/slide-*.jpg
