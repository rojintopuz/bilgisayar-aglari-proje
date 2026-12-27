# Rapor iskeleti: Akıllı Kampüs Ağı (Grup 4)

Hedef: 10–15 sayfa (kapak, kaynakça ve ekler hariç). Her üye kendi bölümünü bu
dosyanın altına değil, `docs/rapor/` altında kendi dosyasına yazar
(`01-problem-hipotezler.md` gibi). Rojin 29 Aralık'ta bölümleri birleştirip
`rapor.pdf` üretir.

Ortak kurallar:
- Her iddia bir kanıt dosyasına veya ham veriye dayanır; dosya yolu metinde yazılır.
- Sayılar `results/ozet/` dosyalarından alınır, elle hesaplanmaz.
- Her tekrarın sonucu ayrı, ardından ortalama ve min–maks verilir.
- Hipotezi desteklemeyen sonuç olduğu gibi yazılır.
- Grafikler `results/figures/` altındakilerdir ve `python scripts/analiz.py` ile yeniden üretilebilir.

| # | Bölüm | Sorumlu | Sayfa | Dosya |
|---|---|---|---|---|
| 1 | Problem ve iki hipotez | Elif | 1 | `01-problem-hipotezler.md` |
| 2 | Topoloji, IP planı ve erişim matrisi | Rojin | 1,5 | `02-topoloji.md` |
| 3 | Kurulum ve sürümler | Rojin | 1 | `03-kurulum.md` |
| 4 | DNS/TCP/TLS paket açıklamaları | Büşra | 1,5 | `04-paketler.md` |
| 5 | MQTT yetkilendirme testleri | Altyn | 1,5 | `05-mqtt-yetki.md` |
| 6 | Deney yöntemi ve metrikler | Eylem | 1,5 | `06-yontem.md` |
| 7 | Grafiklerle sonuçlar | Eylem | 2,5 | `07-sonuclar.md` |
| 8 | Kesinti analizi | Elif | 1,5 | `08-kesinti.md` |
| 9 | Hatalı deneme, düzeltme ve sınırlılıklar | Büşra (+ herkes kendi hatasını verir) | 1 | `09-hatalar-sinirliliklar.md` |
| 10 | Katkılar, kaynaklar ve yapay zekâ desteği | Rojin | 1 | `10-katkilar.md` |

---

## 1. Problem ve iki hipotez (Elif)

Ödev ne istiyor: kampüs kullanımı, iki sensörün farkı ve sentetik veri dağılımı;
testlerden önce yazılmış iki ölçülebilir hipotez.
Kaynak: `docs/hipotezler.md` (20 Aralık, testlerden önce), `results/ozet/hipotezler.txt`

(yazılacak)

## 2. Topoloji, IP planı ve erişim matrisi (Rojin)

Ödev ne istiyor: üç ağ, geçitler ve her bileşenin bağlı olduğu ağlar; konteyner
IP adresleri ve rotaları; iki doğrudan erişim yasağının testi; proxy ve broker'ın
yönlendirici olmadığı.
Kaynak: `docs/topoloji.md` (çizim + matris), `docs/ip-plani.md`,
`evidence/T12_*_ag-kaniti.txt`, `evidence/T12_*_ip-addr-route.txt`

(yazılacak)

## 3. Kurulum ve sürümler (Rojin)

Ödev ne istiyor: Linux ve araç sürümleri; sabit sürüm/digest imajlar; tek
belgelenmiş komutla açılış; ilk imaj indirmenin internet gerektirdiği; çalışan
servis listesi; temiz kurulumun başka makinede denendiği.
Kaynak: `evidence/M0_*_versions-*.txt`, `compose.yaml`, `scripts/start.sh`,
README "Kurulum ve çalıştırma", T22 temiz kurulum kanıtı (Büşra)

(yazılacak)

## 4. DNS/TCP/TLS paket açıklamaları (Büşra)

Ödev ne istiyor: `portal.g04.test` DNS yanıtı ile gerçek konteyner adresinin
karşılaştırması; bunun DHCP veya bağımsız yetkili DNS olmadığı; ARP, TCP üçlü el
sıkışması ve TLS el sıkışması paket numaralarıyla.
Kaynak: `docs/t15-paket-aciklamasi.md`, `evidence/T15_*`

(yazılacak)

## 5. MQTT yetkilendirme testleri (Altyn)

Ödev ne istiyor: MQTT 5, TLS, ayrı kullanıcılar, anonim kapalı; kullanılan ACL
yöntemi; 60 sn veri, yanlış parola, başka sensörün konusuna yazma ve collector
yetkisiz yayın testleri. Ağ yalıtımı ile ACL'nin farklı katmanlar olduğu.
Kaynak: `docs/mqtt-guvenlik.md`, `config/mosquitto/`, `evidence/T13_2026-12-25_181938_mqtt-yetki.txt`

(yazılacak)

## 6. Deney yöntemi ve metrikler (Eylem)

Ödev ne istiyor: deney matrisi (P0/P1/P2), netem'in hangi arayüze uygulandığı ve
qdisc kaydı; HTTP: 10 ısınma + 100 istek, 200 ms ara, 5 sn timeout, HTTP/1.1,
bağlantı yeniden kullanımı; MQTT: 120 mesaj, 15 sn bekleme, QoS, retain kapalı;
başarı oranı, medyan, p95 (ceil yöntemi), benzersiz teslim ve yinelenme tanımları.
Kaynak: `scripts/olcum_http.py`, `scripts/olcum_mqtt.py`, `scripts/netem.sh`,
`scripts/analiz.py`, `results/raw/*.qdisc.txt`, `evidence/T18_*`

(yazılacak)

## 7. Grafiklerle sonuçlar (Eylem; HTTP yorumu Büşra, MQTT yorumu Altyn)

Ödev ne istiyor: HTTP p95 ve başarı oranı, MQTT QoS karşılaştırması, kesinti
boyunca saniyelik başarı; her tekrar ayrı, sonra ortalama ve min–maks;
hipotezlerin değerlendirmesi.
Kaynak: `results/figures/`, `results/ozet/*.csv`, `results/ozet/hipotezler.txt`

Açıklanması gereken iki gözlem:
- P1'de medyan yaklaşık 165 ms; eklenen 50 ms'den çok daha fazla. Her istekte yeni
  bağlantı açılıyorsa DNS/TCP/TLS el sıkışmaları da gecikmeye girer.
- %1 kayıplı P2'de QoS 0 dahil tüm mesajlar ulaştı; TCP yeniden iletimi netem
  kaybını mesaj kaybına dönüştürmedi.

(yazılacak)

## 8. Kesinti analizi (Elif)

Ödev ne istiyor: aktif sağlık kontrolü ve yük dağıtım politikası; olay zamanları,
proxy logu, örnek kimlikleri, başarısız istek sayısı; toparlanma tanımı (ilk beş
ardışık başarılı istek) veya "ölçüm çözünürlüğünde kesinti gözlenmedi"; bunun
ikinci sunucuya yönlendirme olduğu.
Kaynak: `config/caddy/Caddyfile`, `results/raw/KESINTI-T8/T9/T10-*`,
`evidence/T21_*`, `results/ozet/kesinti_tekrarlar.csv`

(yazılacak)

## 9. Hatalı deneme, düzeltme ve sınırlılıklar (Büşra, herkes katkı verir)

Ödev ne istiyor: en az bir başarısız deneme ve düzeltmesi; sınırlılıklar.
Aday hatalı denemeler:
- Kesinti deneyinde 10 denemeden 7'si zamanlama sapması nedeniyle geçersiz
  sayıldı (`results/ozet/kesinti_tekrarlar.csv`, `evidence/T21_*_zamanlama-kontrolu.txt`).
- `start.sh` imaj çakışması ve düzeltmesi (Altyn).
- T15 paket açıklamasının PCAP'e göre düzeltilmesi (Büşra).
Sınırlılıklar: tek makine, sentetik veri, netem yalnız çıkış yönünde, ölçümler tek
ana makinenin saatiyle.

(yazılacak)

## 10. Katkılar, kaynaklar ve yapay zekâ desteği (Rojin)

Kaynak: `contributions.md`

Kaynakça (kullanılanlar eklenir, kullanılmayanlar çıkarılır):
- Docker Docs, Networking overview: https://docs.docker.com/engine/network/
- Docker Docs, Compose file reference: https://docs.docker.com/reference/compose-file/
- Caddy Docs, reverse_proxy directive: https://caddyserver.com/docs/caddyfile/directives/reverse_proxy
- Caddy Docs, Automatic HTTPS / local CA: https://caddyserver.com/docs/automatic-https
- Eclipse Mosquitto, mosquitto.conf man page: https://mosquitto.org/man/mosquitto-conf-5.html
- OASIS, MQTT Version 5.0 standard: https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html
- Eclipse Paho MQTT Python client: https://eclipse.dev/paho/files/paho.mqtt.python/html/
- tc-netem(8) man page: https://man7.org/linux/man-pages/man8/tc-netem.8.html
- RFC 9293, Transmission Control Protocol: https://www.rfc-editor.org/rfc/rfc9293
- RFC 8446, TLS 1.3: https://www.rfc-editor.org/rfc/rfc8446

Yapay zekâ desteği: `contributions.md` içindeki tablodan alınır.

(yazılacak)
