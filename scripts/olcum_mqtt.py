#!/usr/bin/env python3
"""MQTT olcum betigi (T16) - Grup 4

Collector'in TEK bir kosuda yazdigi CSV'yi alir; deney kimligi, profil, QoS ve
tekrar bilgisini ekleyip results/raw/ altina olcum dosyasi yazar.

  python3 scripts/olcum_mqtt.py --girdi KOSU.csv --profil P0 --qos 1 --tekrar 1

Collector CSV'sinde beklenen sutunlar: sensor_id, seq, sent_at, received_at
(zamanlar epoch saniye veya saat dilimli ISO 8601). seq 1'den baslar.
Hic gelmeyen mesajlar da basarili=0 satiri olarak yazilir.
"""
import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

SUTUNLAR = ["deney_id", "profil", "qos", "tekrar", "sensor_id", "seq",
            "sent_at", "received_at", "basarili", "yinelenen", "gecikme_ms"]


def saniye(x):
    """Epoch veya ISO 8601 zamani saniyeye cevirir."""
    try:
        return float(x)
    except ValueError:
        t = datetime.fromisoformat(x.replace("Z", "+00:00"))
        if t.tzinfo is None:
            raise ValueError(f"saat dilimi yok: {x}")
        return t.timestamp()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--girdi", required=True)
    p.add_argument("--profil", choices=["P0", "P1", "P2"], required=True)
    p.add_argument("--qos", type=int, choices=[0, 1], required=True)
    p.add_argument("--tekrar", type=int, required=True)
    p.add_argument("--mesaj", type=int, default=120, help="sensor basina uretilen")
    p.add_argument("--sensorler", nargs="+", default=["sensor1", "sensor2"])
    p.add_argument("--cikti", default="results/raw")
    a = p.parse_args()

    with open(a.girdi, newline="") as f:
        okuyucu = csv.DictReader(f)
        eksik = {"sensor_id", "seq", "sent_at", "received_at"} - set(okuyucu.fieldnames or [])
        if eksik:
            sys.exit(f"HATA: collector dosyasinda sutun eksik: {sorted(eksik)}")
        gelen = list(okuyucu)

    deney = f"MQTT-{a.profil}-Q{a.qos}-T{a.tekrar}-{datetime.now():%Y%m%d-%H%M%S}"
    ortak = {"deney_id": deney, "profil": a.profil, "qos": a.qos, "tekrar": a.tekrar}
    beklenen = {(s, n) for s in a.sensorler for n in range(1, a.mesaj + 1)}
    gorulen, satirlar = set(), []
    for r in gelen:
        anahtar = (r["sensor_id"], int(r["seq"]))
        if anahtar not in beklenen:
            sys.exit(f"HATA: beklenmeyen mesaj {anahtar}. Dosyada baska kosu olabilir "
                     f"ya da seq 1-{a.mesaj} araliginda degil.")
        gecikme = (saniye(r["received_at"]) - saniye(r["sent_at"])) * 1000
        satirlar.append({**ortak, "sensor_id": anahtar[0], "seq": anahtar[1],
                         "sent_at": r["sent_at"], "received_at": r["received_at"],
                         "basarili": 1, "yinelenen": int(anahtar in gorulen),
                         "gecikme_ms": round(gecikme, 3)})
        gorulen.add(anahtar)
    for s, n in sorted(beklenen - gorulen):
        satirlar.append({**ortak, "sensor_id": s, "seq": n, "basarili": 0, "yinelenen": 0})

    klasor = Path(a.cikti)
    klasor.mkdir(parents=True, exist_ok=True)
    dosya = klasor / f"{deney}.csv"
    with dosya.open("w", newline="") as f:
        yazici = csv.DictWriter(f, SUTUNLAR)
        yazici.writeheader()
        yazici.writerows(satirlar)
    print(f"{len(gorulen)}/{len(beklenen)} benzersiz mesaj, "
          f"{len(gelen) - len(gorulen)} yinelenen\nDosya: {dosya}")


if __name__ == "__main__":
    main()
