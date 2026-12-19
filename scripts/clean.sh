#!/usr/bin/env bash
# Temiz proje durumuna döner: konteynerler, ağlar ve proje birimleri silinir.
# results/ ve evidence/ altındaki dosyalara DOKUNMAZ.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose down --volumes --remove-orphans
