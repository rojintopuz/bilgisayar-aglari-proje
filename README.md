# Akıllı Kampüs Ağı — Bilgisayar Ağları Projesi (Grup 4)

Bilgisayar Ağları dersi 2026–2027 dönem projesi. Teslim tarihi: **1 Ocak 2027**.

## Proje tanımı

Tek bir Linux makinesinde, Docker Engine ve Docker Compose ile ağları birbirinden ayrılmış bir kampüs ortamı kuruyoruz. Ortamda bir web hizmeti (HTTPS arkasında iki uygulama örneği) ve IoT sensör iletişimi (MQTT) birlikte çalışıyor. Amaç sistemin yalnızca çalıştığını değil; yetkisiz erişimi engellediğini, ağ koşulları kötüleştiğinde nasıl davrandığını ve bir web sunucusu durduğunda hizmetin nasıl sürdüğünü ölçümlerle göstermek.

Grup numaramız 4 olduğu için her yerde `gXX = g04` kullanılır:

- MQTT konuları: `campus/g04/sensor1/temperature`, `campus/g04/sensor2/...`
- Proxy takma adı: `portal.g04.test`
- Teslim paketi: `BA_2026_2027_grup4.zip`

### Mimari

| Ağ | Alt ağ (öneri) | Üyeler |
|---|---|---|
| `users` | 10.77.10.0/24 | client1, client2, proxy |
| `devices` | 10.77.20.0/24 | sensor1, sensor2, broker |
| `backend` (`internal: true`) | 10.77.30.0/24 | proxy, app1, app2, broker, collector |

| Bileşen | Görevi |
|---|---|
| `proxy` | Caddy: yerel CA ile HTTPS, app1/app2 arasında yük dağıtımı, aktif sağlık kontrolü |
| `app1`, `app2` | Aynı web uygulamasının iki örneği; `/health` 200 döner, cevapta örnek kimliği görünür |
| `broker` | Eclipse Mosquitto: MQTT 5, TLS 8883, anonim erişim kapalı, konu bazlı ACL |
| `sensor1`, `sensor2` | Python: saniyede bir JSON mesaj (`sensor_id`, `seq`, `sent_at`, `value`) |
| `collector` | MQTT mesajlarını alım zamanıyla CSV dosyasına yazar |
| `client1`, `client2` | DNS, HTTP, TLS ve erişim testleri buradan çalıştırılır |

Erişim kuralları: client yalnız proxy'ye TCP 443 ile erişir, app IP adreslerine doğrudan erişemez. Sensörler broker'a TCP 8883 ve kimlik doğrulamayla bağlanır, yalnız kendi konularına yazabilir. Collector yalnız izinli konuları okur, yazamaz. `proxy` ve `broker` IP yönlendiricisi olarak yapılandırılmaz.

### Deneyler

- **HTTP:** 3 profil (P0 referans, P1 +50 ms, P2 +50 ms ve %1 kayıp) × 3 tekrar × (10 ısınma + 100 istek), HTTP/1.1, toplam 900 ölçüm isteği
- **MQTT:** 3 profil × QoS 0/1 × 3 tekrar = 18 koşu, koşu başına sensör başı 120 mesaj, 15 sn bekleme
- **Kesinti:** saniyede 1 istek, 1 sn timeout; 30. sn app1 durur, 60. sn geri başlar, 90. sn deney biter; 3 tekrar

## Ekip

| Üye | Ana alan | Ödev görevleri |
|---|---|---|
| Rojin Topuz (lider) | Ortam, ağlar, entegrasyon, teslim paketi | Görev 1, 2, 10 |
| Elif Özdemir | Web katmanı ve kesinti | Görev 4, 8, hipotezler (9) |
| Altyn Baktybekova | IoT, MQTT güvenliği | Görev 5, MQTT deneyleri |
| Büşra Dereli | Protokol analizi ve ağ bozulması | Görev 3, 7, HTTP deneyleri |
| Eylem Cafcav | Ölçüm, analiz, grafikler | Görev 6, grafikler |

Herkes kendi alanının kodunu, kanıtını, rapor bölümünü ve video kısmını sahiplenir. Ayrıntılı görev listesi (T01–T29) ve günlük plan proje yol haritası belgesinde.

## Yol haritası özeti

| Kilometre taşı | Tarih | Bitti sayılması için |
|---|---|---|
| M0 | 13 Ara | Herkesin VM'inde Docker çalışıyor, sürümler kayıtlı; kampüs senaryosu ve iki hipotez yazılı |
| M1 | 20 Ara | Tek komutla tüm servisler açılıyor; HTTPS `--cacert` ile 200; erişim yasakları ve MQTT yetki testleri kanıtlı; ölçüm ve netem betikleri çalışıyor |
| M2 | 26 Ara | 900 HTTP isteği, 18 MQTT koşusu, 3 kesinti tekrarı ve en az iki PCAP repoda; temiz kurulum başka makinede denendi; veri donduruldu |
| M3 | 29 Ara | En az 3 grafik veriden yeniden üretiliyor; rapor v1 hazır; video çekildi |
| Teslim | 1 Oca | Final kabul kontrolü tamam, ZIP yüklendi |

Tüm iş 30 Aralık'ta biter, 31 Aralık yalnız paketleme ve beklenmeyen sorunlar için tampondur.

## Klasör yapısı

```
.
├── README.md             # Bu dosya; son halinde kurulum, çalıştırma, durdurma, temizleme
├── compose.yaml          # Tüm servisler ve üç ağ 
├── .env.example          # Örnek ortam değişkenleri; gerçek .env repoya girmez
├── config/               # Caddy, Mosquitto (ACL, TLS) ve diğer servis ayarları
├── src/                  # Web uygulaması, sensör ve collector kaynak kodu
├── scripts/              # Başlat/durdur/temizle, ağ profili (netem), ölçüm, kesinti ve analiz betikleri
├── results/
│   ├── raw/              # Ham CSV/JSON ölçüm verileri (elle düzenlenmez)
│   └── figures/          # Açıklamalı grafikler
├── evidence/             # Kısa PCAP dosyaları, seçilmiş log ve test çıktıları
├── docs/                 # Topoloji çizimi, rapor taslakları, notlar
└── contributions.md      # Kişi bazında katkı ve yapay zekâ kullanım notları (eklenecek)
```

## Kurulum ve çalıştırma

### Gereksinimler

- Linux (Windows veya macOS kullananlar Linux sanal makinesi kullanır). Ekipte Ubuntu 24.04 ve 26.04 ile denendi.
- Docker Engine ve Docker Compose
- Python 3 (ölçüm ve deney betikleri için)
- Önerilen kaynak: 4 sanal CPU, 6 GB RAM, 20 GB boş alan. İlk imaj indirme internet gerektirir.
- 10.77.0.0/16 aralığı makinede başka bir ağla çakışmamalı:

```bash
ip route | grep -E '10\.77\.' || echo "çakışma yok"
```

### 1. Repoyu indir

```bash
git clone https://github.com/rojintopuz/bilgisayar-aglari-proje.git
cd bilgisayar-aglari-proje
cp .env.example .env
```

`.env` dosyasını kendi değerlerinle doldur. Bu dosya repoya girmez.

### 2. Başlat

```bash
./scripts/start.sh
```

Betik önce `docker compose config --quiet` ile yapılandırmayı denetler, sonra `docker compose up -d --build` ile imajları kurup tüm servisleri açar ve `docker compose ps` ile durumlarını gösterir.

### 3. Doğrula

```bash
docker compose ps
```

Tüm servisler çalışıyor görünmeli.

Ağ ayrımı kanıtı (çıktı `evidence/` altına kaydedilir):

```bash
./scripts/ag-kaniti.sh
```

Pozitif kontrollerde `BAGLANDI`, yasaklarda `BASARISIZ` yazmalı. `TEST CALISMADI` çıkarsa sonuç kanıt sayılmaz.

TLS kanıtı client1 içinde çalışır. Önce Caddy'nin yerel CA sertifikası (özel anahtar değil) client1'e kopyalanır:

```bash
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt /tmp/g04-ca.crt
docker compose cp /tmp/g04-ca.crt client1:/tmp/g04-ca.crt
docker compose exec -T client1 sh < scripts/t14-tls-kaniti.sh
```

CA ile yapılan istekler başarılı olmalı. CA verilmeyen negatif testin hata vermesi (çıkış kodu 60) beklenen sonuçtur.

<!-- Bu bölüm README.md içinde "### 4. Durdur ve temizle" başlığının hemen ÖNCESİNE yapıştırılır. -->

### Deneyleri yeniden çalıştırma

Tüm komutlar repo kök klasöründe ve servisler açıkken çalışır. Her koşu yeni bir
deney kimliğiyle `results/raw/` altına yazılır; eski dosyaların üzerine yazılmaz.

**HTTP (Görev 7, 900 ölçüm isteği):** önce profil uygulanır, sonra üç tekrar ölçülür.

```bash
for p in P0 P1 P2; do
  ./scripts/netem.sh client1 $p          # eski kuralı siler, yenisini ekler, qdisc ve ping kaydeder
  for t in 1 2 3; do python3 scripts/olcum_http.py --profil $p --tekrar $t; done
done
./scripts/netem.sh client1 P0            # profil temizliği
```

**MQTT (18 koşu):** betik netem'i sensörlere kendisi uygular ve her koşuyu ayrı kaydeder.

```bash
./scripts/mqtt-deney.sh P0 P1 P2         # yaklaşık 45 dk
```

Collector'ın ham çıktısı `results/raw/mqtt/` altındadır (asıl ham veri; koşu listesi
`results/raw/mqtt/kosular.csv`). Analiz için her koşu `scripts/olcum_mqtt.py` ile deney
kimliği, profil, QoS ve tekrar bilgisi eklenerek `results/raw/MQTT-*.csv` dosyasına
dönüştürülür. Mesajlar aynıdır, yalnız biçim farklıdır.

```bash
python3 scripts/olcum_mqtt.py --girdi results/raw/mqtt/<koşu>.csv --profil P0 --qos 0 --tekrar 1
```

**Kesinti (Görev 8):**

```bash
for t in 1 2 3; do python3 scripts/kesinti_deneyi.py --tekrar $t; done
```

**Analiz ve grafikler:** özet tablolar `results/ozet/`, grafikler `results/figures/` altına yeniden üretilir.

```bash
sudo apt install python3-matplotlib      # veya: pip install matplotlib
python3 scripts/analiz.py
```

**Kanıt betikleri:** `./scripts/ag-kaniti.sh` ve `./scripts/ip-kaniti.sh` (Görev 2),
`./scripts/t13-mqtt-yetki.sh` (Görev 5), `./scripts/t15_capture.sh` (Görev 3).

### 4. Durdur ve temizle

```bash
./scripts/stop.sh    # konteynerleri ve ağları kaldırır, birimler korunur
./scripts/clean.sh   # birimleri de siler
```

`clean.sh` Caddy'nin yerel CA'sını da siler. Sonraki başlatmada yeni CA üretilir, bu yüzden sertifika client1'e yeniden kopyalanmalıdır. İki betik de `results/` ve `evidence/` altındaki dosyalara dokunmaz.


### Sık karşılaşılan sorunlar

- **`permission denied` (Docker):** kullanıcını docker grubuna ekle, sonra oturumu kapatıp aç: `sudo usermod -aG docker $USER`
- **Betik çalışmıyor:** çalıştırma izni ver: `chmod +x scripts/*.sh`
- **Yapılandırma hatası:** `docker compose config` hatanın satırını gösterir.
- **10.77 çakışması:** VPN'i kapat ya da çakışan ağı kaldır, sonra yeniden başlat.

## Katkı kuralları

1. **Dallar:** Herkes kendi dalında çalışır (`isim/konu`, örnek: `altyn/mosquitto-acl`). `main` dalına doğrudan push yapılmaz; Pull Request açılır, birleştirmeyi Rojin yapar.
2. **Birleştirme öncesi kontrol:** `docker compose config` hatasız geçmeli ve kısa bir duman testi yapılmış olmalı.
3. **Commit mesajları:** Kısa ve Türkçe, görev numarasıyla başlar. Örnek: `T08: Mosquitto ACL dosyası eklendi`.
4. **Gizli bilgi yok:** Parolalar, anahtarlar ve sertifika özel anahtarları repoya girmez. Bunlar `.env` ve yerel üretim betiğiyle oluşturulur; repoda yalnız `.env.example` bulunur. CA özel anahtarı hiçbir istemciye kopyalanmaz.
5. **İmaj sürümleri:** `latest` etiketi kullanılmaz; sabit sürüm, mümkünse digest.
6. **Kanıtlar:** Her komut çıktısı, log ve PCAP üretildiği gün `evidence/` altına, dosya adında görev numarası ve tarihle konur. Örnek: `evidence/T15_2026-12-20_tls-handshake.pcap`.
7. **Ham veri dokunulmazdır:** `results/raw/` altındaki dosyalar elle düzenlenmez. Hatalı koşu silinmez, yeni deney kimliğiyle tekrarlanır ve raporda anlatılır.
8. **TLS doğrulaması atlanmaz:** `curl -k` gibi doğrulamayı kapatan sonuçlar kanıt sayılmaz; `--cacert` kullanılır.
9. **Yapay zekâ kullanımı:** Yapay zekâ desteği alınan her dosya veya bölüm `contributions.md` içine not edilir. Kodu yazan kişi savunmada açıklayabilmelidir.
10. **İletişim:** Her akşam 21:00'de kısa durum mesajı, pazar 20:00'de haftalık toplantı. Takılan iş aynı gün grupta söylenir.
