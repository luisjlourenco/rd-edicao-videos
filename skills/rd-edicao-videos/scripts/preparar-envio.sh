#!/usr/bin/env bash
# preparar-envio.sh — roda NO SEU COMPUTADOR (macOS ou Linux) para mandar um vídeo grande
# para o editor de vídeos da RD Station pelo chat.
#
#   bash preparar-envio.sh "MeuVideo.mov"            # partes de 25 MB (padrão)
#   bash preparar-envio.sh "MeuVideo.mov" 20         # partes de 20 MB
#
# O que faz:
#   1. Se o ffmpeg estiver instalado, comprime antes (1080p, H.264 de boa qualidade):
#      um .mov de 200 MB costuma virar 30 a 60 MB, sem perda visível para edição.
#   2. Se ainda passar do limite, fatia em partes numeradas (comando `split`, já vem no Mac).
#   3. Mostra o que enviar no chat. Do lado do Claude, as partes são remontadas e validadas
#      com: rdv.py receber <partes> --saida <pasta>
#
# Nada é enviado para lugar nenhum por este script: ele só cria arquivos ao lado do original.
set -euo pipefail

ARQ="${1:-}"; LIM_MB="${2:-25}"
[ -n "$ARQ" ] && [ -f "$ARQ" ] || { echo "Uso: bash preparar-envio.sh ARQUIVO_DE_VIDEO [MB_POR_PARTE]"; exit 1; }

tamanho_mb() { echo $(( ( $(wc -c < "$1") + 999999 ) / 1000000 )); }

DIR="$(cd "$(dirname "$ARQ")" && pwd)"; BASE="$(basename "$ARQ")"; NOME="${BASE%.*}"
ENVIO="$DIR/${NOME}_envio"; mkdir -p "$ENVIO"
ALVO="$ARQ"

echo "Original: $BASE ($(tamanho_mb "$ARQ") MB)"
if command -v ffmpeg >/dev/null 2>&1; then
  ALVO="$ENVIO/${NOME}_1080.mp4"
  echo "Comprimindo com ffmpeg (pode levar alguns minutos)..."
  ffmpeg -hide_banner -loglevel error -y -i "$ARQ" -map 0:v:0 -map '0:a:0?' \
    -vf "scale='if(gte(iw,ih),min(1920,iw),-2)':'if(gte(iw,ih),-2,min(1920,ih))',format=yuv420p" \
    -c:v libx264 -preset medium -crf 22 -c:a aac -b:a 160k -movflags +faststart "$ALVO"
  echo "Comprimido: $(basename "$ALVO") ($(tamanho_mb "$ALVO") MB)"
else
  echo "ffmpeg não encontrado: vou só fatiar (no Mac, 'brew install ffmpeg' deixa os envios bem menores)."
fi

if [ "$(tamanho_mb "$ALVO")" -le "$LIM_MB" ]; then
  [ "$ALVO" = "$ARQ" ] && cp "$ARQ" "$ENVIO/"
  echo; echo "Pronto: envie no chat o arquivo da pasta $ENVIO"
else
  split -b "${LIM_MB}m" "$ALVO" "$ENVIO/$(basename "$ALVO").parte_"
  [ "$ALVO" != "$ARQ" ] && rm -f "$ALVO"
  echo; echo "Pronto: $(ls "$ENVIO" | wc -l | tr -d ' ') partes de até ${LIM_MB} MB em:"
  echo "  $ENVIO"
  ls -1 "$ENVIO" | sed 's/^/   - /'
  echo; echo "Envie TODAS as partes no chat (pode ser em mais de uma mensagem) e diga 'partes enviadas'."
fi
