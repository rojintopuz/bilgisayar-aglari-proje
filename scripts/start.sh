#!/usr/bin/env bash
# Tüm servisleri tek komutla açar. İlk çalıştırmada imaj indirmek için internet gerekir.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose config --quiet
docker compose up -d --build
docker compose ps
