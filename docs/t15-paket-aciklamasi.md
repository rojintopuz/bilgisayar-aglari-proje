# T15: DNS, ARP, TCP ve TLS paket açıklaması (Görev 3)

Sorumlu: Büşra Dereli. Yakalama tarihi: 26 Aralık 2026. Yakalamalar `client1` (10.77.10.21) içinde `scripts/t15_capture.sh` ile alındı. Netem kuralı yoktu (P0).

| Kanıt dosyası | İçerik |
|---|---|
| `evidence/T15_2026-12-26_dns-karsilastirma.txt` | `dig` çıktısı ve `docker inspect` adresleri |
| `evidence/T15_2026-12-26_dns.pcap` | DNS sorgusu ve yanıtı (`any` arayüzü) |
| `evidence/T15_2026-12-26_arp-tcp-tls.pcap` | ARP, TCP ve TLS (`eth0` arayüzü) |
| `evidence/T15_2026-12-26_paket-ozeti.txt` | İki PCAP'in paket numaralı özeti |

## 1. DNS çözümlemesi

`client1`, `portal.g04.test` adını `/etc/resolv.conf` dosyasında yazan 127.0.0.11 adresine, yani Docker'ın yerleşik DNS sunucusuna sorar. Yanıt 10.77.10.10'dur (TTL 600). `docker inspect` çıktısında proxy'nin `users` ağındaki adresi de 10.77.10.10 olduğu için DNS yanıtı gerçek konteyner adresiyle aynıdır. Proxy'nin `backend` ağındaki adresi (10.77.30.10) yanıtta yer almaz, çünkü `client1` bu ağın üyesi değildir.

| Paket (dns.pcap) | Yön | Açıklama |
|---|---|---|
| 1 | 127.0.0.1:42424 → 127.0.0.11:44870 | A kaydı sorgusu (UDP) |
| 2 | 127.0.0.11:53 → 127.0.0.1:42424 | Yanıt: `A 10.77.10.10` |

Paketler `eth0` yerine `lo` arayüzünde görünür, çünkü 127.0.0.11 konteynerin kendi ağ ad alanındaki bir loopback adresidir. İstemci sorguyu 53 numaralı porta gönderir. Docker, konteyner içindeki NAT kuralıyla bu portu kendi DNS sürecinin dinlediği porta (burada 44870) çevirir. Bu nedenle 1. pakette 53 yerine 44870 görülür ve `tcpdump` paketi DNS olarak yorumlamaz.

Bu mekanizma bir servis keşfidir. DHCP değildir, çünkü istemciye IP adresi dağıtmaz; adresler `compose.yaml` içinde sabit tanımlanmıştır. Bağımsız bir yetkili DNS sunucusu da değildir, çünkü bir alan adı bölgesini yönetmez; yalnızca aynı Docker ağındaki servis adlarını ve takma adlarını çözer, diğer sorguları dış sunucuya iletir.

## 2. ARP

IP adresi bilinse de Ethernet çerçevesini göndermek için hedefin MAC adresi gerekir. Yakalamadan önce komşu tablosu temizlendiği için istemci bu adresi yeniden sormuştur.

| Paket (arp-tcp-tls.pcap) | Açıklama |
|---|---|
| 1 | `client1` sorar: 10.77.10.10 kimde? |
| 2 | Proxy yanıtlar: 36:1a:a6:77:49:d5 |
| 18–19 | Yaklaşık 5 saniye sonra proxy, `client1`'in MAC adresini doğrulamak için sorar ve yanıt alır (82:92:5d:5d:24:1b). 1. paketteki soru herkese yayınlanmıştı (broadcast); bu soru ise doğrudan `client1`'in bilinen MAC adresine gönderilir (unicast) |

## 3. TCP üçlü el sıkışması

| Paket | Bayrak | Yön | Açıklama |
|---|---|---|---|
| 3 | SYN | client1 → proxy:443 | Bağlantı isteği, başlangıç sıra numarası 932274207 |
| 4 | SYN-ACK | proxy → client1 | Kabul, kendi sıra numarası 258960271, onay 932274208 |
| 5 | ACK | client1 → proxy | Onay; bağlantı kuruldu |

4. paketteki onay numarası, 3. paketteki sıra numarasının bir fazlasıdır. Üç paket yaklaşık 0,06 ms içinde tamamlanmıştır.

## 4. TLS el sıkışması ve HTTPS isteği

El sıkışması TLS 1.3 ile yapılır. Bu, 8. paketteki şifresiz ServerHello mesajından doğrudan okunur: seçilen sürüm TLS 1.3 (0x0304), seçilen şifre takımı `TLS_AES_128_GCM_SHA256` (0x1301). T14 kanıtındaki `openssl` çıktısı da aynı sonucu verir. TLS 1.3'te ServerHello'dan sonraki el sıkışması mesajları şifrelidir. Bu nedenle aşağıda "şifreli" olarak belirtilen kayıtların içeriği, kayıtların sırası, yönü ve boyutundan çıkarılmıştır. ChangeCipherSpec kayıtları şifresizdir; TLS 1.3'te yalnızca eski ağ cihazlarıyla uyumluluk için gönderilir.

| Paket | Yön | Uzunluk (bayt) | Açıklama |
|---|---|---|---|
| 6 | client1 → proxy | 1572 | ClientHello: desteklenen şifreler, sunucu adı ve anahtar paylaşımı |
| 7 | proxy → client1 | 0 | TCP onayı |
| 8 | proxy → client1 | 2527 | ServerHello ve ChangeCipherSpec; ardından beş şifreli kayıt: EncryptedExtensions (42), Certificate (951), CertificateVerify (96), Finished (53) ve büyük olasılıkla oturum bileti, NewSessionTicket (139). Parantez içindeki sayılar kayıt uzunluğudur (bayt) |
| 9 | client1 → proxy | 0 | TCP onayı |
| 10 | client1 → proxy | 64 | ChangeCipherSpec ve istemcinin şifreli Finished mesajı (53); el sıkışması tamamlanır |
| 11 | client1 → proxy | 107 | Şifreli HTTP/1.1 isteği (`GET /health`) |
| 12 | proxy → client1 | 0 | TCP onayı |
| 13 | proxy → client1 | 287 | Şifreli HTTP yanıtı |

TCP bağlantısı kurulduktan sonra (5. paket) el sıkışmasının tamamlanması (10. paket) yaklaşık 6 ms sürmüştür. İstek, yakalama betiğinde `--cacert` ile gönderilir; `curl -k` kullanılmaz. `curl`, sertifikayı doğrulayamasaydı isteği göndermezdi; 11. pakette isteğin gönderilmesi doğrulamanın başarılı olduğuyla uyumludur. Yanıt şifreli olduğu için durum kodu ve yanıtı veren örnek (app1 veya app2) bu PCAP'ten okunamaz; 200 yanıtı ve örnek kimlikleri T14 kanıtındadır. Dış bağlantı TLS ile korunur; proxy ile uygulamalar arasındaki iç trafik ise HTTP'dir ve şifrelenmez.

## 5. Bağlantının kapanması

14. ve 16. paketler, iki tarafın gönderdiği 24 baytlık şifreli TLS kapanış bildirimleridir (boyut ve konumlarından çıkarılmıştır). 15. pakette istemci FIN ile bağlantıyı kapatır. Proxy'nin 16. paketi istemci soketi kapattıktan sonra ulaştığı için istemci 17. pakette RST gönderir. İstek ve yanıt daha önce tamamlandığından bu RST bir hata göstergesi değildir.

> Yapay zekâ notu: Bu açıklama metni ve `scripts/t15_capture.sh` betiği Claude desteğiyle hazırlanmıştır; `contributions.md` içinde belirtilecektir.
