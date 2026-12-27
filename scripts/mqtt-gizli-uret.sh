#!/usr/bin/env bash
# T08 - .env parolalarını, MQTT CA'sını, broker sertifikasını ve parola dosyasını üretir.
# Üretilenler .env ve secrets/ altında kalır, repoya girmez. Tekrar çalıştırmak
# güvenlidir: var olanı bozmaz. Baştan üretmek için: rm -rf secrets
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
CA=secrets/mqtt-ca            # ca.key burada; HİÇBİR konteynere bağlanmaz
BR=secrets/mqtt/broker        # yalnız broker'a bağlanır
IS=secrets/mqtt/istemci       # sensörlere ve collector'a: yalnız ca.crt
IMAGE=$(awk '$1=="image:" && $2 ~ /^eclipse-mosquitto/ {print $2}' compose.yaml)
mkdir -p "$CA" "$BR" "$IS"
chmod 755 "$BR" "$IS"         # konteynerdeki farklı kullanıcı klasöre girebilsin

# 1) .env: yoksa örnekten oluştur, "degistir-beni" yerine rastgele parola koy
[ -f .env ] || cp .env.example .env
while grep -q 'degistir-beni' .env; do
  sed -i "0,/degistir-beni/s//$(openssl rand -hex 16)/" .env
done
grep -q '^HOST_UID=' .env || printf '\nHOST_UID=%s\nHOST_GID=%s\n' "$(id -u)" "$(id -g)" >> .env

# 2) Yerel CA ve broker sertifikası (sertifikadaki ad: broker)
if [ ! -f "$BR/server.crt" ]; then
  openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 365 \
    -keyout "$CA/ca.key" -out "$CA/ca.crt" -subj "/O=Grup 4/CN=g04 MQTT Yerel CA" \
    -addext "keyUsage=critical,keyCertSign,cRLSign" 2>/dev/null
  openssl req -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes \
    -keyout "$BR/server.key" -out "$CA/server.csr" -subj "/O=Grup 4/CN=broker" 2>/dev/null
  openssl x509 -req -in "$CA/server.csr" -CA "$CA/ca.crt" -CAkey "$CA/ca.key" \
    -CAcreateserial -days 365 -out "$BR/server.crt" 2>/dev/null -extfile <(printf '%s\n' \
      "subjectAltName=DNS:broker" "extendedKeyUsage=serverAuth" \
      "keyUsage=critical,digitalSignature" "basicConstraints=critical,CA:FALSE" \
      "authorityKeyIdentifier=keyid" "subjectKeyIdentifier=hash")
  cp "$CA/ca.crt" "$BR/ca.crt"; cp "$CA/ca.crt" "$IS/ca.crt"
  chmod 644 "$BR/ca.crt" "$BR/server.crt" "$IS/ca.crt"
  echo "MQTT: CA ve broker sertifikası üretildi"
fi

# 3) Parola dosyası: .env değiştiyse yeniden üretilir. Özel anahtar ve parola
#    dosyasını yalnız konteynerdeki mosquitto kullanıcısı okuyabilir (chown + 600).
if [ ! -f "$BR/passwd" ] || [ .env -nt "$BR/passwd" ]; then
  docker run --rm -i --user 0 --env-file .env -v "$PWD/$BR:/s" --entrypoint sh "$IMAGE" -c '
    set -e
    rm -f /s/passwd; touch /s/passwd; chmod 600 /s/passwd
    mosquitto_passwd -b /s/passwd "$MQTT_SENSOR1_USER"   "$MQTT_SENSOR1_PASSWORD"
    mosquitto_passwd -b /s/passwd "$MQTT_SENSOR2_USER"   "$MQTT_SENSOR2_PASSWORD"
    mosquitto_passwd -b /s/passwd "$MQTT_COLLECTOR_USER" "$MQTT_COLLECTOR_PASSWORD"
    chown mosquitto:mosquitto /s/passwd /s/server.key'
  echo "MQTT: parola dosyası üretildi"
  # Broker zaten çalışıyorsa yeni parolaları okusun
  if [ -n "$(docker compose ps -q broker 2>/dev/null)" ]; then docker compose restart broker; fi
fi
