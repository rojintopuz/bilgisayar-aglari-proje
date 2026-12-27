# MQTT güvenliği ve deneyleri (T08, T09, T10, T13, T20)

Sorumlu: Altyn Baktybekova

## Güvenlik ayarları

| Konu | Ayar | Dosya |
|---|---|---|
| Şifreleme | Yalnız TLS 8883; şifresiz 1883 açılmaz | `config/mosquitto/mosquitto.conf` |
| Sunucu kimliği | Yerel CA'nın imzaladığı sertifika (`DNS:broker`); istemciler `ca.crt` ile doğrular | `scripts/mqtt-gizli-uret.sh` |
| İstemci kimliği | Kullanıcı adı ve parola; anonim erişim kapalı | `.env`, `secrets/` (repoya girmez) |
| Yetki | Kullanıcı ve konu bazlı ACL | `config/mosquitto/acl` |

CA özel anahtarı `secrets/mqtt-ca/` altında kalır ve hiçbir konteynere bağlanmaz.

## ACL yöntemi

Mosquitto'nun `acl_file` yöntemi kullanılır. Dosyada yazmayan her erişim reddedilir.

| Kullanıcı | `campus/g04/sensor1/temperature` | `campus/g04/sensor2/occupancy` | Diğer konular |
|---|---|---|---|
| sensor1 | yazar | yok | yok |
| sensor2 | yok | yazar | yok |
| collector | okur | okur | yok |

Yasağın istemcide görünüşü işleme göre değişir:

- **Yazma, QoS 1:** broker PUBACK içinde "Not authorized" döner.
- **Yazma, QoS 0:** cevap paketi yoktur; istemci reddi görmez, yalnız broker loguna `Denied PUBLISH` düşer. Bu yüzden T13 testleri QoS 1 kullanır.
- **Okuma:** abonelik kabul edilir (SUBACK) ama mesaj teslim edilmez.

## Çalıştırma

```bash
scripts/start.sh               # her şeyi açar, eksik parola ve sertifikayı üretir
scripts/t13-mqtt-yetki.sh      # T13 kanıtı -> evidence/   (yaklaşık 80 sn)
DENEME=1 scripts/mqtt-deney.sh P0 P1 P2    # hızlı deneme, veri sayılmaz
scripts/mqtt-deney.sh P0       # 6 koşu, yaklaşık 15 dk
scripts/mqtt-deney.sh P1 P2    # 12 koşu, yaklaşık 30 dk
```

## Ham veri (T16/T17 için)

`results/raw/mqtt/<run_id>.csv`: `run_id, topic, sensor_id, seq, sent_at, received_at, value, qos, dup`

`results/raw/mqtt/kosular.csv`: koşu başına bir satır; profil, QoS, tekrar, planlanan ve alınan benzersiz mesaj sayısı, durum.

- Benzersiz teslim oranı = benzersiz `(sensor_id, seq)` / 120.
- Yinelenme = satır sayısı − benzersiz `(sensor_id, seq)`.
- Gecikme = `received_at − sent_at`. Tüm konteynerler aynı makinenin saatini kullandığı için saat farkı hatası yoktur.
- `status` değeri `hata` olan koşu silinmez; aynı profil yeniden koşulur, yeni `run_id` alır.

netem kuralı sensörün çıkışına uygulanır; broker → collector yolu bozulmaz.

## Beklenti

MQTT, TCP üzerinde çalışır ve TCP kaybolan paketi kendisi yeniden gönderir. Bu yüzden P2'de QoS 0 da tam teslim verebilir; %1 kaybın etkisi teslim oranından çok gecikmede görünebilir. QoS 1'in farkı asıl bağlantı koptuğunda ortaya çıkar.

## Yapay zekâ kullanımı

Bu belge ile `config/mosquitto/`, `src/mqtt/`, `compose.deney.yaml`, `scripts/mqtt-*.sh`, `scripts/t13-mqtt-yetki.sh` ve `compose.yaml` içindeki MQTT servisleri Claude ile yazıldı. Bu not `contributions.md` dosyasına da eklenecek.
