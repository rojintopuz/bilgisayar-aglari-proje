#!/usr/bin/env bash
# T04/T12: ağ üyeliği ve iki doğrudan erişim yasağı için kanıt toplar.
# Çıktı: evidence/T12_<tarih>_<saat>_ag-kaniti.txt (eski kanıtın üzerine yazmaz)
set -uo pipefail
cd "$(dirname "$0")/.."
OUT="evidence/T12_$(date +%F_%H%M%S)_ag-kaniti.txt"
P="${COMPOSE_PROJECT_NAME:-g04-kampus}"

# Konteynerden TCP bağlantı denemesi (2 sn timeout), bash ile.
# client (Debian) ve sensör (python-slim) imajlarının ikisinde de bash ve timeout var.
tcp_test() {  # $1=kaynak servis  $2=hedef IP  $3=port
  local cikti kod
  cikti=$(docker compose exec -T "$1" timeout 2 bash -c "echo TEST-CALISTI; exec 3<>/dev/tcp/$2/$3" 2>&1)
  kod=$?
  if [[ "$cikti" != *TEST-CALISTI* ]]; then
    echo "TEST CALISMADI (kanıt sayılmaz): $cikti"
  elif [ "$kod" -eq 0 ]; then
    echo "BAGLANDI"
  elif [ "$kod" -eq 124 ]; then
    echo "BASARISIZ: 2 sn içinde cevap yok (timeout)"
  else
    echo "BASARISIZ: ${cikti##*: }"
  fi
}

{
  echo "=== $(date -Is) ==="
  echo; echo "### docker compose ps"; docker compose ps
  for n in users devices backend; do
    echo; echo "### Ağ: ${P}_$n"
    docker network inspect "${P}_$n" --format \
      'Alt ağ: {{range .IPAM.Config}}{{.Subnet}} (geçit {{.Gateway}}){{end}}  internal={{.Internal}}{{println}}{{range .Containers}}  {{.Name}}  {{.IPv4Address}}{{println}}{{end}}'
  done
  echo; echo "### Pozitif kontrol 1: proxy -> app1:8080 (bağlanmalı)"
  docker compose exec -T proxy wget -qO- -T 2 http://10.77.30.21:8080/ >/dev/null && echo "BAGLANDI" || echo "BASARISIZ"
  echo; echo "### Pozitif kontrol 2: client1 -> proxy 10.77.10.10:443 (bağlanmalı)"
  tcp_test client1 10.77.10.10 443
  echo; echo "### Yasak 1: client1 -> app1 10.77.30.21:8080 (engelli olmalı)"
  tcp_test client1 10.77.30.21 8080
  echo; echo "### Yasak 2: sensor1 -> app1 10.77.30.21:8080 (engelli olmalı)"
  tcp_test sensor1 10.77.30.21 8080
} | tee "$OUT"
echo; echo "Kaydedildi: $OUT"
