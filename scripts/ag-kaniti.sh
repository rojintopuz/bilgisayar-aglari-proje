#!/usr/bin/env bash
# T04/T12: ağ üyeliği ve iki doğrudan erişim yasağı için kanıt toplar.
# Çıktı: evidence/T12_<tarih>_ag-kaniti.txt
set -uo pipefail
cd "$(dirname "$0")/.."
OUT="evidence/T12_$(date +%F)_ag-kaniti.txt"
P=g04-kampus

# Konteynerden TCP bağlantı denemesi (2 sn timeout), python ile
tcp_test() {  # $1=kaynak servis  $2=hedef IP  $3=port
  docker compose exec -T "$1" python3 -c "
import socket,sys
s=socket.socket(); s.settimeout(2)
try:
    s.connect(('$2',$3)); print('BAGLANDI (izinli)')
except Exception as e:
    print('BASARISIZ (engelli):', type(e).__name__, e)
" 2>&1
}

{
  echo "=== $(date -Is) ==="
  echo; echo "### docker compose ps"; docker compose ps
  for n in users devices backend; do
    echo; echo "### Ağ: ${P}_$n"
    docker network inspect "${P}_$n" --format \
      'Alt ağ: {{range .IPAM.Config}}{{.Subnet}} (geçit {{.Gateway}}){{end}}  internal={{.Internal}}{{println}}{{range .Containers}}  {{.Name}}  {{.IPv4Address}}{{println}}{{end}}'
  done
  echo; echo "### Pozitif kontrol: proxy -> app1:8080 (backend, izinli olmalı)"
  docker compose exec -T proxy wget -qO- -T 2 http://10.77.30.21:8080/ >/dev/null && echo "BAGLANDI (izinli)" || echo "BASARISIZ"
  echo; echo "### Yasak 1: client1 -> app1 10.77.30.21:8080 (engelli olmalı)"
  tcp_test client1 10.77.30.21 8080
  echo; echo "### Yasak 2: sensor1 -> app1 10.77.30.21:8080 (engelli olmalı)"
  tcp_test sensor1 10.77.30.21 8080
} | tee "$OUT"
echo; echo "Kaydedildi: $OUT"
