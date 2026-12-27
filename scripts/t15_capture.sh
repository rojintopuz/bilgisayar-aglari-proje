#!/usr/bin/env bash
# T15 - DNS ve PCAP (Görev 3): client1 içinden iki kısa yakalama
#   1) DNS: portal.g04.test sorgusu (Docker yerleşik DNS 127.0.0.11)
#   2) ARP + TCP üçlü el sıkışması + TLS el sıkışması (HTTPS, HTTP/1.1)
# Kullanım (repo kökünde, proxy HTTPS ayarlıyken):  scripts/t15_capture.sh
set -euo pipefail

D=$(date +%F)
mkdir -p evidence
ex() { docker compose exec -T client1 sh -c "$1"; }

# CA sertifikası (yalnız kök sertifika; özel anahtar kopyalanmaz)
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt /tmp/g04-ca.crt
docker compose cp /tmp/g04-ca.crt client1:/tmp/g04-ca.crt

echo "== 1) DNS karşılaştırması"
{
  echo "## dig (client1 içinden)"
  ex "cat /etc/resolv.conf; dig portal.g04.test"
  echo "## Gerçek konteyner adresi (docker inspect)"
  docker inspect -f '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{$v.IPAddress}}{{println}}{{end}}' "$(docker compose ps -q proxy)"
} 2>&1 | tee "evidence/T15_${D}_dns-karsilastirma.txt"

echo "== 2) DNS PCAP (any arayüzü, loopback dahil)"
# Docker DNS paketleri NAT ile rastgele porta yönlendirildiği için "port 53" yerine adres filtresi
ex "rm -f /tmp/dns.pcap; (timeout 6 tcpdump -i any -U -w /tmp/dns.pcap host 127.0.0.11 >/dev/null 2>&1 &) ; sleep 1; dig +short portal.g04.test; sleep 6"
docker compose cp client1:/tmp/dns.pcap "evidence/T15_${D}_dns.pcap"

echo "== 3) ARP + TCP + TLS PCAP (eth0)"
# ARP isteğini görebilmek için önce komşu tablosu temizlenir (NET_ADMIN yalnız client1'de var)
ex "rm -f /tmp/https.pcap; ip neigh flush dev eth0; (timeout 8 tcpdump -i eth0 -U -w /tmp/https.pcap 'arp or host 10.77.10.10' >/dev/null 2>&1 &) ; sleep 1; curl -sS --http1.1 --cacert /tmp/g04-ca.crt https://portal.g04.test/health; echo; sleep 8"
docker compose cp client1:/tmp/https.pcap "evidence/T15_${D}_arp-tcp-tls.pcap"

echo "== 4) Paket numaralı özet"
for f in dns https; do
  echo "---- $f.pcap"
  ex "tcpdump -nn -# -r /tmp/$f.pcap 2>/dev/null"
done 2>&1 | tee "evidence/T15_${D}_paket-ozeti.txt"

echo "Bitti. Dosyalar evidence/ altında: T15_${D}_*"
