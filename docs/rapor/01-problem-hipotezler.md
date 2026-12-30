## 1. Problem ve iki hipotez

Sorumlu: Elif Özdemir

### 1.1 Problem

Bir kampüs ağında web hizmetleri ile IoT cihazları aynı altyapıyı paylaşır. Böyle bir ağda üç şeyin birlikte sağlanması gerekir: trafiğin güvenli taşınması, ağ bozulduğunda hizmetin kullanılabilir kalması ve bir sunucu durduğunda hizmetin kesilmemesi. Bu projede tek bir Linux makinesinde Docker Compose ile küçük bir kampüs ağı kurduk ve bu üç özelliği ölçümle sınadık.

### 1.2 Senaryo: derslik izleme

Bir derslikteki sıcaklığı ve kişi sayısını iki sensörle izliyoruz. Sensörler gerçek cihaz değildir, veriyi rastgele dağılımlardan üretir.

| Sensör | Ölçtüğü değer | MQTT konusu | Sentetik veri dağılımı |
|---|---|---|---|
| sensor1 | Sıcaklık | `campus/g04/sensor1/temperature` | Normal, ortalama 22 °C, standart sapma 1,5 °C |
| sensor2 | Kişi sayısı | `campus/g04/sensor2/occupancy` | Poisson, ortalama 25 kişi |

*Tablo 1.1: Sensörler ve ürettikleri veri.*

Sıcaklık sürekli bir değerdir ve ortalamanın çevresinde küçük oynamalar gösterir, bu yüzden normal dağılım seçtik. Kişi sayısı negatif olamayan bir tam sayıdır, bu yüzden Poisson dağılımı seçtik. Her sensör saniyede bir JSON mesajı gönderir.

Kullanıcılar derslik portalına `https://portal.g04.test` adresinden ulaşır. Portal, Caddy proxy'sinin arkasında app1 ve app2 adlı iki kopya halinde çalışır.

### 1.3 Hipotezler

İki hipotezi testlerden önce, 20 Aralık 2026'da yazdık (`docs/hipotezler.md`).

**Hipotez 1 (H1), sunucu kesintisi:** 90 saniyelik deneyde app1 30. saniyede durdurulup 60. saniyede yeniden başlatıldığında:

- isteklerin en az %95'i başarılı olur,
- app1, başlatıldıktan sonra en geç 10 saniye içinde yeniden istek alır.

**Hipotez 2 (H2), ağ bozulması:** İstemcinin çıkışına:

- 50 ms gecikme eklendiğinde (P1), HTTP isteklerinin medyan süresi normal koşula (P0) göre en az 50 ms artar,
- buna %1 paket kaybı eklendiğinde (P2), p95 süresi P1'den yüksek olur. TCP kaybolan paketleri yeniden gönderdiği için başarı oranı %99'un üstünde kalır.

H1'in ayrıntılı incelemesi Bölüm 8'de, H2'nin sonuçları Bölüm 7'dedir.
