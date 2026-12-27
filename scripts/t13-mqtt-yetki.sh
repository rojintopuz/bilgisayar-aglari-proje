#!/usr/bin/env bash
# T13 - MQTT kimlik doğrulama ve yetki testleri. Önce scripts/start.sh çalışmış olmalı.
# Çıktı: evidence/T13_<tarih>_<saat>_mqtt-yetki.txt   Süre: yaklaşık 80 sn
set -uo pipefail
cd "$(dirname "$0")/.."
OUT="evidence/T13_$(date +%F_%H%M%S)_mqtt-yetki.txt"
CSV=results/raw/canli/collector.csv
T1=campus/g04/sensor1/temperature
T2=campus/g04/sensor2/occupancy
HATA=0

# Komut konteyner İÇİNDE çalışır; parola orada ortam değişkeni olduğundan kanıta yazılmaz
ic() { local s=$1; shift; docker compose exec -T "$s" sh -c "$*" 2>&1; }
B='-h broker -p 8883 -V 5 --cafile /certs/ca.crt'
K='-u "$MQTT_USER" -P "$MQTT_PASSWORD"'

# test_et <başlık> <servis> <komut> <çıktıda beklenen ifade>
test_et() {
  echo; echo "### $1"; echo "[$2] \$ $3"
  local c; c=$(ic "$2" "$3"); echo "${c:-(çıktı yok)}"
  if grep -qiE "$4" <<<"$c"; then echo "SONUÇ: GEÇTİ"; else echo "SONUÇ: KALDI (beklenen: $4)"; HATA=1; fi
}
say() { awk -F, -v s="$1" 'NR>1 && $3==s' "$CSV" 2>/dev/null | wc -l; }

calistir() {
  echo "T13 MQTT yetki testleri - Grup 4 - $(date -Is)"
  echo; echo "### 0. Broker ana makineye port açmıyor, yalnız 8883 dinliyor"
  echo "yayınlanan port: $(docker inspect -f '{{json .HostConfig.PortBindings}}' "$(docker compose ps -q broker)")"
  docker compose logs --no-log-prefix broker | grep -i 'listen socket' | sort -u

  echo; echo "### 1. Pozitif: 60 sn normal veri akışı"
  local a1 a2 b1 b2; a1=$(say sensor1); a2=$(say sensor2); sleep 60
  b1=$(say sensor1); b2=$(say sensor2)
  echo "60 sn içinde CSV'ye eklenen: sensor1=$((b1-a1)) sensor2=$((b2-a2)) (beklenen: yaklaşık 60)"
  tail -n 4 "$CSV"
  if (( b1-a1 >= 58 && b2-a2 >= 58 )); then echo "SONUÇ: GEÇTİ"; else echo "SONUÇ: KALDI"; HATA=1; fi

  test_et "2. Anonim bağlantı reddedilir" sensor1 \
    "mosquitto_pub $B -t $T1 -m x" 'not authori[sz]ed'
  test_et "3. Yanlış parola reddedilir" sensor1 \
    "mosquitto_pub $B -u sensor1 -P yanlis-parola -t $T1 -m x" 'not authori[sz]ed'
  test_et "4. sensor1 başka konuya (sensor2) yazamaz" sensor1 \
    "mosquitto_pub $B $K -i t13-s1 -q 1 -t $T2 -m T13-YASAK" 'not authori[sz]ed'
  test_et "5. collector yayın yapamaz" collector \
    "mosquitto_pub $B $K -i t13-col -q 1 -t $T1 -m T13-YASAK" 'not authori[sz]ed'
  # Mosquitto aboneliği kabul eder (SUBACK) ama okuma yetkisi yoksa mesajı TESLİM ETMEZ.
  # SUBACK sayısı, "0 mesaj"ın bağlantı hatasından kaynaklanmadığını gösterir.
  local SAY='> /tmp/t13; echo "SUBACK=$(grep -c "received SUBACK" /tmp/t13) mesaj=$(grep -c "received PUBLISH" /tmp/t13)"'
  test_et "6. sensor1 sensor2'nin verisini okuyamaz (5 sn dinle, mesaj gelmemeli)" sensor1 \
    "mosquitto_sub $B $K -i t13-oku -t $T2 -d -W 5 $SAY" 'SUBACK=1 mesaj=0$'
  test_et "7. Kontrol: collector aynı konuyu okuyabilir (5 sn)" collector \
    "mosquitto_sub $B $K -i t13-oku2 -t $T2 -d -W 5 $SAY" 'SUBACK=1 mesaj=[1-9]'
  test_et "8. Şifresiz 1883 kapalı" sensor1 \
    "mosquitto_pub -h broker -p 1883 -V 5 $K -t $T1 -m x" 'refused'
  local PY='import socket,ssl,sys; c=ssl.create_default_context(cafile=sys.argv[1] if len(sys.argv)>1 else None); print(c.wrap_socket(socket.create_connection(("broker",8883),5),server_hostname="broker").version(), "dogrulandi")'
  test_et "9a. TLS: broker sertifikası bizim CA ile doğrulanır" sensor1 \
    "python -c '$PY' /certs/ca.crt 2>&1 | tail -n 1" 'TLSv1\.[23] dogrulandi'
  test_et "9b. TLS: bizim CA verilmezse doğrulama başarısız olur" sensor1 \
    "python -c '$PY' 2>&1 | tail -n 1" 'CERTIFICATE_VERIFY_FAILED'

  echo; echo "### 10. Reddedilen yazmalar collector'a ulaşmadı ve broker loguna düştü"
  docker compose logs --no-log-prefix --since 60s broker | grep -E 'Denied PUBLISH|not authori[sz]ed' | tail -n 6
  # Bozuk mesaj collector'a ulaşsaydı logunda "bozuk mesaj" görünürdü
  local red bozuk
  red=$(docker compose logs --since 60s broker | grep -cE "Denied PUBLISH from t13-(s1|col)")
  bozuk=$(docker compose logs --since 60s collector | grep -c 'bozuk mesaj')
  echo "reddedilen yazma=$red (beklenen 2), collector'a sızan=$bozuk (beklenen 0)"
  if [ "$red" = 2 ] && [ "$bozuk" = 0 ]; then echo "SONUÇ: GEÇTİ"; else echo "SONUÇ: KALDI"; HATA=1; fi
  echo; [ $HATA = 0 ] && echo "GENEL SONUÇ: TÜM TESTLER GEÇTİ" || echo "GENEL SONUÇ: BAŞARISIZ TEST VAR"
}
calistir > >(tee "$OUT") 2>&1
wait $! 2>/dev/null
echo "Kaydedildi: $OUT"
exit $HATA
