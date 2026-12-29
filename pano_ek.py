# -*- coding: utf-8 -*-
"""Botun panel, işlem planı, ayrıntı ve tarama modeli hesaplarını panoya taşır (aynı kod kullanılır)."""
import datetime, json, sys, time, types, urllib.request

# plan.py grafik için matplotlib ister; pano grafik çizdirmez
try:
    import matplotlib.figure  # noqa
except ImportError:
    sys.modules["matplotlib"] = types.ModuleType("matplotlib")
    sys.modules["matplotlib.figure"] = types.SimpleNamespace(Figure=None)

import panel, plan, seviyeler


def sayi(x, d=2):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def yuzde(x):
    if abs(x) < 1e-9:
        return "• %0,00"
    return ("▲ %" if x > 0 else "▼ %") + sayi(abs(x))


def cmf(h, l, c, v, n=20):
    if len(c) < n:
        return None
    ust = alt = 0.0
    for a, b, k, m in zip(h[-n:], l[-n:], c[-n:], v[-n:]):
        ust += (((k - b) - (a - k)) / (a - b) if a > b else 0.0) * m
        alt += m
    return ust / alt if alt > 0 else 0.0


def hesapla(secili):
    """secili: {kod: [[gün, açılış, yüksek, düşük, kapanış, hacim], ...]}"""
    veri = {k: [r[1:6] + [r[0]] for r in a] for k, a in secili.items()}

    def mumlar(kod, dilim):
        if dilim != "1d":
            raise ValueError("panoda yalnızca günlük")
        return veri[kod]

    B = types.SimpleNamespace(seviyeler=seviyeler, sayi=sayi, yuzde=yuzde, cmf=cmf,
                              gunluk_satirlar=veri.__getitem__)
    panel.B, panel.P, plan.B = B, plan, B
    plan.mumlar, plan.kayit = mumlar, lambda *a: {}

    sonuc, hata = {}, 0
    saat = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).strftime("%d.%m %H:%M")
    for kod, a in veri.items():
        try:
            m = panel.olcumler(a)
            _, p = plan.plan_yap(kod, "1d")
            c = [r[3] for r in a]
            damga = (f"<span class='bayat'>⚠️ PLAN GÜNCEL DEĞİL, fiyatı kontrol edin<br></span>"
                     f"<i>Hesapta kullanılan fiyat {sayi(a[-1][3])} · veri günü {a[-1][5]} · "
                     f"hesaplama {saat} · Yahoo, gecikmeli olabilir</i>\n\n")
            sonuc[kod] = {
                "m": [t for t, (_, kural) in panel.MODELLER.items() if kural(m)],
                "g": panel.karar(a)[0].split()[-1],
                "panel": damga + panel.panel_metni(0, kod),
                "plan": damga + plan.senaryolar(a, p) + "\n\n" + plan.yapi_metni(a),
                "ayrinti": seviyeler.rapor(kod, a, panel.rsi_seri(c),
                                           cmf(*[[r[i] for r in a] for i in (1, 2, 3, 4)]) or 0),
            }
        except Exception as ex:
            hata += 1
            if hata <= 3:
                print("Ek hesap yapilamadi", kod, type(ex).__name__, ex)
    print("Panel/plan/ayrinti: %d hisse, %d hata" % (len(sonuc), hata))
    temel = temel_cek()
    for kod, e in sonuc.items():
        metin, puan = temel.get(kod, (None, "⚪ VERİ YOK"))
        if metin:
            e["temel"] = metin
        e["ozet"] = f"<b>Teknik:</b> {teknik_puani(secili[kod], e['g'])}<br><b>Temel:</b> {puan}"
    return sonuc


# ------------------------------------------------------------ temel veriler
ALANLAR = ["price_earnings_ttm", "price_book_fq", "net_income_ttm", "total_revenue_yoy_growth_ttm",
           "return_on_equity", "debt_to_equity", "market_cap_basic", "net_income_fq"]


def mn(x):
    return f"{sayi(x / 1e9)} milyar TL" if abs(x) >= 1e9 else f"{sayi(x / 1e6, 1)} milyon TL"


def temel_metni(d):
    fk, pddd, kar, buyume, roe, borc, deger, ceyrek = d
    s = lambda x, f=sayi: "veri yok" if x is None else f(x)
    satir = [
        f"Son çeyrek net kâr: {s(ceyrek, mn)}" + (" 🔴 ZARAR" if ceyrek is not None and ceyrek < 0 else ""),
        f"Son 12 ay net kâr: {s(kar, mn)}" + (" 🔴 ZARAR" if kar is not None and kar < 0 else ""),
        f"F/K: {s(fk)}" + (" (zararda olduğu için hesaplanmaz)" if fk is None and kar is not None and kar < 0 else ""),
        f"PD/DD: {s(pddd)}",
        f"Özkaynak kârlılığı: {s(roe, lambda x: '%' + sayi(x, 1))}",
        f"Borç / özkaynak: {s(borc)} (bankalarda anlamlı değil)",
        f"Piyasa değeri: {s(deger, mn)}",
        "<i>Kaynak: TradingView (resmi değil). Enflasyon muhasebesi ve eksik veri yanıltabilir; "
        "karar öncesi KAP'taki son bilançoya bakın.</i>",
    ]
    return "\n".join(satir)


def temel_puani(d):
    """(alınan, bakılan, etiket). Verisi olmayan ölçüt sayılmaz."""
    fk, pddd, kar, buyume, roe, borc, deger, ceyrek = d
    olcut = [(ceyrek, lambda x: x > 0), (kar, lambda x: x > 0), (roe, lambda x: x >= 20),
             (borc, lambda x: 0 <= x < 1), (pddd, lambda x: 0 < x < 2)]
    var = [kural(x) for x, kural in olcut if x is not None]
    if len(var) < 3:
        return "⚪ VERİ YETERSİZ"
    n, top = sum(var), len(var)
    etiket = "🟢 OLUMLU" if n / top >= .7 else "🔴 OLUMSUZ" if n / top <= .4 else "🟡 KARIŞIK"
    zarar = (ceyrek is not None and ceyrek < 0) or (kar is not None and kar < 0)
    if zarar and etiket.startswith("🟢"):
        etiket = "🟡 KARIŞIK"
    return f"{etiket} ({n}/{top})" + (" · zarar var" if zarar else "")


def teknik_puani(a, karar):
    c = [r[4] for r in a]
    para = cmf(*[[r[i] for r in a] for i in (2, 3, 4, 5)]) or 0
    n = {"GİR": 1, "HAZIRLAN": .5}.get(karar, 0)
    n += (c[-1] > sum(c[-50:]) / len(c[-50:])) + (1 if para > .05 else 0 if para < -.05 else .5)
    etiket = "🟢 OLUMLU" if n >= 2 else "🔴 OLUMSUZ" if n <= 1 else "🟡 KARIŞIK"
    return f"{etiket} ({sayi(n, 1)}/3)"


def temel_cek():
    """{kod: metin}. Hata olursa boş döner, pano yine üretilir."""
    govde = json.dumps({"columns": ["name"] + ALANLAR, "range": [0, 1500]}).encode()
    try:
        istek = urllib.request.Request("https://scanner.tradingview.com/turkey/scan", data=govde,
                                       headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
        veri = json.loads(urllib.request.urlopen(istek, timeout=30).read())["data"]
        sonuc = {x["d"][0]: (temel_metni(x["d"][1:]), temel_puani(x["d"][1:])) for x in veri}
    except Exception as ex:
        print("Temel veri alinamadi:", type(ex).__name__, getattr(ex, "read", lambda: ex)())
        return {}
    print("Temel veri: %d sirket" % len(sonuc))
    return sonuc
