#!/usr/bin/env bash
# Gera dist/rd-edicao-videos.zip: pasta da skill pronta para subir no Claude.ai (Skills) ou no Manus.
set -euo pipefail
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$RAIZ/dist"; rm -f "$RAIZ/dist/rd-edicao-videos.zip"
cd "$RAIZ/skills"
zip -qr "$RAIZ/dist/rd-edicao-videos.zip" rd-edicao-videos -x '*/__pycache__/*' '*.pyc' '*/.DS_Store'
echo "OK: $RAIZ/dist/rd-edicao-videos.zip"
