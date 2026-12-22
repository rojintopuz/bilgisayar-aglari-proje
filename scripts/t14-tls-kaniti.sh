#!/bin/sh
CA=/tmp/g04-ca.crt
U=https://portal.g04.test
run() { echo; echo "\$ $*"; "$@"; echo "[cikis kodu: $?]"; }
echo "T14 TLS kaniti - Grup 4 - $(date -u +%Y-%m-%dT%H:%M:%SZ) - istemci: $(hostname)"
echo "# DNS: portal.g04.test proxy'ye cozuluyor"
run dig +short portal.g04.test
echo; echo "# /health, yerel CA ile dogrulanarak (curl -k KULLANILMADI)"
run curl -sS -i --cacert $CA $U/health
echo; echo "# Iki ornek cevabi: istekler app1/app2 arasinda dagiliyor"
for i in 1 2 3 4; do run curl -sS --cacert $CA $U/; done
echo; echo "# Negatif test: CA verilmezse dogrulama BASARISIZ olmali"
run curl -sS $U/health
echo; echo "# Sertifika zinciri (openssl)"
echo "\$ openssl s_client -connect portal.g04.test:443 -servername portal.g04.test -CAfile $CA"
openssl s_client -connect portal.g04.test:443 -servername portal.g04.test -CAfile $CA </dev/null 2>/dev/null | grep -E "subject=|issuer=|Verify return code|Protocol|Cipher is"
