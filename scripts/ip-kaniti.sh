#!/usr/bin/env bash
# Görev 2 kanıtı: her konteynerin IP adresleri ve rotaları (ip addr / ip route).
# Yer tutucu imajlarda ip komutu olmadığı için konteynerin ağ ad alanına
# geçici bir yardımcı konteyner (Caddy imajındaki BusyBox ip) bağlanarak okunur.
# Çıktı: evidence/T12_<tarih>_<saat>_ip-addr-route.txt
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="evidence/T12_$(date +%F_%H%M%S)_ip-addr-route.txt"
HELPER=$(docker compose config --images | grep '^caddy:' | head -1)
{
  echo "=== $(date -Is) ==="
  echo "Yardımcı imaj: $HELPER"
  for s in $(docker compose config --services | sort); do
    cid=$(docker compose ps -q "$s")
    [ -z "$cid" ] && { echo; echo "### $s: çalışmıyor"; continue; }
    echo; echo "################ $s ################"
    echo "--- ip -4 addr"
    docker run --rm --network "container:$cid" "$HELPER" ip -4 addr show | grep -E '^[0-9]+:|inet '
    echo "--- ip route"
    docker run --rm --network "container:$cid" "$HELPER" ip route
  done
} 2>&1 | tee "$OUT"
echo; echo "Kaydedildi: $OUT"
