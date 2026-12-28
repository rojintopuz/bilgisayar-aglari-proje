## 5. MQTT yetkilendirme testleri

Sorumlu: Altyn Baktybekova

### 5.1 Broker'ın güvenlik ayarları

Sensör verisi Eclipse Mosquitto 2.0.23 üzerinden taşınır. İstemciler MQTT 5 ile bağlanır. Bir mesajın kabul edilmesi için üç denetimden geçmesi gerekir:

| Katman | Cevapladığı soru | Ayar |
|---|---|---|
| TLS | Doğru broker'a mı bağlandım, hat şifreli mi? | Yalnız 8883 dinlenir. Broker sertifikasını yerel CA imzalar, istemciler `ca.crt` ile doğrular |
| Kimlik doğrulama | Bağlanan kim? | `allow_anonymous false`; sensor1, sensor2 ve collector için ayrı kullanıcı adı ve parola |
| Yetkilendirme | Bu işlemi yapabilir mi? | `acl_file` ile kullanıcı ve konu bazlı izin |

Ayarlar `config/mosquitto/mosquitto.conf` dosyasındadır. Parolalar ve anahtarlar `scripts/mqtt-gizli-uret.sh` ile yerelde üretilir, repoya girmez. CA özel anahtarı hiçbir konteynere bağlanmaz.

### 5.2 ACL yöntemi

Mosquitto'nun dosya tabanlı ACL yöntemi kullanıldı (`config/mosquitto/acl`). Dosyada açıkça izin verilmeyen her erişim reddedilir. Her kullanıcı yalnız işi için gereken izni alır:

| Kullanıcı | `campus/g04/sensor1/temperature` | `campus/g04/sensor2/occupancy` |
|---|---|---|
| sensor1 | yazar | erişemez |
| sensor2 | erişemez | yazar |
| collector | okur | okur |

Böylece sensor1'in parolası ele geçse bile sensor2 adına veri gönderilemez.

### 5.3 Testler ve sonuçları

Testler 25 Aralık 2026'da `scripts/t13-mqtt-yetki.sh` ile yapıldı. Tüm çıktı `evidence/T13_2026-12-25_181938_mqtt-yetki.txt` dosyasındadır.

| Test | Beklenen | Gözlenen |
|---|---|---|
| 60 sn normal veri akışı | Sensör başına yaklaşık 60 mesaj | sensor1: 60, sensor2: 60 |
| Anonim bağlantı | Ret | `Not authorized` |
| Yanlış parola | Ret | `Not authorized` |
| sensor1, sensor2'nin konusuna yazar | Ret | `Publish 1 failed: Not authorized` |
| collector yayın yapar | Ret | `Publish 1 failed: Not authorized` |
| sensor1, sensor2'nin konusunu dinler (5 sn) | Mesaj gelmez | Abonelik kabul edildi, 0 mesaj |
| collector aynı konuyu dinler (kontrol, 5 sn) | Mesaj gelir | 5 mesaj |
| Şifresiz 1883 portu | Kapalı | `Connection refused` |
| Yerel CA ile TLS doğrulaması | Başarılı | TLSv1.3, doğrulandı |
| Yerel CA verilmeden TLS doğrulaması | Başarısız | `CERTIFICATE_VERIFY_FAILED` |

Reddedilen iki yazma denemesi broker loguna `Denied PUBLISH` olarak düştü ve hiçbiri collector'a ulaşmadı.

Yasak, işleme göre farklı görünür. QoS 1 ile yazmada broker, onay paketinde (PUBACK) ret nedenini bildirir. QoS 0'da onay paketi olmadığı için gönderen reddi göremez; bu nedenle yazma testleri QoS 1 ile yapıldı. Okumada ise Mosquitto aboneliği kabul eder, fakat mesajı teslim etmez. Collector ile yapılan kontrol testi, sensor1'in gördüğü "0 mesaj" sonucunun yayının durmasından değil yetki eksikliğinden kaynaklandığını gösterir.

### 5.4 Ağ yalıtımı ile ACL farkı

Bu iki önlem farklı katmanlarda çalışır ve birbirinin yerini tutmaz:

- **Ağ yalıtımı** IP düzeyindedir ve hangi konteynerin hangi adrese ulaşabileceğini belirler. sensor1, app1'in adresine bağlanamaz (`evidence/T12_2026-12-28_005705_ag-kaniti.txt`).
- **ACL** uygulama düzeyindedir. sensor1 broker'a ulaşabilir ve ulaşmalıdır; ACL, bağlandıktan sonra hangi konuya yazabileceğini belirler.

Ağ yalıtımı, sensor1'in sensor2'nin konusuna yazmasını engelleyemez; çünkü iki sensör de aynı broker'a aynı porttan bağlanır. ACL de sensor1'in başka bir sunucuya IP düzeyinde bağlanmasını engelleyemez.

### 5.5 QoS 0 neden %1 kayıpta da %100 ulaştı?

Her profil ve QoS için 3 tekrar yapıldı, her tekrarda 240 mesaj üretildi (`results/ozet/mqtt_tekrarlar.csv`, `results/ozet/mqtt_ozet.csv`). 18 koşunun hepsinde teslim oranı %100, yinelenen mesaj sayısı 0'dır. Gecikmeler şöyledir:

| Profil | QoS | Medyan, T1 / T2 / T3 (ms) | Medyan ort. (min–maks) | En uzun, T1 / T2 / T3 (ms) |
|---|---|---|---|---|
| P0 | 0 | 1,6 / 1,5 / 1,0 | 1,4 (1,0–1,6) | 5 / 41 / 11 |
| P0 | 1 | 1,5 / 1,2 / 1,6 | 1,4 (1,2–1,6) | 38 / 42 / 43 |
| P1 | 0 | 53,5 / 56,8 / 54,8 | 55,1 (53,5–56,8) | 106 / 64 / 118 |
| P1 | 1 | 52,1 / 56,0 / 55,6 | 54,6 (52,1–56,0) | 89 / 62 / 65 |
| P2 | 0 | 52,1 / 53,9 / 53,4 | 53,1 (52,1–53,9) | 365 / 315 / 316 |
| P2 | 1 | 53,4 / 52,1 / 54,2 | 53,2 (52,1–54,2) | 316 / 308 / 315 |

QoS 0, MQTT'nin mesajı en fazla bir kez göndereceği ve onay beklemeyeceği anlamına gelir. Ancak MQTT, TCP üzerinde çalışır. netem bir IP paketini düşürdüğünde TCP onay alamaz ve aynı veriyi yeniden gönderir. MQTT bu kaybı hiç görmez; mesaj kaybolmaz, yalnız gecikir.

Ölçümler bu açıklamayla uyumludur. P2'deki 1440 mesajın 13'ü 200 ms'den uzun sürdü; P0 ve P1'de böyle bir mesaj yoktur (`results/raw/MQTT-*.csv`, `gecikme_ms`). Bu oran %0,9'dur ve uygulanan %1 kayba yakındır. Bu mesajların çoğu 308–316 ms sürdü. Linux'ta TCP'nin yeniden gönderme süresi yaklaşık 200 ms artı gidiş dönüş süresidir (burada yaklaşık 50 ms). Yeniden gönderilen paket de 50 ms geciktiği için toplam yaklaşık 300 ms beklenir.

Kaybın etkisi medyanda ve p95'te görünmez, çünkü mesajların yalnız yaklaşık %1'ini etkiler; en uzun gecikmede ortaya çıkar.

Bu sonuç QoS 0'ın her durumda güvenilir olduğunu göstermez. TCP bağlantısı koparsa yoldaki QoS 0 mesajları kaybolabilir, QoS 1 ise onaylanmayan mesajı yeniden bağlanınca tekrar gönderebilir. Deneylerimizde bağlantı kopması denenmedi. Ayrıca netem'in düşürdüğü paket sayısı koşu sonunda kaydedilmediği için yeniden gönderme doğrudan değil, gecikme değerleri üzerinden gösterilmiştir.
