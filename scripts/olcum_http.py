#!/usr/bin/env python3
"""HTTP olcum betigi (T16) - Grup 4

Linux VM'de, repo klasorunde calisir. Istekleri istemci konteynerinin (client1)
icindeki curl ile gonderir, her istegi results/raw/ altina bir CSV satiri yazar.

  Profil deneyi : python3 scripts/olcum_http.py --profil P0 --tekrar 1
  Kesinti deneyi: python3 scripts/olcum_http.py --mod kesinti --tekrar 1

Bu betik netem kurali EKLEMEZ ve app1'i DURDURMAZ. Yalnizca olcer; netem
kuralinin yazilan profille uyustugunu kontrol eder.
Her istek yeni bir curl, yani yeni baglantidir: sure DNS+TCP+TLS'i de icerir.
"""
import argparse
import csv
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

CA_PROXY = "/data/caddy/pki/authorities/local/root.crt"
CA_ISTEMCI = "/tmp/g04-ca.crt"
SUTUNLAR = ["deney_id", "mod", "profil", "tekrar", "asama", "istek_no",
            "baslangic_utc", "gecen_s", "basarili", "durum_kodu", "http_surumu",
            "timeout_oldu", "timeout_s", "sure_ms", "dns_ms", "tcp_ms", "tls_ms",
            "ornek", "curl_cikis"]
# curl'un sonucu yazma bicimi. Sureler saniyedir ve istegin basindan olculur.
BICIM = ("\n@@%{http_code}|%{http_version}|%{time_total}|"
         "%{time_namelookup}|%{time_connect}|%{time_appconnect}")


def calistir(*komut):
    s = subprocess.run(komut, capture_output=True, text=True)
    if s.returncode != 0:
        sys.exit(f"HATA: {' '.join(komut)}\n{s.stderr.strip()}")
    return s.stdout


def ca_kopyala(istemci):
    """Yalniz CA SERTIFIKASINI kopyalar; ozel anahtara dokunmaz."""
    with tempfile.TemporaryDirectory() as d:
        yerel = f"{d}/ca.crt"
        calistir("docker", "compose", "cp", f"proxy:{CA_PROXY}", yerel)
        calistir("docker", "compose", "cp", yerel, f"{istemci}:{CA_ISTEMCI}")


def profil_uygun(profil, qdisc):
    """tc ciktisi secilen profille ayni mi?"""
    gecikme = re.search(r"delay 50(\.0)?ms", qdisc) is not None
    kayip = re.search(r"loss (\S+)%", qdisc)
    if profil == "P0":
        return "netem" not in qdisc
    if profil == "P1":
        return gecikme and kayip is None
    return gecikme and kayip is not None and float(kayip.group(1)) == 1.0


def istek_at(kap, url, timeout):
    """Tek istek gonderir, sonucu sozluk olarak dondurur."""
    zaman = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    komut = ["docker", "exec", kap, "curl", "-sS", "--http1.1",
             "--cacert", CA_ISTEMCI, "--max-time", str(timeout),
             "-o", "/dev/null", "-D", "-", "-w", BICIM, url]
    s = subprocess.run(komut, capture_output=True, text=True)
    basliklar, ayrac, olcum = s.stdout.rpartition("@@")
    if not ayrac:  # curl hic calismadi: bu bir olcum degil, kurulum hatasidir
        raise RuntimeError(f"curl calismadi: {s.stderr.strip()}")
    kod, surum, toplam, dns, tcp, tls = olcum.strip().split("|")
    ornek = re.search(r"^x-instance-id:\s*(\S+)", basliklar, re.I | re.M)

    def ms(x):
        return round(float(x) * 1000, 3)
    return {"baslangic_utc": zaman,
            "basarili": int(s.returncode == 0 and kod == "200"),
            "durum_kodu": kod, "http_surumu": surum,
            "timeout_oldu": int(s.returncode == 28),  # 28 = curl timeout kodu
            "timeout_s": timeout, "sure_ms": ms(toplam), "dns_ms": ms(dns),
            "tcp_ms": ms(tcp), "tls_ms": ms(tls),
            "ornek": ornek.group(1) if ornek else "",
            "curl_cikis": s.returncode}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mod", choices=["profil", "kesinti"], default="profil")
    p.add_argument("--profil", choices=["P0", "P1", "P2"], default="P0")
    p.add_argument("--tekrar", type=int, required=True)
    p.add_argument("--istek", type=int, default=100, help="olcum istegi sayisi")
    p.add_argument("--isinma", type=int, default=10)
    p.add_argument("--sure", type=int, default=90, help="kesinti suresi (sn)")
    p.add_argument("--istemci", default="client1")
    p.add_argument("--arayuz", default="eth0")
    p.add_argument("--url", default="https://portal.g04.test/")
    p.add_argument("--cikti", default="results/raw")
    a = p.parse_args()
    if a.mod == "kesinti" and a.profil != "P0":
        p.error("kesinti deneyi normal kosulda (P0) yapilir")

    kap = calistir("docker", "compose", "ps", "-q", a.istemci).strip()
    if not kap:
        sys.exit(f"HATA: {a.istemci} calismiyor. Once servisleri baslat.")
    ca_kopyala(a.istemci)
    qdisc = calistir("docker", "exec", kap, "tc", "qdisc", "show", "dev", a.arayuz)
    if not profil_uygun(a.profil, qdisc):
        sys.exit(f"HATA: netem kurali {a.profil} ile uyusmuyor, olcum yapilmadi.\n"
                 f"tc ciktisi: {qdisc.strip()}")

    ad = "KESINTI" if a.mod == "kesinti" else f"HTTP-{a.profil}"
    deney = f"{ad}-T{a.tekrar}-{datetime.now():%Y%m%d-%H%M%S}"
    klasor = Path(a.cikti)
    klasor.mkdir(parents=True, exist_ok=True)
    (klasor / f"{deney}.qdisc.txt").write_text(qdisc)
    dosya = klasor / f"{deney}.csv"
    ozet = []

    with dosya.open("w", newline="") as f:
        yazici = csv.DictWriter(f, SUTUNLAR)
        yazici.writeheader()
        t0 = time.monotonic()

        def yaz(asama, no, gecen, sonuc):
            yazici.writerow({"deney_id": deney, "mod": a.mod, "profil": a.profil,
                             "tekrar": a.tekrar, "asama": asama, "istek_no": no,
                             "gecen_s": round(gecen, 3), **sonuc})
            f.flush()
            if asama == "olcum":
                ozet.append(sonuc)

        print(f"{deney} basladi", flush=True)
        if a.mod == "profil":
            # Ardisik: biri bitmeden digeri baslamaz, arada 200 ms beklenir.
            for asama, adet in (("isinma", a.isinma), ("olcum", a.istek)):
                for no in range(1, adet + 1):
                    gecen = time.monotonic() - t0
                    yaz(asama, no, gecen, istek_at(kap, a.url, 5))
                    time.sleep(0.2)
        else:
            # Her saniye basinda bir istek. Ayri is parcaciklari sayesinde
            # timeout olan bir istek sonrakini geciktirmez.
            with ThreadPoolExecutor(8) as havuz:
                isler = []
                for no in range(1, a.sure + 1):
                    time.sleep(max(0, t0 + no - 1 - time.monotonic()))
                    gecen = time.monotonic() - t0
                    isler.append((no, gecen, havuz.submit(istek_at, kap, a.url, 1)))
                for no, gecen, i in isler:
                    yaz("olcum", no, gecen, i.result())

    iyi = sum(s["basarili"] for s in ozet)
    print(f"Bitti: {iyi}/{len(ozet)} basarili, "
          f"{sum(s['timeout_oldu'] for s in ozet)} timeout\nDosya: {dosya}")


if __name__ == "__main__":
    main()
