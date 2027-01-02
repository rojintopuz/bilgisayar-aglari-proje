# Katkılar (Grup 4)

Bu dosya kişi bazında katkıları, kullanılan kaynakları ve yapay zekâ desteğini
belgeler. Görev numaraları (T01–T29) proje yol haritasındaki görev listesine aittir.
Commit geçmişi: `git log --no-merges --format='%an | %ad | %s' --date=short`

## Özet

| Üye | Ana alan | Ödev görevleri | Rapor bölümleri | Video kısmı |
|---|---|---|---|---|
| Rojin Topuz (lider) | Ortam, ağlar, entegrasyon, teslim paketi | Görev 1, 2, 10 | 2, 3, 10 | Mimari |
| Elif Özdemir | Web katmanı ve kesinti | Görev 4, 8, hipotezler (9) | 1, 8 | HTTPS, kesinti |
| Altyn Baktybekova | IoT, MQTT güvenliği | Görev 5, MQTT deneyleri | 5 | MQTT ve yasak erişim |
| Büşra Dereli | Protokol analizi ve ağ bozulması | Görev 3, 7, HTTP deneyleri | 4, 9 | DNS, ağ bozulması |
| Eylem Cafcav | Ölçüm, analiz, grafikler | Görev 6, grafikler | 6, 7 | Grafikler, video kurgusu |

## Rojin Topuz

- T01: GitHub reposu, klasör yapısı, katkı kuralları ve README
- T02: sürüm kaydı (`evidence/M0_2026-12-19_versions-rojin.txt`)
- T04: IP planı ve çakışma kontrolü (`docs/ip-plani.md`), topoloji ve erişim matrisi (`docs/topoloji.md`)
- T05: `compose.yaml` iskeleti, `.env.example`, `scripts/start.sh`, `stop.sh`, `clean.sh`
- T12: ağ yalıtımı kanıtı (`scripts/ag-kaniti.sh`, `scripts/ip-kaniti.sh`, `evidence/T12_*`)
- README kurulum, çalıştırma, durdurma ve temizleme bölümleri
- Pull request incelemesi ve `main` dalına birleştirme (PR #1–#21)
- T25, T27–T29: rapor birleştirme, final kabul kontrolü, teslim paketi
- Kesinti deneyinin geçerli üç tekrarı (T8–T10) Rojin'in makinesinde koşuldu

## Elif Özdemir

- T02: sürüm kaydı (`evidence/M0_2026-12-19_versions-elif.txt`)
- T03: kampüs senaryosu ve iki hipotez (`docs/hipotezler.md`, 20 Aralık, testlerden önce)
- T06: web uygulaması (`src/app/`)
- T07: Caddy yerel CA, yük dağıtımı, aktif sağlık kontrolü (`config/caddy/Caddyfile`)
- T14: TLS kanıtı (`scripts/t14-tls-kaniti.sh`, `evidence/T14_2026-12-21_tls-kaniti.txt`)
- T21: kesinti deneyi (`scripts/kesinti_deneyi.py`, `scripts/kesinti_kontrol.py`, 10 deneme, geçerli üç tekrar T8–T10)
- IP çakışma kontrolü sonucu

## Altyn Baktybekova

- T02: sürüm kaydı (`evidence/M0_2026-12-25_versions-altyn.txt`) ve IP çakışma kontrolü
- T08: Mosquitto TLS, kimlik doğrulama ve ACL (`config/mosquitto/`, `scripts/mqtt-gizli-uret.sh`, `docs/mqtt-guvenlik.md`)
- T09–T10: sensörler ve collector (`src/mqtt/`)
- T13: MQTT yetki testleri (`scripts/t13-mqtt-yetki.sh`, `evidence/T13_*`)
- T20: 18 MQTT koşusu (`scripts/mqtt-deney.sh`, `compose.deney.yaml`, `results/raw/mqtt/`)
- `start.sh` içindeki imaj çakışması düzeltmesi

## Büşra Dereli

- T02: sürüm kaydı (`evidence/M0_2026-12-19_versions-busra.txt`) ve IP çakışma kontrolü
- T11: client imajı (`src/client/Dockerfile`, `evidence/T11_*`)
- T15: DNS karşılaştırması, iki PCAP ve paket numaralı açıklama (`scripts/t15_capture.sh`, `docs/t15-paket-aciklamasi.md`)
- T18: netem profil betiği (`scripts/netem.sh`, `evidence/T18_*`)
- T19: 900 HTTP ölçüm isteği (`results/raw/HTTP-*`)
- T22: temiz kurulum testi (eklenecek)

## Eylem Cafcav

GitHub kullanıcı adı `eylem837`; commit'leri bu adla görünür.

- T02: sürüm kaydı (eklenecek)
- T16: ölçüm betikleri (`scripts/olcum_http.py`, `scripts/olcum_mqtt.py`)
- T17: analiz betiği (`scripts/analiz.py`, `results/ozet/`)
- T23: grafikler (`results/figures/`)
- T26: video kurgusu (eklenecek)

## Kullanılan kaynaklar

Raporun kaynakça bölümüyle aynı listedir; bkz. `docs/rapor/10-katkilar.md`.

## Yapay zekâ desteği

Ödev, yapay zekâ desteği alınan her bölümün açıklanmasını ister. Her üye kendi
satırını doldurur: hangi dosya veya bölüm, ne tür destek alındı, kodu kimin
kontrol ettiği. Kodu teslim eden kişi savunmada açıklayabilmelidir.

| Üye | Dosya / bölüm | Destek türü |
|---|---|---|
| Rojin | `compose.yaml` ilk iskeleti, `scripts/start.sh`, `ag-kaniti.sh`, `ip-kaniti.sh` | Taslak kod yapay zekâ desteğiyle hazırlandı. Betikleri kendi makinemde çalıştırıp çıktıları kontrol ettim. |
| Rojin | `README.md`, `docs/ip-plani.md`, `docs/topoloji.md`, `contributions.md`, rapor iskeleti | Metin taslağı ve düzenleme desteği alındı. |
| Elif | `docs/hipotezler.md`, `src/app/`, `config/caddy/Caddyfile`, `scripts/t14-tls-kaniti.sh`, `scripts/kesinti_deneyi.py`, `scripts/kesinti_kontrol.py` | İlk halleri Claude ile hazırlandı. Web uygulamasını, TLS testini ve ilk yedi kesinti denemesini kendi sanal makinemde çalıştırdım. |
| Elif | Raporun 1. ve 8. bölümleri, video metni | Metin taslağı ve veri incelemesi Claude ile yapıldı. |
| Altyn | `config/mosquitto/`, `src/mqtt/`, `compose.deney.yaml`, `compose.yaml` MQTT servisleri, `scripts/mqtt-gizli-uret.sh`, `mqtt-deney.sh`, `t13-mqtt-yetki.sh`, `start.sh` düzeltmesi | Kod Claude ile yazıldı. T13 testlerini ve 18 MQTT koşusunu kendi sanal makinemde çalıştırdım. |
| Altyn | `docs/mqtt-guvenlik.md`, raporun 5. bölümü | Metin taslağı Claude ile hazırlandı. |
| Büşra | | |
| Eylem | `scripts/olcum_http.py`, `scripts/olcum_mqtt.py`, `scripts/analiz.py`, `results/figures/` | Ölçüm ve analiz kodları yapay zeka desteği alındı. Grafikler kendi ölçüm verilerimiz kullanılarak bu kodlarla hazırlandı. |
## Video bağlantısı

(eklenecek)
