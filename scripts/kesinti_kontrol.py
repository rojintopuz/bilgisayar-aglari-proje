#!/usr/bin/env python3
"""T21 zamanlama kontrolu: her istek planlanan saniyesinden 1 sn'den az gecikmeli."""
import csv
import glob

for y in sorted(glob.glob("results/raw/KESINTI-T*.csv")):
    with open(y, newline="") as f:
        r = list(csv.DictReader(f))
    k = max(float(s["gecen_s"]) - i for i, s in enumerate(r))
    print(y.split("/")[-1], f"en cok gecikme: {k:.2f} sn",
          "GECERLI" if k < 1 else "ZAMANLAMA BOZUK")
