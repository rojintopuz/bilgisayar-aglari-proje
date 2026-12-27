#!/usr/bin/env python3
"""Analiz ve grafik betigi (T17 + T23) - Grup 4

results/raw/ altindaki ham CSV'leri okur; tablolari results/ozet/, grafikleri
results/figures/ altina yazar. Ham dosyalari degistirmez. Docker gerekmez.

  Kurulum   : pip install matplotlib   (Ubuntu: sudo apt install python3-matplotlib)
  Calistirma: python scripts/analiz.py
"""
import argparse
import csv
import math
import re
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # pencere acmadan dosyaya cizer
import matplotlib.pyplot as plt

PROFILLER = ["P0", "P1", "P2"]
PROFIL_ADI = {"P0": "P0\nreferans", "P1": "P1\n+50 ms", "P2": "P2\n+50 ms, %1 kayıp"}
MAVI, TURUNCU, KIRMIZI = "#257de0", "#f47230", "#ec4647"
YAZI, SOLUK, CIZGI = "#191919", "#666666", "#e4e4e4"


# ---------- Hesaplama ----------

def oku(yol):
    with open(yol, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def p95(degerler):
    """Hocanin verdigi yontem: sirali n olcumde ceil(0,95 x n). siradaki deger."""
    sirali = sorted(degerler)
    return sirali[math.ceil(0.95 * len(sirali)) - 1]


def http_ozetle(raw):
    ozet, sureler = [], {p: [] for p in PROFILLER}
    for yol in sorted(raw.glob("HTTP-P*.csv")):
        s = [r for r in oku(yol) if r["asama"] == "olcum"]  # isinma haric
        iyi = [float(r["sure_ms"]) for r in s if r["basarili"] == "1"]
        ozet.append({
            "profil": s[0]["profil"], "tekrar": int(s[0]["tekrar"]),
            "istek": len(s), "basarili": len(iyi),
            "timeout": sum(r["timeout_oldu"] == "1" for r in s),
            "basari_orani": 100 * len(iyi) / len(s),
            "medyan_ms": statistics.median(iyi), "p95_ms": p95(iyi),
            "en_uzun_ms": max(iyi)})
        sureler[s[0]["profil"]] += iyi
    return ozet, sureler


def mqtt_ozetle(raw):
    ozet = []
    for yol in sorted(raw.glob("MQTT-P*.csv")):
        s = oku(yol)
        gelen = [r for r in s if r["basarili"] == "1"]
        uretilen = {(r["sensor_id"], r["seq"]) for r in s}
        benzersiz = {(r["sensor_id"], r["seq"]) for r in gelen}
        # Gecikme: her mesajin ilk alimi (yinelenen kopyalar haric)
        gecikme = [float(r["gecikme_ms"]) for r in gelen if r["yinelenen"] == "0"]
        ozet.append({
            "profil": s[0]["profil"], "qos": int(s[0]["qos"]),
            "tekrar": int(s[0]["tekrar"]), "uretilen": len(uretilen),
            "benzersiz": len(benzersiz), "yinelenen": len(gelen) - len(benzersiz),
            "teslim_orani": 100 * len(benzersiz) / len(uretilen),
            "medyan_ms": statistics.median(gecikme), "p95_ms": p95(gecikme),
            "en_uzun_ms": max(gecikme)})
    return ozet


def toparlanma(satirlar, durdurma_s):
    """app1 durdurulduktan sonraki ilk 5 ardisik basarili istegin baslangicina kadar gecen sure."""
    sonra = [r for r in satirlar if float(r["gecen_s"]) >= durdurma_s]
    if all(r["basarili"] == "1" for r in sonra):
        return "ölçüm çözünürlüğünde kesinti gözlenmedi"
    for i in range(len(sonra) - 4):
        if all(r["basarili"] == "1" for r in sonra[i:i + 5]):
            return f"{float(sonra[i]['gecen_s']) - durdurma_s:.1f} sn"
    return "toparlanmadı"


def kesinti_ozetle(raw, secilen):
    ozet, kosular = [], {}
    for yol in raw.glob("KESINTI-T*.csv"):
        s = oku(yol)
        t = int(s[0]["tekrar"])
        olay = yol.with_name(yol.stem + ".olaylar.txt").read_text(encoding="utf-8")
        durdur = float(re.search(r"stop app1: (\d+\.\d+)", olay).group(1))
        baslat = float(re.search(r"start app1: (\d+\.\d+)", olay).group(1))
        # Her istek planlanan saniyesinden 1 sn'den az sapmali (T21 kontroluyle ayni kural)
        sapma = max(float(r["gecen_s"]) - i for i, r in enumerate(s))
        donus = [float(r["gecen_s"]) for r in s if r["ornek"] == "app1"
                 and r["basarili"] == "1" and float(r["gecen_s"]) >= baslat]
        iyi = sum(r["basarili"] == "1" for r in s)
        ozet.append({
            "tekrar": t, "kullanildi": "evet" if t in secilen else "hayir",
            "zamanlama": "gecerli" if sapma < 1 else "bozuk", "en_cok_sapma_s": sapma,
            "istek": len(s), "basarisiz": len(s) - iyi,
            "basari_orani": 100 * iyi / len(s),
            "app1_donus_s": donus[0] - baslat if donus else "",
            "toparlanma": toparlanma(s, durdur)})
        if t in secilen:
            kosular[t] = (s, durdur, baslat)
    return sorted(ozet, key=lambda r: r["tekrar"]), kosular


def birlestir(ozet, anahtarlar, olculer):
    """Tekrarlari birlestirir: her olcu icin ortalama, en kucuk, en buyuk."""
    gruplar = {}
    for r in ozet:
        gruplar.setdefault(tuple(r[a] for a in anahtarlar), []).append(r)
    sonuc = []
    for anahtar, rs in sorted(gruplar.items()):
        satir = dict(zip(anahtarlar, anahtar))
        satir["tekrar_sayisi"] = len(rs)
        for o in olculer:
            d = [r[o] for r in rs]
            satir[f"{o}_ort"] = statistics.mean(d)
            satir[f"{o}_min"], satir[f"{o}_maks"] = min(d), max(d)
        sonuc.append(satir)
    return sonuc


def eksik_kontrol(http, mqtt, kesinti, secilen):
    """Eksik veriyle sessizce grafik cizmemek icin."""
    hata = []
    for p in PROFILLER:
        k = sorted((r["tekrar"], r["istek"]) for r in http if r["profil"] == p)
        if k != [(1, 100), (2, 100), (3, 100)]:
            hata.append(f"HTTP {p}: 3 tekrar x 100 istek bekleniyordu, bulunan {k}")
        for q in (0, 1):
            k = sorted((r["tekrar"], r["uretilen"]) for r in mqtt
                       if r["profil"] == p and r["qos"] == q)
            if k != [(1, 240), (2, 240), (3, 240)]:
                hata.append(f"MQTT {p} QoS {q}: 3 tekrar x 240 mesaj bekleniyordu, bulunan {k}")
    gecerli = [r["tekrar"] for r in kesinti
               if r["tekrar"] in secilen and r["zamanlama"] == "gecerli"]
    if gecerli != sorted(secilen):
        hata.append(f"Kesinti: gecerli tekrarlar {sorted(secilen)} bekleniyordu, bulunan {gecerli}")
    if hata:
        sys.exit("HATA: veri eksik, grafik cizilmedi.\n- " + "\n- ".join(hata))


def tablo_yaz(yol, satirlar):
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, satirlar[0].keys())
        w.writeheader()
        for r in satirlar:
            w.writerow({k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()})


# ---------- Grafikler ----------

def tr(x, basamak=0):
    return f"{x:.{basamak}f}".replace(".", ",")


def duzenle(ax, baslik, y=""):
    ax.set_title(baslik, loc="left", fontsize=11, color=YAZI, pad=10)
    ax.set_ylabel(y, color=SOLUK)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(CIZGI)
    ax.tick_params(length=0, colors=SOLUK)
    ax.grid(axis="y", color=CIZGI, linewidth=0.8)
    ax.set_axisbelow(True)


def sutunlar(ax, x, satirlar, birlesik, olcu, renk, en, basamak=0, etiket=None):
    """Sutun = 3 tekrarin ortalamasi, dik cizgi = min-maks, noktalar = tekrarlar."""
    ort, mn, mk = (birlesik[f"{olcu}_{e}"] for e in ("ort", "min", "maks"))
    ax.bar(x, ort, en, color=renk, label=etiket)
    ax.vlines(x, mn, mk, color=YAZI, linewidth=1.2, zorder=3)
    d = [r[olcu] for r in satirlar]
    ax.scatter([x + (i - 1) * en * 0.25 for i in range(len(d))], d, s=20,
               color="white", edgecolor=YAZI, linewidth=1, zorder=4)
    ax.annotate(tr(ort, basamak), (x, mk), xytext=(0, 7), textcoords="offset points",
                ha="center", color=YAZI, fontsize=9.5)


def kaydet(fig, yol, baslik, not_):
    fig.suptitle(baslik, x=0.01, ha="left", fontsize=13, fontweight="bold", color=YAZI)
    fig.supxlabel(not_, x=0.01, ha="left", fontsize=8.5, color=SOLUK)
    fig.savefig(yol, dpi=200, facecolor="white")
    plt.close(fig)


def grafik_http(ozet, birlesik, yol):
    fig, eksenler = plt.subplots(1, 3, figsize=(10, 4.3), layout="constrained")
    for ax, olcu, baslik, basamak in zip(
            eksenler, ("medyan_ms", "p95_ms", "basari_orani"),
            ("Medyan süre (ms)", "p95 süre (ms)", "Başarı oranı (%)"), (0, 0, 0)):
        for i, b in enumerate(birlesik):
            sutunlar(ax, i, [r for r in ozet if r["profil"] == b["profil"]],
                     b, olcu, MAVI, 0.45, basamak)
        ax.set_xticks(range(3), [PROFIL_ADI[p] for p in PROFILLER])
        ax.set_xlim(-0.6, 2.6)
        duzenle(ax, baslik)
        ax.margins(y=0.15)
    eksenler[2].set_ylim(0, 115)
    eksenler[2].set_yticks(range(0, 101, 20))
    kaydet(fig, yol, "HTTP: profillere göre süre ve başarı oranı",
           "Sütun: 3 tekrarın ortalaması. Noktalar: tekrarlar. Dik çizgi: min–maks. "
           "Her tekrar 100 istek, HTTP/1.1, her istekte yeni bağlantı (süre DNS+TCP+TLS dahil).")


def grafik_mqtt(ozet, birlesik, yol):
    fig, eksenler = plt.subplots(1, 3, figsize=(10, 4.5), layout="constrained")
    for ax, olcu, baslik, basamak in zip(
            eksenler, ("teslim_orani", "medyan_ms", "p95_ms"),
            ("Benzersiz teslim oranı (%)", "Medyan gecikme (ms)", "p95 gecikme (ms)"), (0, 1, 1)):
        for b in birlesik:
            x = PROFILLER.index(b["profil"]) + (b["qos"] - 0.5) * 0.4
            sutunlar(ax, x, [r for r in ozet if (r["profil"], r["qos"]) == (b["profil"], b["qos"])],
                     b, olcu, (MAVI, TURUNCU)[b["qos"]], 0.36, basamak,
                     f"QoS {b['qos']}" if b["profil"] == "P0" else None)
        ax.set_xticks(range(3), [PROFIL_ADI[p] for p in PROFILLER])
        duzenle(ax, baslik)
        ax.margins(y=0.15)
    eksenler[0].set_ylim(0, 115)
    eksenler[0].set_yticks(range(0, 101, 20))
    fig.legend(*eksenler[0].get_legend_handles_labels(), loc="outside upper right",
               ncols=2, frameon=False)
    kaydet(fig, yol, "MQTT: QoS 0 ve QoS 1 karşılaştırması",
           "Sütun: 3 tekrarın ortalaması. Noktalar: tekrarlar. Dik çizgi: min–maks. "
           "Her koşu 2 sensör × 120 = 240 mesaj.")


def grafik_kesinti(kosular, yol):
    fig, eksenler = plt.subplots(len(kosular), 1, figsize=(10, 5.6), sharex=True,
                                 layout="constrained", squeeze=False)
    for ax, (t, (s, durdur, baslat)) in zip(eksenler[:, 0], sorted(kosular.items())):
        for y, ad, renk, sekil in ((2, "app1", MAVI, "o"), (1, "app2", TURUNCU, "o"),
                                   (0, "", KIRMIZI, "X")):
            x = [float(r["gecen_s"]) for r in s
                 if (r["ornek"] == ad and r["basarili"] == "1" if ad else r["basarili"] == "0")]
            ax.scatter(x, [y] * len(x), s=26, color=renk, marker=sekil, zorder=3)
        iyi = sum(r["basarili"] == "1" for r in s)
        duzenle(ax, f"Tekrar T{t}: {iyi}/{len(s)} istek başarılı")
        ax.axvspan(durdur, baslat, color="#f3f3f3", zorder=0)
        for a in (durdur, baslat):
            ax.axvline(a, color=SOLUK, linewidth=1.2, linestyle=(0, (5, 3)), zorder=1)
        ax.set_yticks([2, 1, 0], ["app1 cevapladı", "app2 cevapladı", "başarısız"])
        ax.set_ylim(-0.6, 2.6)
        ax.set_xlim(-1, 91)
    ilk = eksenler[0, 0]
    _, durdur, baslat = kosular[min(kosular)]
    for a, yazi in ((durdur, " app1 durduruldu"), (baslat, " app1 başlatıldı")):
        ilk.annotate(yazi, (a, 1), xycoords=("data", "axes fraction"), va="bottom",
                     fontsize=9, color=SOLUK)
    eksenler[-1, 0].set_xticks(range(0, 91, 10))
    eksenler[-1, 0].set_xlabel("Deney süresi (sn)", color=SOLUK)
    kaydet(fig, yol, "Kesinti deneyi: her saniyedeki isteğe kim cevap verdi?",
           "Her nokta bir HTTP isteği (saniyede 1 istek, 1 sn timeout). "
           "Gri alan: app1'in kapalı olduğu süre.")


def grafik_dagilim(sureler, yol):
    fig, ax = plt.subplots(figsize=(10, 4.2), layout="constrained")
    for i, p in enumerate(PROFILLER):
        y = [i + ((k * 7) % 11 - 5) * 0.045 for k in range(len(sureler[p]))]  # ust uste binmesin
        ax.scatter(sureler[p], y, s=16, color=MAVI, alpha=0.45, linewidth=0)
    ax.set_xscale("log")
    ax.set_xticks([5, 10, 20, 50, 100, 200, 500, 1000], ["5", "10", "20", "50", "100", "200", "500", "1000"])
    ax.minorticks_off()
    ax.set_yticks(range(3), [PROFIL_ADI[p] for p in PROFILLER])
    ax.invert_yaxis()
    ax.set_xlabel("Toplam süre (ms, logaritmik eksen)", color=SOLUK)
    duzenle(ax, "Her nokta bir istek, profil başına 300 istek")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=CIZGI, linewidth=0.8)
    kaydet(fig, yol, "HTTP: paket kaybı birkaç isteği çok uzatıyor",
           "P1 ve P2'nin çoğu isteği aynı yerde; P2'de sağda kalan noktalar gecikmeli isteklerdir.")


# ---------- Hipotezler (docs/hipotezler.md) ----------

def hipotez_kontrol(http_b, kesinti):
    p = {r["profil"]: r for r in http_b}
    k = [r for r in kesinti if r["kullanildi"] == "evet"]
    artis = p["P1"]["medyan_ms_ort"] - p["P0"]["medyan_ms_ort"]
    donusler = [r["app1_donus_s"] for r in k]
    donus_ok = all(d != "" and d <= 10 for d in donusler)
    testler = [
        ("H1a kesintide basari orani en az %95", min(r["basari_orani"] for r in k) >= 95,
         f"en dusuk %{min(r['basari_orani'] for r in k):.1f}"),
        ("H1b app1 en gec 10 sn icinde geri doner", donus_ok,
         "sn: " + ", ".join(f"{d:.1f}" if d != "" else "donmedi" for d in donusler)),
        ("H2a P1 medyani P0'dan en az 50 ms uzun", artis >= 50, f"fark {artis:.1f} ms"),
        ("H2b P2'nin p95'i P1'den yuksek", p["P2"]["p95_ms_ort"] > p["P1"]["p95_ms_ort"],
         f"P1 {p['P1']['p95_ms_ort']:.1f} ms, P2 {p['P2']['p95_ms_ort']:.1f} ms"),
        ("H2c P2 basari orani %99'un ustunde", p["P2"]["basari_orani_ort"] > 99,
         f"%{p['P2']['basari_orani_ort']:.1f}")]
    return [f"{'DESTEKLENDI  ' if ok else 'DESTEKLENMEDI'} | {ad} | {deger}"
            for ad, ok, deger in testler]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--kesinti", type=int, nargs="+", default=[8, 9, 10],
                   help="grafikte kullanilacak kesinti tekrarlari")
    a = a.parse_args()
    kok = Path(__file__).resolve().parent.parent
    raw, ozet, figur = (kok / "results" / k for k in ("raw", "ozet", "figures"))
    ozet.mkdir(exist_ok=True)
    figur.mkdir(exist_ok=True)

    http, sureler = http_ozetle(raw)
    mqtt = mqtt_ozetle(raw)
    kesinti, kosular = kesinti_ozetle(raw, a.kesinti)
    eksik_kontrol(http, mqtt, kesinti, a.kesinti)

    http_b = birlestir(http, ["profil"], ["basari_orani", "medyan_ms", "p95_ms"])
    mqtt_b = birlestir(mqtt, ["profil", "qos"],
                       ["teslim_orani", "yinelenen", "medyan_ms", "p95_ms"])
    for ad, tablo in (("http_tekrarlar", http), ("http_ozet", http_b),
                      ("mqtt_tekrarlar", mqtt), ("mqtt_ozet", mqtt_b),
                      ("kesinti_tekrarlar", kesinti)):
        tablo_yaz(ozet / f"{ad}.csv", tablo)

    grafik_http(http, http_b, figur / "1_http_sure_basari.png")
    grafik_mqtt(mqtt, mqtt_b, figur / "2_mqtt_qos.png")
    grafik_kesinti(kosular, figur / "3_kesinti.png")
    grafik_dagilim(sureler, figur / "4_http_dagilim.png")

    satirlar = hipotez_kontrol(http_b, kesinti)
    (ozet / "hipotezler.txt").write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    print("\n".join(satirlar))
    print("Tablolar: results/ozet/   Grafikler: results/figures/")


if __name__ == "__main__":
    main()
