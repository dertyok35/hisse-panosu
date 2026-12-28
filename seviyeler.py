# -*- coding: utf-8 -*-
"""Fibonacci, destek/direnç, KAMA, regresyon, formasyon, uyumsuzluk, arz/talep bölgesi.
Satır biçimi: [açılış, yüksek, düşük, kapanış, hacim, ...]. Hepsi günlük veriden, kurala dayalı tahmindir."""

PENCERE = 120


def tl(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def kama(c, n=10, hizli=2, yavas=30):
    """Kaufman adaptif ortalaması."""
    cikti = [c[0]] * len(c)
    for i in range(n, len(c)):
        oynaklik = sum(abs(c[j] - c[j - 1]) for j in range(i - n + 1, i + 1))
        verim = abs(c[i] - c[i - n]) / oynaklik if oynaklik else 0
        k = (verim * (2 / (hizli + 1) - 2 / (yavas + 1)) + 2 / (yavas + 1)) ** 2
        cikti[i] = cikti[i - 1] + k * (c[i] - cikti[i - 1])
    return cikti


def regresyon(c, n=100):
    y = c[-n:]
    n = len(y)
    xo, yo = (n - 1) / 2, sum(y) / n
    sxx = sum((i - xo) ** 2 for i in range(n))
    egim = sum((i - xo) * (v - yo) for i, v in enumerate(y)) / sxx
    orta = [yo + egim * (i - xo) for i in range(n)]
    hata = sum((v - o) ** 2 for v, o in zip(y, orta))
    toplam = sum((v - yo) ** 2 for v in y)
    return {"orta": orta, "sapma": (hata / n) ** .5, "egim": egim / yo * 100,
            "r2": 1 - hata / toplam if toplam else 0}


def pivotlar(a, k=5):
    """İki yanındaki k mumdan yüksek/alçak olan dönüş noktaları."""
    tepe, dip = [], []
    for i in range(k, len(a) - k):
        if a[i][1] == max(r[1] for r in a[i - k:i + k + 1]) and (not tepe or i - tepe[-1][0] > k):
            tepe.append((i, a[i][1]))
        if a[i][2] == min(r[2] for r in a[i - k:i + k + 1]) and (not dip or i - dip[-1][0] > k):
            dip.append((i, a[i][2]))
    return tepe, dip


def fibonacci(a):
    w = a[-PENCERE:]
    it = max(range(len(w)), key=lambda i: w[i][1])
    idp = min(range(len(w)), key=lambda i: w[i][2])
    H, L = w[it][1], w[idp][2]
    yukari = idp < it
    fark = H - L
    seviye = {r: (H - r * fark if yukari else L + r * fark) for r in (.236, .382, .5, .618, .786)}
    seviye[0], seviye[1] = (H, L) if yukari else (L, H)
    hedef = [(u, L + u * fark if yukari else H - u * fark) for u in (1.272, 1.618)]
    return {"yukari": yukari, "H": H, "L": L, "seviye": seviye, "hedef": [(u, x) for u, x in hedef if x > 0]}


def bolgeler(a):
    """Order block: sert hareketten önceki son ters mum. Sonradan kırılanlar elenir."""
    w = a[-PENCERE:]
    atr = sum(r[1] - r[2] for r in w[-20:]) / 20
    talep, arz = [], []
    for i in range(len(w) - 3):
        o, h, l, c = w[i][:4]
        sonra = [r[3] for r in w[i + 1:i + 4]]
        kalan = [r[3] for r in w[i + 1:]]
        if c < o and max(sonra) > h + atr and min(kalan) >= l:
            talep.append((l, h))
        if c > o and min(sonra) < l - atr and max(kalan) <= h:
            arz.append((l, h))
    p = w[-1][3]
    alt = max((z for z in talep if z[0] <= p), key=lambda z: z[1], default=None)
    ust = min((z for z in arz if z[1] >= p), key=lambda z: z[0], default=None)
    return alt, ust


def formasyonlar(a):
    w = a[-PENCERE:]
    tepe, dip = pivotlar(w)
    p, bulunan = w[-1][3], []
    for noktalar, ad, yon in ((dip, "Çift dip", 1), (tepe, "Çift tepe", -1)):
        if len(noktalar) >= 2:
            (i1, v1), (i2, v2) = noktalar[-2:]
            ara = w[i1:i2 + 1]
            boyun = max(r[1] for r in ara) if yon == 1 else min(r[2] for r in ara)
            derinlik = abs(boyun - (v1 + v2) / 2) / boyun
            sonrasi = [r[3] for r in w[i2:]]
            bozuldu = min(sonrasi) < min(v1, v2) * .98 if yon == 1 else max(sonrasi) > max(v1, v2) * 1.02
            if abs(v1 / v2 - 1) <= .03 and i2 - i1 >= 10 and len(w) - i2 <= 30 and derinlik >= .05 and not bozuldu:
                teyit = (p - boyun) * yon > 0
                bulunan.append(f"{ad} ({'teyitli' if teyit else 'oluşuyor'}, boyun çizgisi {tl(boyun)})")
    if len(tepe) >= 2 and len(dip) >= 2 and len(w) - min(tepe[-1][0], dip[-1][0]) <= 30:
        t = tepe[-1][1] / tepe[-2][1] - 1
        d = dip[-1][1] / dip[-2][1] - 1
        if abs(t) <= .02 and d > .03:
            bulunan.append("Yükselen üçgen olabilir (düz tepe, yükselen dipler)")
        elif abs(d) <= .02 and t < -.03:
            bulunan.append("Alçalan üçgen olabilir (düz dip, alçalan tepeler)")
        elif t < -.03 and d > .03:
            bulunan.append("Sıkışan üçgen olabilir (kırılım yönü belirsiz)")
    o0, c0 = w[-2][0], w[-2][3]
    o, h, l, c = w[-1][:4]
    govde = abs(c - o)
    if c0 < o0 and c > o and c >= o0 and o <= c0:
        bulunan.append("Son mum: yutan boğa")
    elif c0 > o0 and c < o and c <= o0 and o >= c0:
        bulunan.append("Son mum: yutan ayı")
    elif govde and min(o, c) - l >= 2 * govde and h - max(o, c) <= govde:
        bulunan.append("Son mum: çekiç benzeri")
    return bulunan


def uyumsuzluk(a, rs):
    w, r = a[-PENCERE:], rs[-PENCERE:]
    tepe, dip = pivotlar(w)
    for noktalar, yon in ((dip, 1), (tepe, -1)):
        if len(noktalar) >= 2:
            (i1, v1), (i2, v2) = noktalar[-2:]
            if len(w) - i2 <= 20 and r[i1] is not None and (v2 - v1) * yon < 0 and (r[i2] - r[i1]) * yon > 0:
                return ("Pozitif uyumsuzluk: fiyat yeni dip, RSI daha yüksek dip" if yon == 1
                        else "Negatif uyumsuzluk: fiyat yeni tepe, RSI daha düşük tepe")
    return "Belirgin RSI uyumsuzluğu yok"


def uyum_metni(a, kama_son, egim, formlar):
    """Regresyon, KAMA, fiyat yapısı ve formasyonlar aynı yönü mü gösteriyor?"""
    tepe, dip = pivotlar(a[-PENCERE:])
    fiyat = 0
    if len(tepe) >= 2 and len(dip) >= 2:
        if tepe[-1][1] > tepe[-2][1] and dip[-1][1] > dip[-2][1]:
            fiyat = 1
        elif tepe[-1][1] < tepe[-2][1] and dip[-1][1] < dip[-2][1]:
            fiyat = -1
    # oluşmakta olan çift dip/tepe henüz teyitsizdir, yön sayılmaz
    teyitli = [f for f in formlar if "oluşuyor" not in f]
    yukari = sum(any(k in f for k in ("Çift dip", "Yükselen üçgen", "yutan boğa", "çekiç")) for f in teyitli)
    asagi = sum(any(k in f for k in ("Çift tepe", "Alçalan üçgen", "yutan ayı")) for f in teyitli)
    yonler = [
        ("Regresyon", (egim > 0) - (egim < 0)),
        ("KAMA", 1 if a[-1][3] > kama_son else -1),
        ("Fiyat yapısı (tepe/dip)", fiyat),
        ("Formasyon", (yukari > asagi) - (asagi > yukari)),
    ]
    art = sum(y == 1 for _, y in yonler)
    eksi = sum(y == -1 for _, y in yonler)
    if art >= 3 and not eksi:
        sonuc = "🟢 Yukarı yönde güçlü uyum"
    elif eksi >= 3 and not art:
        sonuc = "🔴 Aşağı yönde güçlü uyum"
    elif art >= 2 and not eksi:
        sonuc = "🟢 Yukarı yönde kısmi uyum"
    elif eksi >= 2 and not art:
        sonuc = "🔴 Aşağı yönde kısmi uyum"
    else:
        sonuc = "🟡 Uyum yok, net yön yok"
    ad = {1: "yukarı ▲", -1: "aşağı ▼", 0: "nötr •"}
    return f"<b>Uyum: {sonuc}</b>\n" + "\n".join(f"{n}: {ad[y]}" for n, y in yonler)


def destek_direnc(a):
    p = a[-1][3]
    tepe, dip = pivotlar(a[-PENCERE:])
    f = fibonacci(a)
    hepsi = sorted([v for _, v in tepe + dip] + list(f["seviye"].values()) + [x for _, x in f["hedef"]])

    def ayikla(liste):  # birbirine %1,5'ten yakın seviyeleri tek say
        sec = []
        for v in liste:
            if all(abs(v / s - 1) > .015 for s in sec):
                sec.append(v)
        return sec[:2]

    return ayikla([v for v in reversed(hepsi) if v < p * .995]), ayikla([v for v in hepsi if v > p * 1.005])


def rapor(kod, a, rs, cmf_deger):
    c = [r[3] for r in a]
    v = [r[4] for r in a]
    p = c[-1]
    f, reg, k = fibonacci(a), regresyon(c), kama(c)
    destek, direnc = destek_direnc(a)
    talep, arz = bolgeler(a)
    hacim_orani = v[-1] / (sum(v[-21:-1]) / 20 or 1)

    yon = 1 if p >= c[-6] else -1
    olcut = [
        ("hacim ortalamanın üstünde", sum(v[-5:]) / 5 >= 1.1 * (sum(v[-25:-5]) / 20)),
        ("para akışı aynı yönde", cmf_deger * yon > .05),
        ("KAMA aynı yönde", (p - k[-1]) * yon > 0),
        ("regresyon eğimi aynı yönde", reg["egim"] * yon > 0),
        ("RSI uçta değil", 30 < rs[-1] < 70),
    ]
    puan = sum(ok for _, ok in olcut)
    guven = "yüksek" if puan >= 4 else "orta" if puan == 3 else "düşük"

    alt, ust = reg["orta"][-1] - 2 * reg["sapma"], reg["orta"][-1] + 2 * reg["sapma"]
    konum = "kanalın üstüne taşmış" if p > ust else "kanalın altına sarkmış" if p < alt else (
        "kanalın üst yarısında" if p > reg["orta"][-1] else "kanalın alt yarısında")

    s = [f"📐 <b>{kod} — Seviyeler ve Formasyon</b>"]
    fib = " | ".join(f"%{tl(r * 100)[:-1]}: {tl(f['seviye'][r])}" for r in (.236, .382, .5, .618, .786))
    hedef = ", ".join(f"{u}: {tl(x)}" for u, x in f["hedef"]) or "-"
    s.append(f"<b>Fibonacci</b> ({'yükseliş' if f['yukari'] else 'düşüş'} hareketi {tl(f['L'])}–{tl(f['H'])})\n{fib}\n"
             f"{'Yukarı' if f['yukari'] else 'Aşağı'} uzantı hedefleri: {hedef}")
    s.append(f"<b>Destek:</b> {' / '.join(map(tl, destek)) or '-'}\n<b>Direnç:</b> {' / '.join(map(tl, direnc)) or '-'}")

    if direnc:
        r1 = direnc[0]
        sonraki = f"sıradaki seviye {tl(direnc[1])}" if len(direnc) > 1 else "üstünde bu dönemde belirgin seviye yok"
        geri = f"{tl(destek[0])} desteğine" if destek else "aşağıya"
        s.append(f"<b>{tl(r1)} direncine gelirse</b> (%{tl((r1 / p - 1) * 100)} yukarıda)\n"
                 f"• Günlük kapanış üstünde ve hacim 1,5 kat+ ise kırılım sayılır, {sonraki}.\n"
                 f"• Üstüne sarkıp altında kapanırsa satış tepkisi ve {geri} dönüş riski artar.")

    bolge = lambda z: f"{tl(z[0])} – {tl(z[1])}" if z else "belirgin bölge yok"
    s.append(f"<b>Order block</b>\nTalep (alıcı) bölgesi: {bolge(talep)}\nArz (satıcı) bölgesi: {bolge(arz)}")
    s.append(f"<b>KAMA:</b> {tl(k[-1])} — fiyat {'ÜSTÜNDE 🟢' if p > k[-1] else 'ALTINDA 🔴'}")
    s.append(f"<b>Regresyon (100 gün):</b> {'yükselen' if reg['egim'] > 0 else 'düşen'}, günde %{tl(reg['egim'])}, "
             f"R² {tl(reg['r2'])} ({'düzenli' if reg['r2'] >= .6 else 'dağınık'}); fiyat {konum} ({tl(alt)}–{tl(ust)})")
    formlar = formasyonlar(a)
    s.append("<b>Formasyon:</b> " + ("; ".join(formlar) or "belirgin formasyon yok"))
    s.append(uyum_metni(a, k[-1], reg["egim"], formlar) + "\n" + uyumsuzluk(a, rs))
    s.append(f"<b>Son 5 günlük {'yükselişin' if yon > 0 else 'düşüşün'} güvenilirliği: {guven}</b> ({puan}/5)\n"
             + "\n".join(f"{'✅' if ok else '❌'} {ad}" for ad, ok in olcut)
             + f"\nBugünkü hacim: {tl(hacim_orani)}x")
    s.append("<i>Otomatik ve kurala dayalı tahmindir, başarısı test edilmedi. Yatırım tavsiyesi değildir.</i>")
    return "\n\n".join(s)


def ciz(ax, a, bas):
    """Grafiğe KAMA, regresyon kanalı, Fibonacci ve arz/talep bölgelerini ekler."""
    c = [r[3] for r in a]
    n = len(a) - bas
    ax.plot(range(n), kama(c)[bas:], color="#db2777", linewidth=1.4, label="KAMA")
    reg = regresyon(c)
    x = range(n - len(reg["orta"]), n)
    for kat, stil in ((0, "-"), (2, "--"), (-2, "--")):
        ax.plot(x, [o + kat * reg["sapma"] for o in reg["orta"]], color="#64748b", linestyle=stil, linewidth=.8)
    for r, v in fibonacci(a)["seviye"].items():
        ax.axhline(v, color="#a16207", linestyle=":", linewidth=.7)
        ax.text(n + .5, v, f"{r * 100:.1f}".rstrip("0").rstrip("."), fontsize=7, va="center", color="#a16207")
    for z, renk in zip(bolgeler(a), ("#16a34a", "#dc2626")):
        if z:
            ax.axhspan(z[0], z[1], color=renk, alpha=.12)