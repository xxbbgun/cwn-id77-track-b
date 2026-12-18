#!/usr/bin/env bash
# convert each test video to hw/evidence/gif/<TC-ID>.gif · 10 fps · width 960 · ≤ 20 s · ≤ 3 MB
set -euo pipefail
cd "$(dirname "$0")"
OUT=../../evidence/gif; mkdir -p "$OUT"
find ../evidence/playwright -name video.webm | while read -r v; do
  id=$(basename "$(dirname "$v")" | grep -oE 'TC-[A-Z0-9]+-[0-9]+' | head -1) || true
  [ -z "$id" ] && continue
  dur=$(ffprobe </dev/null -v error -show_entries format=duration -of csv=p=0 "$v" | cut -d. -f1)
  ss=$(( dur > 20 ? dur - 20 : 0 ))
  for w in 960 720 560; do
    ffmpeg -nostdin -loglevel error -y -ss "$ss" -t 20 -i "$v" -vf "fps=10,scale=$w:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=bayer" "$OUT/$id.gif"
    [ "$(stat -f%z "$OUT/$id.gif" 2>/dev/null || stat -c%s "$OUT/$id.gif")" -le 3145728 ] && break
  done
  echo "$id.gif $(du -h "$OUT/$id.gif" | cut -f1)"
done
