# Topoloji ve erişim matrisi (T04, Görev 2)

GitHub aşağıdaki çizimi otomatik olarak gösterir. Rapor için ekran görüntüsü
alınabilir ya da aynı kod https://mermaid.live adresinde PNG/SVG olarak dışa
aktarılabilir.

```mermaid
flowchart LR
  subgraph USERS["users · 10.77.10.0/24 · geçit 10.77.10.1"]
    client1["client1<br/>10.77.10.21<br/>NET_ADMIN"]
    client2["client2<br/>10.77.10.22"]
  end

  subgraph DEVICES["devices · 10.77.20.0/24 · geçit 10.77.20.1"]
    sensor1["sensor1 · sıcaklık<br/>10.77.20.21<br/>NET_ADMIN"]
    sensor2["sensor2 · doluluk<br/>10.77.20.22<br/>NET_ADMIN"]
  end

  proxy{{"proxy · Caddy 2.11.9<br/>users 10.77.10.10<br/>backend 10.77.30.10<br/>takma ad portal.g04.test"}}
  broker{{"broker · Mosquitto 2.0.23<br/>devices 10.77.20.10<br/>backend 10.77.30.30"}}

  subgraph BACKEND["backend · 10.77.30.0/24 · internal: true"]
    app1["app1<br/>10.77.30.21:8080"]
    app2["app2<br/>10.77.30.22:8080"]
    collector["collector<br/>10.77.30.40"]
  end

  client1 -- "HTTPS 443" --> proxy
  client2 -- "HTTPS 443" --> proxy
  proxy -- "HTTP 8080 · sağlık kontrolü" --> app1
  proxy -- "HTTP 8080 · sağlık kontrolü" --> app2
  sensor1 -- "MQTT 5 / TLS 8883" --> broker
  sensor2 -- "MQTT 5 / TLS 8883" --> broker
  broker -- "MQTT 5 / TLS 8883 · abonelik" --> collector

  client1 -. "ENGELLİ" .-x app1
  sensor1 -. "ENGELLİ" .-x app1
```

`proxy` ve `broker` iki ağa bağlıdır ama IP yönlendiricisi değildir. Bir istemci
backend ağındaki bir adrese paket gönderemez; proxy ve broker yalnız uygulama
düzeyinde (HTTPS, MQTT) aracılık yapar. Docker her ağ için ayrı bir köprü
(bridge) kurar ve ağlar arası trafiği engeller. `backend` ağı `internal: true`
olduğu için dış dünyaya çıkışı da yoktur. Hiçbir servis ana makineye port açmaz.

Dış bağlantı (client → proxy) TLS ile korunur. proxy → app1/app2 trafiği
backend ağında düz HTTP'dir, yani iç trafik şifrelenmez.

## Erişim matrisi

| Kaynak → Hedef | Kural | Doğrulama | Kanıt |
|---|---|---|---|
| client → proxy | TCP 443 izinli | `--cacert` ile HTTPS 200 | `evidence/T14_2026-12-21_tls-kaniti.txt` |
| client → app IP | Engelli | Hedef ayaktayken bağlantı başarısız | `evidence/T12_2026-12-28_005705_ag-kaniti.txt` |
| sensor → broker | TCP 8883 + kimlik doğrulama | İzinli konuda mesaj ulaşır | `evidence/T13_2026-12-25_181938_mqtt-yetki.txt` |
| sensor1 → sensor2 konusu | Yazma yetkisi yok | Mesaj alıcıya ulaşmaz | `evidence/T13_2026-12-25_181938_mqtt-yetki.txt` |
| sensor → app IP | Engelli | IP ve port ile negatif test | `evidence/T12_2026-12-28_005705_ag-kaniti.txt` |
| collector → broker | Yalnız okuma | Yazma denemesi reddedilir | `evidence/T13_2026-12-25_181938_mqtt-yetki.txt` |

`ag-kaniti.sh` her iki yasak testinden önce proxy → app1 bağlantısını dener;
bu, hedefin test sırasında ayakta olduğunu gösterir.

## Konteyner adresleri ve rotalar

`./scripts/ip-kaniti.sh` her konteynerin `ip addr` ve `ip route` çıktısını
`evidence/T12_2026-12-28_005711_ip-addr-route.txt` dosyasına yazar.

Beklenen gözlem: iki ağa bağlı proxy ve broker'ın varsayılan rotası internal
olmayan ağdaki geçide (.1) gider, backend için yalnız doğrudan bağlı
(scope link) rota vardır. Yalnız backend'e bağlı app1, app2 ve collector'da
varsayılan rota hiç yoktur, çünkü backend ağı internal'dır.
