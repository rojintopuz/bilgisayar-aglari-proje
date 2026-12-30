## 6. Deney yöntemi ve metrikler

Sorumlu: Eylem Cafcav

Sistemi üç deneyle ölçtük: web sitesinin yanıt süresi (HTTP), sensör mesajlarının iletimi (MQTT) ve bir web sunucusu durduğunda hizmetin devamı (kesinti). Tek bir ölçüm rastlantıya bağlı olabileceği için her deneyi üç kez tekrarladık.

### 6.1 Ağ profilleri

Ağ bozulmasını `tc netem` [8] ile oluşturduk (`scripts/netem.sh`). Kuralı HTTP deneyinde `client1`'in, MQTT deneyinde `sensor1` ve `sensor2`'nin çıkış arayüzüne (`eth0`) uyguladık.

| Profil | Ek çıkış gecikmesi | Paket kaybı | Amaç |
|---|---|---|---|
| P0 | yok | yok | Referans |
| P1 | 50 ms | %0 | Gecikmenin etkisi |
| P2 | 50 ms | %1 | Gecikme ve kaybın birlikte etkisi |

*Tablo 6.1: Ağ profilleri.*

Her profilden önce eski kuralı sildik, `qdisc` çıktısını kaydettik ve kuraldan önce ve sonra kısa bir ping kontrolü yaptık (`evidence/T18_*`). HTTP ölçüm betiği de kuralın seçilen profille uyuştuğunu denetler, uyuşmuyorsa ölçüme başlamaz (`results/raw/HTTP-*.qdisc.txt`).

### 6.2 Deneylerin düzeni

| | HTTP | MQTT | Kesinti |
|---|---|---|---|
| Betik | `scripts/olcum_http.py` | `scripts/mqtt-deney.sh`, `scripts/olcum_mqtt.py` | `scripts/kesinti_deneyi.py` |
| Koşullar | P0, P1, P2 | P0, P1, P2 × QoS 0 ve 1 | P0 |
| Tekrar | 3 | 3 (toplam 18 koşu) | 3 |
| Bir tekrarda | 10 ısınma + 100 ölçüm isteği | 2 sensör × 120 mesaj | 90 istek |
| Aralık | istekler arasında 200 ms | saniyede 1 mesaj | saniyede 1 istek |
| Bekleme | 5 sn zaman aşımı | yayından sonra 15 sn | 1 sn zaman aşımı |

*Tablo 6.2: Üç deneyin düzeni.*

**HTTP:** Toplam 900 ölçüm isteği vardır; ısınma istekleri hesaplara girmez. İstekler HTTP/1.1 ile ve CA sertifikası doğrulanarak yapıldı. Her istek yeni bir bağlantı açtığı için süre DNS, TCP ve TLS adımlarını da içerir. Bu düzen üç profilde de aynıdır.

**MQTT:** Collector, sensörler başlamadan önce QoS 1 ile abone oldu. Retain kapalıydı, oturum ayarları bütün koşularda aynıydı ve her koşu ayrı bir deney kimliği kullandı. Gecikme, alım zamanı ile gönderim zamanı arasındaki farktır. Sensörler ve collector aynı ana makinede çalıştığı için iki zaman da aynı saatten gelir.

**Kesinti:** app1'i 30. saniyede durdurduk, 60. saniyede yeniden başlattık. Raporda T8, T9 ve T10 tekrarlarını kullandık. İlk yedi denemenin altısında bazı istekler planlanan saniyesinden 1 saniyeden fazla saptığı için bu denemeleri geçersiz saydık. T3'ün zamanlaması geçerliydi, ancak karşılaştırmayı aynı oturumda art arda alınan üç tekrarla yaptık. Bütün denemeler `results/ozet/kesinti_tekrarlar.csv` dosyasındadır.

**Makineler:** HTTP deneyi Büşra'nın, MQTT deneyi Altyn'ın, geçerli kesinti tekrarları Rojin'in makinesinde koşuldu. Her deneyin bütün tekrarları tek makinede ve o makinenin saatiyle ölçüldü. Bu yüzden karşılaştırmaları deneylerin kendi içinde yaptık; farklı deneylerin milisaniye değerlerini birbirine oranlamadık.

### 6.3 Metrikler

| Metrik | Nasıl hesaplandı |
|---|---|
| HTTP başarı oranı | 200 dönen istek / toplam istek × 100 |
| Medyan | Sıralı değerlerin ortasındaki değer; tipik süreyi gösterir |
| p95 | Sıralı n değerde ceil(0,95 × n) sırasındaki değer; yavaş isteklerin durumunu gösterir |
| MQTT benzersiz teslim oranı | Alınan farklı (deney, sensör, sıra no) sayısı / üretilen mesaj × 100 |
| Yinelenen mesaj | Aynı mesajın ikinci ve sonraki alımları |
| Toparlanma süresi | app1 durduktan sonraki ilk 5 ardışık başarılı isteğin başlangıcına kadar geçen süre |

*Tablo 6.3: Metrikler ve hesaplama yöntemleri.*

HTTP medyan ve p95 değerlerini yalnız başarılı isteklerden hesapladık; başarısız istekleri ve zaman aşımlarını ayrıca saydık. Önce her tekrarı ayrı hesapladık, sonra üç tekrarın ortalamasını ve min–maks aralığını aldık. Bütün tablo ve grafikler `python scripts/analiz.py` ile ham veriden yeniden üretilebilir.
