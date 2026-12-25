"""Collector (T10, Grup 4): iki sensör konusunu dinler, alım zamanıyla CSV'ye yazar.

Sürekli çalışma :  python collector.py            -> /data/canli/collector.csv
Deney (T20)     :  python collector.py --run-id X --out /data/mqtt/X.csv
"""

import argparse
import csv
import json
import os
import pathlib
import signal
import threading

from ortak import baglan, istemci_olustur, simdi

KONULAR = ["campus/g04/sensor1/temperature", "campus/g04/sensor2/occupancy"]
BASLIK = ["run_id", "topic", "sensor_id", "seq", "sent_at", "received_at",
          "value", "qos", "dup"]
# Deney betiği bu dosyalarla collector'ın hazır olduğunu anlar ve onu durdurur
PID, HAZIR = pathlib.Path("/tmp/collector.pid"), pathlib.Path("/tmp/collector.hazir")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-id", default="canli")
    p.add_argument("--out", default="/data/canli/collector.csv")
    a = p.parse_args()

    dur = threading.Event()
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, lambda *_: dur.set())

    yol = pathlib.Path(a.out)
    yol.parent.mkdir(parents=True, exist_ok=True)
    f = yol.open("a", newline="", encoding="utf-8")
    yaz = csv.writer(f)
    if f.tell() == 0:
        yaz.writerow(BASLIK)
        f.flush()

    def on_connect(c, u, flags, rc, props):
        print(f"collector: baglanti sonucu: {rc}", flush=True)
        if not rc.is_failure:
            c.subscribe([(k, 1) for k in KONULAR])  # kopunca yeniden abone olur

    def on_subscribe(c, u, mid, rcs, props):
        print("collector: abonelik:", [str(r) for r in rcs], flush=True)
        if not any(r.is_failure for r in rcs):
            HAZIR.touch()

    def on_message(c, u, m):
        alindi = simdi()                            # ilk iş: alım zamanı
        try:
            d = json.loads(m.payload)
            satir = [a.run_id, m.topic, d["sensor_id"], d["seq"], d["sent_at"],
                     alindi, d["value"], m.qos, int(m.dup)]
        except (ValueError, KeyError, TypeError) as e:
            print(f"collector: bozuk mesaj ({m.topic}): {e!r}", flush=True)
            return
        yaz.writerow(satir)
        f.flush()

    HAZIR.unlink(missing_ok=True)
    PID.write_text(str(os.getpid()))
    c = istemci_olustur("collector" if a.run_id == "canli" else "collector-deney")
    c.on_connect, c.on_subscribe, c.on_message = on_connect, on_subscribe, on_message
    baglan(c)
    dur.wait()
    c.disconnect()
    c.loop_stop()
    f.close()
    HAZIR.unlink(missing_ok=True)
    PID.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
