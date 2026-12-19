#!/usr/bin/env bash
# Servisleri durdurur ve konteynerleri/ağları kaldırır. Birimler (volume) korunur.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose down
