# IP planı (T04)

Ödevdeki önerilen alt ağlar kullanıldı. Her ağda geçit Docker tarafından `.1` olarak atanır.

| Ağ | Alt ağ | Geçit | internal | Üyeler (IP) |
|---|---|---|---|---|
| users | 10.77.10.0/24 | 10.77.10.1 | hayır | proxy .10, client1 .21, client2 .22 |
| devices | 10.77.20.0/24 | 10.77.20.1 | hayır | broker .10, sensor1 .21, sensor2 .22 |
| backend | 10.77.30.0/24 | 10.77.30.1 | **evet** | proxy .10, app1 .21, app2 .22, broker .30, collector .40 |

- `proxy` users ağında `portal.g04.test` takma adıyla bulunur.
- `proxy` ve `broker` iki ağa bağlıdır ama yönlendirici değildir; client ve sensörler backend ağına erişemez.
- Uygulamalar ve broker ana makineye port açmaz. İstenirse yalnız proxy için `127.0.0.1:8443` açılabilir.
- `NET_ADMIN` yalnız client1, sensor1 ve sensor2'de (netem deneyleri için).

## Çakışma kontrolü

Her üye kendi makinesinde çalıştırıp sonucu buraya yazsın:

```bash
ip route | grep -E '10\.77\.' || echo "çakışma yok"
docker network ls
```

| Üye | Sonuç |
|---|---|
| Rojin | çakışma yok (19 Ara 2026, Ubuntu 24.04; servisler kapalıyken 10.77 rotası yok, VPN yok, yerel ağ 10.94.0.0/18) |
| Elif | çakışma yok (21 Ara 2026, Ubuntu 26.04 VirtualBox VM; servisler kapalıyken 10.77 rotası yok, VPN yok, yerel ağ 10.0.2.0/24 NAT) |
| Altyn | çakışma yok (25 Ara 2026, Ubuntu 26.04 UTM VM; servisler kapalıyken 10.77 rotası yok) |
| Büşra | çakışma yok (20 Ara 2026, Ubuntu 24.04; g04 ağları dışında 10.77 rotası yok, yerel ağ 172.20.10.0/28 - telefon erişim noktası) |
| Eylem | |
