# -*- coding: utf-8 -*-
"""Botun panel, işlem planı, ayrıntı ve tarama modeli hesaplarını panoya taşır (aynı kod kullanılır)."""
import sys, time, types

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
    for kod, a in veri.items():
        try:
            m = panel.olcumler(a)
            _, p = plan.plan_yap(kod, "1d")
            c = [r[3] for r in a]
            sonuc[kod] = {
                "m": [t for t, (_, kural) in panel.MODELLER.items() if kural(m)],
                "g": panel.karar(a)[0].split()[-1],
                "panel": panel.panel_metni(0, kod),
                "plan": plan.senaryolar(a, p) + "\n\n" + plan.yapi_metni(a),
                "ayrinti": seviyeler.rapor(kod, a, panel.rsi_seri(c),
                                           cmf(*[[r[i] for r in a] for i in (1, 2, 3, 4)]) or 0),
            }
        except Exception as ex:
            hata += 1
            if hata <= 3:
                print("Ek hesap yapilamadi", kod, type(ex).__name__, ex)
    print("Panel/plan/ayrinti: %d hisse, %d hata" % (len(sonuc), hata))
    return sonuc
