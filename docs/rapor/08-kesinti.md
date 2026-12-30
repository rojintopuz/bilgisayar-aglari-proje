## 8. Kesinti analizi

Sorumlu: Elif Özdemir

app1 yaklaşık 30 saniye kapalı kaldığı halde üç tekrarın her birinde 90 isteğin 90'ı başarılı oldu. Bu koşullarda H1 desteklendi.

### 8.1 Düzen

client1'den portala 90 saniye boyunca saniyede bir HTTP/1.1 isteği gönderdik (zaman aşımı 1 saniye). app1'i 30. saniyede `docker compose stop` ile durdurduk, 60. saniyede `docker compose start` ile başlattık. Cevabı hangi örneğin verdiğini `X-Instance-Id` başlığından okuduk.

İstekleri Caddy dağıtır [3]. Sonucu etkileyen ayarlar `config/caddy/Caddyfile` dosyasındadır:

| Ayar | Değer | Etkisi |
|---|---|---|
| `lb_policy` | `round_robin` | İstekler app1 ve app2'ye sırayla gider |
| `health_uri`, `health_interval` | `/health`, 2 sn | Her örnek 2 saniyede bir denetlenir, cevap vermeyen devreden çıkar |
| `dial_timeout` | 500 ms | Bir örneğe bağlanmak için en fazla beklenen süre |
| `lb_try_duration`, `lb_try_interval` | 2 sn, 250 ms | Bağlanılamayan istek 250 ms sonra yeniden denenir |

*Tablo 8.1: Caddy'nin yük dağıtım ve sağlık denetimi ayarları.*

### 8.2 Sonuçlar

![Kesinti boyunca saniyelik başarı](../../results/figures/3_kesinti.png)

*Şekil 8.1: Kesinti deneyinde saniyelik başarı.*

| Tekrar | Başarısız istek | app1 / app2 cevabı, 0–30 sn | 30–60 sn | 60–90 sn | app1'in ilk cevabı (başlatmadan sonra) |
|---|---|---|---|---|---|
| T8 | 0/90 | 15 / 15 | 0 / 30 | 15 / 15 | 1,0 sn |
| T9 | 0/90 | 15 / 15 | 0 / 30 | 14 / 16 | 3,0 sn |
| T10 | 0/90 | 15 / 15 | 0 / 30 | 14 / 16 | 2,0 sn |

*Tablo 8.2: Kesinti deneyinin sonuçları. app1'in dönüşü ortalama 2,0 saniyedir (min–maks 1,0–3,0). Kaynak: results/ozet/kesinti_tekrarlar.csv, results/raw/KESINTI-T8/T9/T10-\*.csv*

Toparlanmayı, app1 durduktan sonraki ilk beş ardışık başarılı istek olarak tanımladık. Üç tekrarda da başarısız istek olmadığı için **ölçüm çözünürlüğünde kesinti gözlenmedi**. Saniyede bir istek gönderdiğimizden, iki istek arasına sığan daha kısa bir kesintiyi bu deney gösteremez.

Hizmetin sürmesini sağlayan şey app1'in onarılması değil, isteklerin ikinci sunucuya, app2'ye yönlendirilmesidir.

### 8.3 Kesinti anında ne oldu?

Kesintinin istemcide görülen tek izi, T8 ve T10'da birer isteğin gecikmesidir. Diğer isteklerin medyanı yaklaşık 4 ms'dir.

| Tekrar | Proxy logunda app1'in ilk başarısız denetimi | 31. saniyedeki isteğin süresi | Proxy logunda app1'in yeniden sağlıklı sayılması |
|---|---|---|---|
| T8 | 31,4. sn | 758 ms | 60,9. sn |
| T9 | 30,1. sn | 4 ms | 62,1. sn |
| T10 | 31,8. sn | 757 ms | 61,3. sn |

*Tablo 8.3: Olay zamanları. Kaynak: evidence/T21_2026-12-24_proxy-log_\*, results/raw/KESINTI-T8/T9/T10-\*.csv*

T9'da denetim istekten önce yapıldı, app1 devreden çıktı ve istek doğrudan app2'ye gitti. T8 ve T10'da ise istek denetimden önce geldi. Ölçülen süre, Caddy'nin önce app1'e bağlanmayı denemesiyle (500 ms), sonra 250 ms bekleyip app2'ye geçmesiyle uyumludur. İstek yine de 1 saniyelik zaman aşımına uğramadan tamamlandı.

### 8.4 Geçersiz denemeler ve düzeltme

Deneyi toplam on kez çalıştırdık. İlk yedisini (T1–T7) Elif'in bilgisayarındaki VirtualBox sanal makinesinde yaptık. Sanal makine deney sırasında duraklıyordu, bu yüzden bazı istekler planlanan saniyesinde gönderilemedi. Saniyede bir istek koşulunu denetlemek için `scripts/kesinti_kontrol.py` betiğini yazdık: bir istek planından 1 saniye veya daha fazla saparsa deneme geçersiz sayılır.

| Denemeler | Koşul | En büyük sapma | Karar |
|---|---|---|---|
| T1, T2, T4, T5 | Elif'in sanal makinesi | 10,9–160,0 sn | Geçersiz |
| T3 | Elif'in sanal makinesi | 0,99 sn | Geçerli, kullanılmadı |
| T6, T7 | Aynı makine, Windows sanallaştırması kapalı | 1,9 ve 4,6 sn | Geçersiz |
| T8, T9, T10 | Rojin'in makinesi | 0,0 sn | Geçerli, kullanıldı |

*Tablo 8.4: Denemelerin zamanlama denetimi. Kaynak: results/ozet/kesinti_tekrarlar.csv, evidence/T21_\*_zamanlama-kontrolu.txt*

Duraklamanın Windows'un kendi sanallaştırmasının VirtualBox ile birlikte çalışmasından kaynaklandığını düşündük ve onu kapattık. Sapma azaldı, ancak sınırın altına inmedi. Bunun üzerine deneyi aynı betiklerle Rojin'in makinesinde tekrarladık ve sorun ortadan kalktı. T3'ü, üç tekrar aynı makineden gelsin diye kullanmadık.

T4 ve T7'de birer istek başarısız oldu (89/90). Geçersiz denemeleri silmedik, ham verileri `results/raw/` altındadır.

### 8.5 Sınırlılıklar

- Yük düşüktür: saniyede bir istek. Yoğun trafikte sonuç farklı olabilir.
- app1'i düzgün biçimde durdurduk; ani çökmeyi veya ağ kopmasını denemedik.
- Caddy tek kopyadır. Proxy durursa portala erişilemez.
- İki örnek aynı makinededir, bu düzen makinenin arızalanmasına karşı korumaz.
