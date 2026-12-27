#!/usr/bin/env bash
# Tüm servisleri tek komutla açar. İlk çalıştırmada imaj indirmek için internet gerekir.
set -euo pipefail
cd "$(dirname "$0")/.."
scripts/mqtt-gizli-uret.sh   # .env, MQTT sertifikaları ve parola dosyası (yoksa üretir)
docker compose config --quiet
docker compose build app1 client1 sensor1
docker compose up -d
docker compose ps
