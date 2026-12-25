"""Sanal sensör (T09, Grup 4): her saniye bir JSON mesaj yayınlar.

Sürekli çalışma :  python sensor.py
Deney (T20)     :  python sensor.py --qos 1 --count 120
"""

import argparse
import json
import math
import os
import random
import signal
import sys
import threading
import time

from ortak import baglan, istemci_olustur, simdi

SENSOR_ID = os.environ["SENSOR_ID"]
TOPIC = os.environ["MQTT_TOPIC"]
DAGILIM = os.environ["DAGILIM"]


def poisson(ortalama):
    """Knuth yöntemi: çarpım e^-ortalama altına inene kadar rastgele sayı çarp."""
    sinir, k, carpim = math.exp(-ortalama), 0, random.random()
    while carpim > sinir:
        k += 1
        carpim *= random.random()
    return k


def deger_uret():
    # Parametreler docs/hipotezler.md içindeki senaryodan
    if DAGILIM == "normal":
        return round(random.gauss(22.0, 1.5), 2)   # sıcaklık, °C
    if DAGILIM == "poisson":
        return poisson(25)                         # derslikteki kişi sayısı
    raise SystemExit(f"Bilinmeyen DAGILIM: {DAGILIM}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--qos", type=int, choices=(0, 1),
                   default=int(os.environ.get("MQTT_QOS", "1")))
    p.add_argument("--count", type=int, default=0, help="mesaj sayısı, 0 = sürekli")
    p.add_argument("--interval", type=float, default=1.0, help="saniye")
    a = p.parse_args()

    dur, bagli = threading.Event(), threading.Event()
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, lambda *_: dur.set())

    def on_connect(c, u, flags, rc, props):
        print(f"{SENSOR_ID}: baglanti sonucu: {rc}", flush=True)
        if not rc.is_failure:
            bagli.set()

    def on_publish(c, u, mid, rc, props):
        if rc.is_failure:                          # yalnız QoS 1'de cevap gelir
            print(f"{SENSOR_ID}: yayin reddedildi mid={mid}: {rc}", flush=True)

    # Deneyde ayrı kimlik: aynı kimlikli iki istemci birbirinin bağlantısını düşürür
    c = istemci_olustur(SENSOR_ID if a.count == 0 else f"{SENSOR_ID}-deney")
    c.on_connect, c.on_publish = on_connect, on_publish
    baglan(c)

    while not bagli.wait(0.2):
        if dur.is_set():
            return 1

    bilgiler, seq = [], 0
    baslangic = time.monotonic()
    while not dur.is_set() and (a.count == 0 or seq < a.count):
        seq += 1
        mesaj = {"sensor_id": SENSOR_ID, "seq": seq,
                 "sent_at": simdi(), "value": deger_uret()}
        bilgi = c.publish(TOPIC, json.dumps(mesaj), qos=a.qos)
        if a.count:
            bilgiler.append(bilgi)
        # Hedef zamana göre bekle: küçük gecikmeler birikip aralığı kaydırmaz
        dur.wait(max(0.0, baslangic + seq * a.interval - time.monotonic()))

    # Deneyde: kuyruktakiler gitsin (QoS 0: sokete yazıldı, QoS 1: PUBACK geldi)
    son = time.monotonic() + 15
    for b in bilgiler:
        b.wait_for_publish(max(0.0, son - time.monotonic()))
    tamam = sum(b.is_published() for b in bilgiler)
    c.disconnect()
    c.loop_stop()
    if a.count:
        print(f"{SENSOR_ID}: qos={a.qos} uretilen={seq} tamamlanan={tamam}", flush=True)
        return 0 if seq == a.count else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
