#!/usr/bin/env bash
# T20 - MQTT deneyleri. Her profilde QoS 0/1 x 3 tekrar.
# Kullanım:  scripts/mqtt-deney.sh P0        (6 koşu, yaklaşık 15 dk)
#            scripts/mqtt-deney.sh P0 P1 P2  (18 koşu, yaklaşık 45 dk)
# Deneme:    DENEME=1 scripts/mqtt-deney.sh P0   (kısa koşu, veri sayılmaz)
# Çıktı:     results/raw/mqtt/<run_id>.csv  ve  results/raw/mqtt/kosular.csv
set -euo pipefail
cd "$(dirname "$0")/.."
[ $# -gt 0 ] || { echo "Kullanım: $0 <P0|P1|P2> [...]" >&2; exit 1; }
for p in "$@"; do [[ $p =~ ^P[012]$ ]] || { echo "Geçersiz profil: $p" >&2; exit 1; }; done

COUNT=120 BEKLE=15 TEKRAR=3 KLASOR=mqtt
# DENEME=1: betiği hızlı sınamak için kısa koşu; canli/ altına yazar (git'e girmez)
if [ "${DENEME:-0}" = 1 ]; then COUNT=5 BEKLE=2 TEKRAR=1 KLASOR=canli/deneme; fi
DIR="results/raw/$KLASOR"; META="$DIR/kosular.csv"; mkdir -p "$DIR"
[ -f "$META" ] || echo "run_id,profile,qos,rep,started_at,ended_at,planned_per_sensor,received_sensor1,received_sensor2,status" > "$META"

DC="docker compose -f compose.yaml -f compose.deney.yaml"
bitir() {   # hata veya Ctrl+C olsa bile normal moda dön (netem kuralı da silinir)
  echo "Normal moda dönülüyor..."; docker compose up -d sensor1 sensor2 collector
}
trap bitir EXIT
$DC up -d broker sensor1 sensor2 collector

say() { awk -F, -v s="$2" 'NR>1 && $3==s && !g[$4]++ {n++} END {print n+0}' "$1"; }  # benzersiz seq

kosu() {   # $1=profil $2=qos $3=tekrar
  local id="mqtt_$1_q$2_r$3_$(date +%Y%m%d-%H%M%S)" t0 t1 durum=ok p1 p2 pc
  local csv="$DIR/$id.csv"
  echo "--- $id"
  $DC exec -T collector python collector.py --run-id "$id" --out "/data/$KLASOR/$id.csv" & pc=$!
  for _ in $(seq 50); do
    $DC exec -T collector test -f /tmp/collector.hazir && break; sleep 0.2
  done
  $DC exec -T collector test -f /tmp/collector.hazir || { echo "collector hazır olmadı" >&2; exit 1; }
  t0=$(date -Is)
  $DC exec -T sensor1 python sensor.py --qos "$2" --count "$COUNT" & p1=$!
  $DC exec -T sensor2 python sensor.py --qos "$2" --count "$COUNT" & p2=$!
  wait $p1 || durum=hata
  wait $p2 || durum=hata
  sleep "$BEKLE"                       # geç gelen mesajlar için bekleme
  $DC exec -T collector sh -c 'kill $(cat /tmp/collector.pid)'
  wait $pc || durum=hata
  t1=$(date -Is)
  local n1 n2; n1=$(say "$csv" sensor1); n2=$(say "$csv" sensor2)
  echo "$id,$1,$2,$3,$t0,$t1,$COUNT,$n1,$n2,$durum" >> "$META"
  echo "    alınan (benzersiz): sensor1=$n1/$COUNT sensor2=$n2/$COUNT durum=$durum"
}

for profil in "$@"; do
  # Büşra'nın T18 betiği: kuralı sensör çıkışına uygular, qdisc + ping kanıtı kaydeder
  scripts/netem.sh sensor1 "$profil"
  scripts/netem.sh sensor2 "$profil"
  for r in $(seq "$TEKRAR"); do for q in 0 1; do kosu "$profil" "$q" "$r"; done; done
done
echo "Bitti. Özet: $META"
