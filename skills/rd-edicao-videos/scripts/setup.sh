#!/usr/bin/env bash
# Prepara o ambiente do motor rd-edicao-videos (idempotente).
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v ffmpeg >/dev/null 2>&1; then
  if command -v apt-get >/dev/null 2>&1; then
    (sudo -n true 2>/dev/null && SUDO=sudo) || SUDO=""
    $SUDO apt-get update -qq && $SUDO apt-get install -y -qq ffmpeg
  elif command -v brew >/dev/null 2>&1; then
    brew install ffmpeg
  else
    echo "Instale o ffmpeg (com libass) manualmente." >&2; exit 1
  fi
fi
ffmpeg -hide_banner -filters 2>/dev/null | grep -q " ass " || echo "AVISO: ffmpeg sem libass; legendas não serão queimadas." >&2

python3 -m pip install -q -r "$DIR/requirements.txt" 2>/dev/null \
  || python3 -m pip install -q --break-system-packages -r "$DIR/requirements.txt"

mkdir -p "${RD_ASSETS_DIR:-$HOME/.cache/rd-edicao-videos/assets}"
python3 "$DIR/rdv.py" assets status | head -20 || true
echo "Pronto. O modelo de transcrição é baixado do Hugging Face no primeiro uso."
