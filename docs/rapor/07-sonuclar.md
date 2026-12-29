## 7. Grafiklerle sonuçlar

Sorumlu: Eylem Cafcav

Raporda kullanılan bütün HTTP istekleri başarılı oldu ve üretilen bütün MQTT mesajları ulaştı. Ağ bozulması başarı oranını değil, süreleri etkiledi.

### 7.1 HTTP: süre ve başarı oranı

![HTTP medyan süre, p95 süre ve başarı oranı](../../results/figures/1_http_sure_basari.png)

*Şekil 7.1: Profillere göre medyan süre, p95 süre ve başarı oranı.*

| Profil | Başarı, her tekrar | Medyan, T1 / T2 / T3 (ms) | Medyan ort. (min–maks) | p95, T1 / T2 / T3 (ms) | p95 ort. (min–maks) |
|---|---|---|---|---|---|
| P0 | 100/100 | 8,7 / 9,1 / 8,8 | 8,8 (8,7–9,1) | 11,1 / 11,6 / 12,6 | 11,8 (11,1–12,6) |
| P1 | 100/100 | 165,5 / 165,6 / 165,1 | 165,4 (165,1–165,6) | 170,0 / 169,8 / 168,7 | 169,5 (168,7–170,0) |
| P2 | 100/100 | 165,8 / 164,9 / 164,8 | 165,2 (164,8–165,8) | 171,1 / 232,2 / 230,4 | 211,2 (171,1–232,2) |

*Tablo 7.1: HTTP sonuçları (her tekrar 100 istek; T1–T3 tekrarları gösterir). Kaynak: results/ozet/http_tekrarlar.csv*

P1'de 50 ms gecikme ekledik, ancak medyan süre yaklaşık 157 ms arttı (Şekil 7.1, Tablo 7.1). Bunun nedeni her isteğin yeni bir bağlantı açmasıdır: TCP el sıkışması, TLS el sıkışması ve HTTP isteği birer gidiş dönüş gerektirir ve gecikme üçüne de eklenir. Ham veride bu üç adımın her biri P1'de 50 ms'den uzundur.

P2'nin medyanı P1 ile neredeyse aynıdır, çünkü %1 kayıp isteklerin çoğuna denk gelmez. Fark p95'te ortaya çıkar.

![HTTP isteklerinin süre dağılımı](../../results/figures/4_http_dagilim.png)

*Şekil 7.2: Bütün HTTP isteklerinin süreleri (logaritmik eksen).*

P2'deki 300 isteğin 16'sı 190 ms'den uzun sürdü (Şekil 7.2); P1'de böyle bir istek yoktur. En uzun üç istek yaklaşık 1,2 saniye sürdü ve bunun 1 saniyeden fazlası TCP bağlantısının kurulmasında geçti. Bu, bağlantıyı başlatan ilk paketin kaybolup yaklaşık 1 saniye sonra yeniden gönderilmesiyle uyumludur. Paket kaybı istekleri başarısız yapmadı, yalnız bazılarını uzattı.

### 7.2 MQTT: QoS 0 ve QoS 1

![MQTT teslim oranı ve gecikme, QoS 0 ve QoS 1](../../results/figures/2_mqtt_qos.png)

*Şekil 7.3: QoS seviyelerine göre teslim oranı, medyan ve p95 gecikme.*

| Profil | QoS | Teslim | Yinelenen | Medyan T1 / T2 / T3 | Medyan ort. (min–maks) | p95 T1 / T2 / T3 | p95 ort. (min–maks) |
|---|---|---|---|---|---|---|---|
| P0 | 0 | %100 | 0 | 1,6 / 1,5 / 1,0 | 1,4 (1,0–1,6) | 2,6 / 2,5 / 3,0 | 2,7 (2,5–3,0) |
| P0 | 1 | %100 | 0 | 1,5 / 1,2 / 1,6 | 1,4 (1,2–1,6) | 1,8 / 2,5 / 2,3 | 2,2 (1,8–2,5) |
| P1 | 0 | %100 | 0 | 53,5 / 56,8 / 54,8 | 55,1 (53,5–56,8) | 56,7 / 61,6 / 60,9 | 59,7 (56,7–61,6) |
| P1 | 1 | %100 | 0 | 52,1 / 56,0 / 55,6 | 54,6 (52,1–56,0) | 55,0 / 61,5 / 61,5 | 59,3 (55,0–61,5) |
| P2 | 0 | %100 | 0 | 52,1 / 53,9 / 53,4 | 53,1 (52,1–53,9) | 56,8 / 57,0 / 57,0 | 56,9 (56,8–57,0) |
| P2 | 1 | %100 | 0 | 53,4 / 52,1 / 54,2 | 53,2 (52,1–54,2) | 57,0 / 56,0 / 57,4 | 56,8 (56,0–57,4) |

*Tablo 7.2: MQTT gecikmesi (ms) ve teslim oranı. Teslim ve yinelenme üç tekrarda da aynıdır (240/240 mesaj). Kaynak: results/ozet/mqtt_tekrarlar.csv*

18 koşuda üretilen 4320 mesajın tamamı ulaştı ve QoS 0 ile QoS 1 arasında belirgin bir fark görülmedi (Şekil 7.3, Tablo 7.2). MQTT, TCP üzerinde çalıştığı için kaybolan paketleri QoS seviyesinden bağımsız olarak TCP yeniden gönderir [6], [9]. Bu nedenle %1 paket kaybı mesaj kaybına dönüşmedi; P2'deki 1440 mesajın yalnız 13'ü 200 ms'den uzun gecikti.

MQTT'de medyan gecikme P1'de yalnız yaklaşık 54 ms arttı. HTTP'den farklı olarak sensör bağlantıyı bir kez açar ve sonraki mesajları aynı bağlantıdan gönderir.

### 7.3 Hipotezlerin değerlendirilmesi

| Hipotez | Beklenen | Ölçülen | Sonuç |
|---|---|---|---|
| H1: kesintide başarı oranı | en az %95 | %100 | Desteklendi |
| H1: app1'in geri dönüşü | en geç 10 sn | 1,0–3,0 sn | Desteklendi |
| H2: P1 medyanının artışı | en az 50 ms | 156,5 ms | Desteklendi |
| H2: P2'nin p95 değeri | P1'den yüksek | 211,2 ms (P1: 169,5 ms) | Desteklendi |
| H2: P2 başarı oranı | %99'un üstünde | %100 | Desteklendi |

*Tablo 7.3: Hipotezlerin değerlendirilmesi. Kaynak: results/ozet/hipotezler.txt*

İki hipotez de bütün ölçütlerde desteklendi. Birinci hipotezin dayandığı kesinti ölçümleri Bölüm 8'de (Şekil 8.1) incelenir.

P2'nin p95 değeri tekrarlar arasında 171,1 ile 232,2 ms arasında değişti. Kaybın hangi isteklere denk geldiği rastlantısal olduğu için bu değişim beklenir; daha kesin bir p95 değeri için daha çok istek gerekir.
