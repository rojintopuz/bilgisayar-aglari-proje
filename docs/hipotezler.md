# Kampüs Senaryosu ve Hipotezler (Grup 4)

> Bu dosya testlerden ÖNCE yazılmıştır ve M0'dan sonra değiştirilmez.
> Sorumlu: Elif Özdemir (T03)

## Kampüs senaryosu: Derslik doluluk ve ortam izleme

Kampüsteki bir derslikte iki sensör bulunur:

- **sensor1**: derslik sıcaklığını ölçer (°C), konu: `campus/g04/sensor1/temperature`
  - Değerler yaklaşık normal dağılımdan gelir (ortalama 22 °C, standart sapma 1,5).
- **sensor2**: derslikteki kişi sayısını ölçer, konu: `campus/g04/sensor2/occupancy`
  - Değerler Poisson dağılımından gelir (ortalama 25 kişi).

Her sensör saniyede bir JSON mesajı (`sensor_id`, `seq`, `sent_at`, `value`) gönderir.
`collector` bu mesajları alır ve alım zamanıyla CSV'ye yazar.

Öğrenciler ve personel `https://portal.g04.test` adresindeki web portalından derslik
bilgilerine ulaşır. Portal, Caddy proxy'sinin arkasında iki kopya halinde çalışır
(app1, app2). Böylece bir kopya çökse bile portal erişilebilir kalmalıdır.

## Hipotez 1: Sunucu kesintisinde hizmet devamı

**Hipotez:** Kesinti deneyinde app1 30. saniyede durdurulduğunda, Caddy'nin aktif
sağlık kontrolü app1'i devreden çıkarır ve istekler app2'ye yönlenir. Bu yüzden:

- 90 saniyelik deney boyunca başarı oranı **en az %95** olur
  (90 isteğin en fazla 4'ü başarısız olur).
- app1 60. saniyede yeniden başlatıldıktan sonra **en geç 10 saniye içinde**
  yeniden istek almaya başlar (cevaplardaki örnek kimliğinde tekrar `app1` görülür).

**Nasıl ölçülür:** Saniyede 1 istek, 1 sn timeout, 3 tekrar. Her isteğin başarı
durumu, cevap veren örnek kimliği ve proxy logu kaydedilir.

## Hipotez 2: Ağ bozulmasının web gecikmesine etkisi

**Hipotez:** İstemci tarafında 50 ms gecikme eklendiğinde (P1) HTTP isteklerinin
medyan süresi P0'a göre **en az 50 ms artar**. Buna ek olarak %1 paket kaybı
eklendiğinde (P2) p95 süresi **P1'den yüksek** olur, ama TCP yeniden gönderim
yaptığı için başarı oranı **%99'un üstünde** kalır.

**Nasıl ölçülür:** 3 profil (P0, P1, P2) × 3 tekrar × (10 ısınma + 100 istek),
HTTP/1.1. Her profil için medyan, p95 ve başarı oranı hesaplanır.

## Not

Sonuçlar hipotezi desteklemezse sonuç olduğu gibi raporlanır ve nedeni tartışılır.
