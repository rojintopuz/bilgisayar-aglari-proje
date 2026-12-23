#!/usr/bin/env python3
"""Kesinti deneyi (T21) - Grup 4

Olcumu Eylem'in olcum betigi (T16, --mod kesinti) yapar. Bu betik onu baslatir,
app1'i 30. saniyede durdurur, 60. saniyede yeniden baslatir ve ozeti cikarir.

  python3 scripts/kesinti_deneyi.py --tekrar 1
"""
import argparse
import csv
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

DURDUR_S, BASLAT_S = 30, 60


def docker(*komut):
    s = subprocess.run(["docker", "compose", *komut], capture_output=True, text=True)
    if s.returncode != 0:
        sys.exit(f"HATA: docker compose {' '.join(komut)}\n{s.stderr.strip()}")
    return s.stdout


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def ozetle(csv_yolu, baslatma_s):
    with open(csv_yolu, newline="") as f:
        satirlar = list(csv.DictReader(f))
    iyi = [s for s in satirlar if s["basarili"] == "1"]
    kotu = [s for s in satirlar if s["basarili"] == "0"]
    donus = [float(s["gecen_s"]) for s in iyi
             if s["ornek"] == "app1" and float(s["gecen_s"]) >= baslatma_s]
    oran = 100 * len(iyi) / len(satirlar)
    yield f"basarili istek: {len(iyi)}/{len(satirlar)} (%{oran:.1f})"
    yield f"basarisiz istek: {len(kotu)}, saniyeleri: {[s['gecen_s'] for s in kotu]}"
    for ad, a, b in (("0-30 sn", 0, DURDUR_S), ("30-60 sn", DURDUR_S, BASLAT_S),
                     ("60-90 sn", BASLAT_S, 1e9)):
        dilim = [s["ornek"] for s in iyi if a <= float(s["gecen_s"]) < b]
        yield f"{ad}: app1={dilim.count('app1')} app2={dilim.count('app2')}"
    if donus:
        yield (f"app1'in donusu: {donus[0]:.1f}. sn "
               f"(baslatma komutundan {donus[0] - baslatma_s:.1f} sn sonra)")
    else:
        yield "app1'in donusu: GORULMEDI"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tekrar", type=int, required=True)
    p.add_argument("--olcum", default="scripts/olcum_http.py", help="T16 betigi")
    a = p.parse_args()

    # On kosul: iki ornek de saglikli olmali, yoksa deney gecersizdir
    for ornek in ("app1", "app2"):
        docker("exec", "-T", "proxy", "wget", "-qO-", f"http://{ornek}:8080/health")
    time.sleep(5)  # Caddy'nin saglik kontrolu iki ornegi de gorsun

    basla = utc()
    olcum = subprocess.Popen(
        [sys.executable, a.olcum, "--mod", "kesinti", "--tekrar", str(a.tekrar)],
        stdout=subprocess.PIPE, text=True)
    ilk = olcum.stdout.readline().strip()
    if not ilk.endswith("basladi"):
        olcum.wait()
        sys.exit("HATA: olcum betigi baslamadi")
    t0 = time.monotonic()
    deney = ilk.split()[0]
    print(f"{ilk} (90 sn surer)", flush=True)

    kayit, baslatma = [f"deney: {deney}"], 0.0
    durduruldu = False
    try:
        for hedef, komut in ((DURDUR_S, "stop"), (BASLAT_S, "start")):
            time.sleep(max(0, t0 + hedef - time.monotonic()))
            once, saat = time.monotonic() - t0, utc()
            durduruldu = komut == "stop"
            docker(komut, "app1")
            sonra = time.monotonic() - t0
            kayit.append(f"{saat} docker compose {komut} app1: "
                         f"{once:.2f}. sn basladi, {sonra:.2f}. sn bitti")
            print(kayit[-1], flush=True)
            if komut == "start":
                baslatma = once
    finally:
        if durduruldu:  # yarida kesilirse app1 kapali kalmasin
            subprocess.run(["docker", "compose", "start", "app1"])
    son, _ = olcum.communicate()
    if olcum.returncode != 0:
        sys.exit("HATA: olcum betigi yarida kaldi")

    kayit += ozetle(f"results/raw/{deney}.csv", baslatma)
    Path(f"results/raw/{deney}.olaylar.txt").write_text("\n".join(kayit) + "\n")
    gunluk = Path(f"evidence/T21_{datetime.now():%Y-%m-%d}_proxy-log_{deney}.txt")
    gunluk.parent.mkdir(exist_ok=True)
    gunluk.write_text(docker("logs", "--no-color", "--no-log-prefix",
                             "--since", basla, "proxy"))
    print("\n".join(kayit[3:]))
    print(f"Proxy logu: {gunluk}")


if __name__ == "__main__":
    main()
