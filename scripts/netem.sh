#!/usr/bin/env bash
# T18 - Kontrollü ağ bozulması (Görev 7): netem profili uygulama
# Kullanım (repo kök klasöründe):  scripts/netem.sh <servis> <P0|P1|P2>
#   P0: kural yok (referans) / temizlik   P1: 50 ms gecikme   P2: 50 ms gecikme + %1 kayıp
set -euo pipefail
SERVICE="${1:?Kullanım: $0 <servis> <P0|P1|P2>}"
PROFILE="${2:?Kullanım: $0 <servis> <P0|P1|P2>}"
case "$SERVICE" in
  client1|client2) TARGET=10.77.10.10 ;;   # proxy (users ağı)
  sensor1|sensor2) TARGET=10.77.20.10 ;;   # broker (devices ağı)
  *) echo "Bilinmeyen servis: $SERVICE" >&2; exit 1 ;;
esac
case "$PROFILE" in
  P0) NETEM="" ;;
  P1) NETEM="delay 50ms" ;;
  P2) NETEM="delay 50ms loss 1%" ;;
  *) echo "Profil P0, P1 veya P2 olmalı" >&2; exit 1 ;;
esac
STAMP=$(date +%Y-%m-%d_%H%M%S)
OUT="evidence/T18_${STAMP}_${SERVICE}_${PROFILE}.txt"
mkdir -p evidence
run() { docker compose exec -T "$SERVICE" sh -c "$1"; }
# Doğru çıkış arayüzü: hedefe giden rotanın arayüzü
IFACE=$(run "ip -o route get $TARGET" | awk '{for(i=1;i<=NF;i++) if($i=="dev"){print $(i+1); exit}}')
[ -n "$IFACE" ] || { echo "Arayüz bulunamadı" >&2; exit 1; }
{
  echo "# T18 netem | servis=$SERVICE profil=$PROFILE arayuz=$IFACE hedef=$TARGET zaman=$STAMP"
  echo "## 1) Eski kural siliniyor"
  run "tc qdisc del dev $IFACE root 2>/dev/null || true"
  run "tc qdisc show dev $IFACE"
  echo "## 2) Önce ping"
  run "ping -c 10 -i 0.2 $TARGET | tail -3"
  echo "## 3) Profil uygulanıyor"
  if [ -n "$NETEM" ]; then
    run "tc qdisc add dev $IFACE root netem $NETEM"
    echo "tc qdisc add dev $IFACE root netem $NETEM"
  else
    echo "P0: kural eklenmedi (referans)"
  fi
  echo "## 4) qdisc kaydı"
  run "tc -s qdisc show dev $IFACE"
  echo "## 5) Sonra ping"
  run "ping -c 10 -i 0.2 $TARGET | tail -3"
} 2>&1 | tee "$OUT"
echo "Kayıt dosyası: $OUT"
