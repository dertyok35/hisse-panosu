# -*- coding: utf-8 -*-
"""İşlem planı, seviye izleme, plan kontrol ve likidite radarı. Kural tabanlıdır, test edilmemiştir."""
import datetime, io, json, sys, time, threading, traceback, urllib.request

from matplotlib.figure import Figure

import panel

B = None  # bot.py modülü
# dilim: (yahoo aralığı, menzil, üst dilim, ad)
DILIM = {"15m": ("15m", "60d", "1h", "15 dk"), "1h": ("60m", "6mo", "1d", "1 saat"),
         "4h": ("60m", "2y", "1d", "4 saat"), "1d": ("1d", "2y", "1w", "Günlük"),
         "1w": ("1wk", "10y", None, "Haftalık")}


def mumlar(kod, dilim):
    """[açılış, yüksek, düşük, kapanış, hacim, zaman]"""
    aralik, menzil = DILIM[dilim][:2]
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{kod}.IS?range={menzil}&interval={aralik}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    r = json.loads(urllib.request.urlopen(req, timeout=20).read())["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    a = [[o, h, l, c, v or 0, t] for t, o, h, l, c, v in
         zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"])
         if None not in (o, h, l, c)]
    if dilim == "1d":  # Yahoo son günün mumunu boş verirse anlık fiyattan tamamla (bot ve panel ile aynı)
        ek = B.eksik_gun(r)
        if ek:
            a.append([*ek[1:], r["meta"]["regularMarketTime"]])
    if dilim == "4h":  # her günün saatlik mumlarını 4'erli birleştir
        gunler, b = {}, []
        for m in a:
            gunler.setdefault((m[5] + 10800) // 86400, []).append(m)
        for g in gunler.values():
            for i in range(0, len(g), 4):
                p = g[i:i + 4]
                b.append([p[0][0], max(x[1] for x in p), min(x[2] for x in p), p[-1][3],
                          sum(x[4] for x in p), p[0][5]])
        a = b
    if len(a) < 40:
        raise ValueError("yeterli veri yok")
    return a


def trend(a):
    t, d = B.seviyeler.pivotlar(a[-120:])
    if len(t) > 1 and len(d) > 1:
        if t[-1][1] > t[-2][1] and d[-1][1] > d[-2][1]:
            return "Yükseliş"
        if t[-1][1] < t[-2][1] and d[-1][1] < d[-2][1]:
            return "Düşüş"
    return "Kararsız"


def bosluklar(a):
    """Fiyatın henüz geri dönmediği son 2 yükseliş boşluğu (FVG)."""
    sonuc, en_dusuk = [], a[-1][2]
    for i in range(len(a) - 2, 1, -1):
        alt, ust = a[i - 2][1], a[i][2]
        if ust > alt and en_dusuk > ust:
            sonuc.append((alt, ust))
            if len(sonuc) == 2:
                break
        en_dusuk = min(en_dusuk, a[i][2])
    return sonuc


def supurme(a):
    """Son mum eski tepe/dibi iğneyle geçip geri döndü mü?"""
    tepe, dip = B.seviyeler.pivotlar(a[-121:-1])
    s, once = a[-1], a[-2][3]
    for _, x in reversed(tepe[-5:]):
        if once < x < s[1] and s[3] < x:
            return f"{B.sayi(x)} üstü süpürüldü, altında kaldı (satış baskısı)"
    for _, x in reversed(dip[-5:]):
        if once > x > s[2] and s[3] > x:
            return f"{B.sayi(x)} altı süpürüldü, üstüne döndü (alıcı tepkisi)"
    return None


def plan_yap(kod, dilim):
    a = mumlar(kod, dilim)
    fiyat = a[-1][3]
    atr = sum(m[1] - m[2] for m in a[-14:]) / 14
    tepe, dip = B.seviyeler.pivotlar(a[-120:])
    destek = max((v for _, v in dip if v < fiyat), default=min(m[2] for m in a[-30:]))
    giris = [destek, destek + .4 * atr]
    stop = min(destek - .3 * atr, giris[1] - atr)  # girişten en az 1 ATR
    taban = max(fiyat, giris[1]) * 1.005
    direncler = B.seviyeler.destek_direnc(a)[1]  # aradaki gerçek dirençler atlanmaz
    hedef = []
    for v in sorted([x for _, x in tepe] + direncler):
        if v > taban and (not hedef or v - hedef[-1] > .5 * atr):
            hedef.append(v)
    hedef = hedef[:3] or [taban + (giris[1] - stop)]
    ust = DILIM[dilim][2]
    try:
        ust_trend = trend(mumlar(kod, ust)) if ust else "-"
    except Exception:
        ust_trend = "-"
    return a, {"kod": kod, "dilim": dilim, "giris": giris, "stop": stop, "hedef": hedef,
               "zaman": time.time(), "trend": trend(a), "ust_trend": ust_trend}


def tarih(t, saatli=True):
    d = datetime.datetime.fromtimestamp(t, B.TR)
    return d.strftime("%d.%m.%Y %H:%M" if saatli else "%d.%m.%Y")


def sonraki_kontrol(dilim):
    if dilim not in ("1d", "1w"):
        return f"seans içinde her {DILIM[dilim][3]} mumu kapanınca"
    g = datetime.datetime.now(B.TR)
    if g.weekday() > 4 or g.hour >= 18:
        g += datetime.timedelta(days=1)
    while g.weekday() > 4:
        g += datetime.timedelta(days=1)
    if dilim == "1w":
        g += datetime.timedelta(days=4 - g.weekday())
    return f"{g:%d.%m.%Y} seans kapanışı, 18:10 sonrası (resmi tatil hariç)"


def senaryolar(a, p):
    s = B.sayi
    fiyat = a[-1][3]
    alt, ust = p["giris"]
    destek, direnc = B.seviyeler.destek_direnc(a)
    kapanis = {"15m": "15 dakikalık", "1h": "saatlik", "4h": "4 saatlik", "1d": "günlük", "1w": "haftalık"}[p["dilim"]]
    yuzde = lambda x, baz: B.yuzde((x / baz - 1) * 100)
    b = []
    if fiyat > ust:
        yer = f"Fiyat bölgenin %{s((fiyat / ust - 1) * 100, 1)} üstünde: şu an alım yok, beklenir."
    elif fiyat >= alt:
        yer = "Fiyat alım bölgesinin içinde: onay kapanışı beklenir."
    else:
        yer = "Fiyat bölgenin altında: bölge geri alınmadan alım yok."
    b.append(f"<b>Alım bölgesi: {s(alt)} – {s(ust)}</b>\n{yer}")

    if fiyat > ust and destek and direnc:
        kazanc, risk = direnc[0] / fiyat - 1, 1 - destek[0] / fiyat
        oran = kazanc / (risk or 1e-9)
        karar = ("kovalamaya değmez" if oran < 1.5 else
                 "oran uygun görünüyor, yine de onaylı plan değildir")
        b.append(f"<b>Şimdi alınırsa:</b> {s(direnc[0])} direncine +%{s(kazanc * 100)}, "
                 f"{s(destek[0])} desteğine -%{s(risk * 100)} → risk/kazanç 1 / {s(oran, 1)}: {karar}.")

    if direnc and direnc[0] > ust:
        r = direnc[0]
        ileri = sorted({x for x in direnc[1:2] + p["hedef"] if x > r * 1.005})[:2]
        sonra = ("sıradaki seviyeler " + " sonra ".join(f"{s(x)} ({yuzde(x, fiyat)})" for x in ileri)) if ileri else "üstünde yakın seviye yok"
        b.append(f"<b>1) Yukarı: {s(r)} direnci</b>\n"
                 f"✅ Üstünde {kapanis} kapanış + hacim 1,5 kat: kırılım, {sonra}. Yeni plan alın.\n"
                 f"❌ Geçemez ya da üstünden geri dönerse: geri çekilme beklenir.")
    if destek and destek[0] > ust:
        d = destek[0]
        b.append(f"<b>2) Ara destek: {s(d)}</b> ({yuzde(d, fiyat)})\n"
                 f"✅ Tutunursa: yükseliş denemesi sürebilir.\n"
                 f"❌ Altında kapanırsa: {s(ust)} – {s(alt)} bölgesine sarkma beklenir.")
    orta_hedef = " / ".join(f"{s(h)} ({yuzde(h, ust)})" for h in p["hedef"])
    alt_tepe, alt_dip = B.seviyeler.pivotlar(a[-250:])
    sonraki = max((v for _, v in alt_dip if v < p["stop"] * .985), default=None)
    b.append(f"<b>3) Alım bölgesine gelirse</b>\n"
             f"✅ Tutunup {s(ust)} üstünde {kapanis} kapanış: alım onayı.\n"
             f"   Zarar kes {s(p['stop'])} ({yuzde(p['stop'], ust)})\n   Hedefler: {orta_hedef}\n"
             f"   1. hedefte bir kısmını satıp zarar kesi alış fiyatına çekmek riski azaltır.\n"
             f"❌ {s(p['stop'])} altında kapanış: plan iptal, ekleme yapılmaz. "
             + (f"Sıradaki destek {s(sonraki)}." if sonraki else "Altında yakın destek görünmüyor."))
    oran = (p["hedef"][0] - ust) / max(ust - p["stop"], 1e-9)
    b.append(f"<b>Onay girişinden ({s(ust)}) risk/kazanç: 1 / {s(oran, 1)}</b>"
             + (" ⚠️ zayıf, bu planla girmeye değmez" if oran < 1.5 else ""))
    return "\n\n".join(b)


def zaman_bilgisi(a, p):
    gunluk = p["dilim"] in ("1d", "1w")
    return (f"🕒 Plan: {tarih(p['zaman'])}\nSon veri mumu: {tarih(a[-1][5], not gunluk)}\n"
            f"Sonraki kontrol: {sonraki_kontrol(p['dilim'])}\n"
            f"İzleme açarsanız 7 gün sürer. Seviyeye ne zaman gelineceği bilinemez.")


def yapi_metni(a):
    s = B.sayi
    reg = B.seviyeler.regresyon([m[3] for m in a])
    orta, sapma = reg["orta"][-1], reg["sapma"]
    fiyat = a[-1][3]
    konum = "üstünde" if fiyat > orta + 2 * sapma else "altında" if fiyat < orta - 2 * sapma else (
        "içinde, üst yarıda" if fiyat > orta else "içinde, alt yarıda")
    bos = " / ".join(f"{s(x)} – {s(y)}" for x, y in bosluklar(a)) or "yok"
    form = "; ".join(B.seviyeler.formasyonlar(a)) or "belirgin formasyon yok"
    return (f"<b>Regresyon (100 mum):</b> {'yükselen' if reg['egim'] > 0 else 'düşen'} "
            f"({s(orta - 2 * sapma)} – {s(orta + 2 * sapma)}), fiyat kanalın {konum}\n"
            f"<b>Formasyon:</b> {form}\n<b>Doldurulmamış yükseliş boşluğu:</b> {bos}")


def ozet(a, p):
    """Üç maddelik sade özet: şimdi, yukarı, aşağı."""
    s = B.sayi
    fiyat = a[-1][3]
    alt, ust = p["giris"]
    destek, direnc = B.seviyeler.destek_direnc(a)
    if fiyat > ust:
        simdi = f"Acele yok. Alım bölgesi {s(alt)} – {s(ust)}."
        if destek and direnc:
            k, r = direnc[0] / fiyat - 1, 1 - destek[0] / fiyat
            simdi += f" Buradan alınırsa kazanç payı %{s(k * 100, 1)}, risk %{s(r * 100, 1)}."
    elif fiyat >= alt:
        simdi = f"Alım bölgesinde. {s(ust)} üstünde kapanış beklenir."
    else:
        simdi = f"Zayıf. {s(alt)} – {s(ust)} geri alınmadan alım yok."
    satir = [f"• <b>Şimdi:</b> {simdi}"]
    if direnc:
        satir.append(f"• <b>Yukarı:</b> {s(direnc[0])} üstünde güçlü hacimle kapanırsa yeniden bakılır.")
    if fiyat > ust and destek and destek[0] > ust:
        satir.append(f"• <b>Aşağı:</b> {s(destek[0])} altında kapanırsa zayıflar, {s(alt)} – {s(ust)} beklenir.")
    else:
        satir.append(f"• <b>Aşağı:</b> {s(p['stop'])} altında kapanırsa plan iptal.")
    return "\n".join(satir)


def kisa_metin(a, p):
    return (f"🎯 <b>{p['kod']} — {DILIM[p['dilim']][3]}</b> | {B.sayi(a[-1][3])} TL\n\n{ozet(a, p)}\n\n"
            f"🕒 Sonraki kontrol: {sonraki_kontrol(p['dilim'])}\n<i>Yatırım tavsiyesi değildir.</i>")


def metin(a, p):
    s = B.sayi
    orta = sum(p["giris"]) / 2
    oran = (p["hedef"][0] - orta) / ((orta - p["stop"]) or 1e-9)
    satir = [f"🎯 <b>{p['kod']} — {DILIM[p['dilim']][3]} işlem planı</b>\n"
             f"Fiyat: {s(a[-1][3])} TL | Trend: {p['trend']} | Üst dilim: {p['ust_trend']}",
             senaryolar(a, p),
             yapi_metni(a),
             f"Risk/kazanç (bölgeden 1. hedefe): 1 / {s(oran, 1)}"]
    if "Düşüş" in (p["trend"], p["ust_trend"]):
        satir.append("❗ Düşüş trendine karşı alım riskli.")
    if sv := supurme(a):
        satir.append("📡 " + sv)
    satir.append(zaman_bilgisi(a, p))
    satir.append("💡 Ana karar için günlük, büyük yön için haftalık grafiğe bakın. 4 saat ve 1 saat yalnızca "
                 "giriş anını seçmek içindir; 15 dakikayı gecikmeli veriyle kullanmayın.")
    satir.append("<i>Kural tabanlı, test edilmedi, veri gecikmeli olabilir. Yatırım tavsiyesi değildir.</i>")
    return "\n\n".join(satir)


def grafik(a, p):
    w = a[-120:]
    fig = Figure(figsize=(10, 6), dpi=120)
    ax = fig.subplots()
    for i, (o, h, l, c, *_) in enumerate(w):
        renk = "#16a34a" if c >= o else "#dc2626"
        ax.vlines(i, l, h, color=renk, linewidth=.8)
        ax.bar(i, abs(c - o) or h * .001, bottom=min(o, c), width=.7, color=renk)
    gorunen = min(min(m[2] for m in w), p["stop"])
    for alt, ust in [z for z in bosluklar(a) if z[1] > gorunen]:
        ax.axhspan(alt, ust, color="gray", alpha=.25)
        ax.text(len(w) - 1, ust, f"Boşluk {B.sayi(alt)}–{B.sayi(ust)}", ha="right", va="bottom", fontsize=8)
    reg = B.seviyeler.regresyon([m[3] for m in a])
    x = range(len(w) - len(reg["orta"]), len(w))
    for kat, stil in ((0, "-"), (2, "--"), (-2, "--")):
        ax.plot(x, [o + kat * reg["sapma"] for o in reg["orta"]], color="#7c3aed", linestyle=stil,
                linewidth=1, label="Regresyon kanalı" if kat == 0 else None)
    for liste, renk, ad in zip(B.seviyeler.destek_direnc(a), ("#0f766e", "#ea580c"), ("Destek", "Direnç")):
        if liste:
            ax.axhline(liste[0], color=renk, linewidth=1, label=f"{ad} {B.sayi(liste[0])}")
    ax.plot([], [], " ", label="; ".join(B.seviyeler.formasyonlar(a)) or "Formasyon yok")
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.06), ncol=4, fontsize=8)
    ax.axhspan(*p["giris"], color="#16a34a", alpha=.2)
    cizgi = [(p["stop"], "Zarar kes", "#dc2626")]
    cizgi += [(h, f"Hedef {n}", "#2563eb") for n, h in enumerate(p["hedef"], 1)]
    for y, ad, renk in cizgi:
        ax.axhline(y, color=renk, linestyle="--", linewidth=1)
        ax.text(0, y, f"{ad} {B.sayi(y)}", color=renk, va="bottom", fontsize=8)
    alt = min(min(m[2] for m in w), p["stop"])
    ust = max(max(m[1] for m in w), *p["hedef"])
    ax.set_ylim(alt - (ust - alt) * .03, ust + (ust - alt) * .05)
    ax.set_title(f"{p['kod']} | {DILIM[p['dilim']][3]}", fontweight="bold")
    ax.grid(alpha=.25)
    fig.tight_layout()
    b = io.BytesIO()
    fig.savefig(b, format="png")
    b.seek(0)
    return b


def dugmeler(kod, dilim):
    kb = B.types.InlineKeyboardMarkup(row_width=5)
    kb.add(*[B._dugme(("• " if d == dilim else "") + v[3], f"p|a|{kod}|{d}") for d, v in DILIM.items()])
    kb.row(B._dugme("🚦 Panel (günlük)", f"pn|{kod}"), B._dugme("🔍 Ayrıntılar", f"p|d|{kod}|{dilim}"))
    kb.row(B._dugme("👁 Seviyeleri izle", f"p|i|{kod}|{dilim}"), B._dugme("📍 Plan kontrol", f"p|k|{kod}|{dilim}"))
    kb.row(B._dugme("🗑 İzlemeyi bırak", f"p|b|{kod}|{dilim}"))
    return kb


def guncelle(uid, alan, anahtar, deger):
    """Kullanıcı dosyasında tek kaydı değiştirir (None: siler)."""
    with B._kilit:
        v = B.veri_yukle()
        d = B.kullanici(v, uid).setdefault(alan, {})
        if deger is None:
            d.pop(anahtar, None)
        else:
            d[anahtar] = deger
        B.veri_kaydet(v)


def kayit(uid, alan):
    with B._kilit:
        return dict(B.kullanici(B.veri_yukle(), uid).get(alan) or {})


def plan_gonder(chat_id, uid, kod, dilim):
    try:
        a, p = plan_yap(kod, dilim)
        guncelle(uid, "planlar", f"{kod}:{dilim}", p)
        B.bot.send_photo(chat_id, grafik(a, p))
        ek = panel.portfoy_metni(uid, kod, p, a[-1][3])
        B.bot.send_message(chat_id, kisa_metin(a, p) + ("\n" + ek if ek else ""), reply_markup=dugmeler(kod, dilim))
    except Exception as ex:
        B.hata_yaz(chat_id, kod, ex)


def kontrol_metni(p, maliyet=None):
    a = mumlar(p["kod"], p["dilim"])
    fiyat = a[-1][3]
    sonra = [m for m in a if m[5] > p["zaman"]]
    geldi = fiyat <= p["giris"][1] or any(m[2] <= p["giris"][1] for m in sonra)
    if fiyat < p["stop"]:
        durum = "Zarar kes seviyesinin altında: plan geçersiz."
    elif geldi:
        durum = "Fiyat alım bölgesine geldi."
    elif fiyat >= p["hedef"][0]:
        durum = "Alım bölgesine gelmeden 1. hedefe ulaştı: plan kaçtı."
    else:
        durum = "Alım bölgesi bekleniyor."
    bas = f"📍 <b>{p['kod']}</b> {DILIM[p['dilim']][3]}: {B.sayi(fiyat)} TL\n<b>{durum}</b>"
    if maliyet:
        ort = float(maliyet["ort"])
        bas += f"\nElinizde var: ort. {B.sayi(ort)} TL, {B.yuzde((fiyat / ort - 1) * 100)}"
    return "\n\n".join([bas, ozet(a, p), f"🕒 Sonraki kontrol: {sonraki_kontrol(p['dilim'])}"])


def izleme_tara():
    with B._kilit:
        kullanicilar = list(B.veri_yukle().get("kullanicilar", {}))
    for uid in kullanicilar:
        for anahtar, p in kayit(uid, "izleme").items():
            try:
                fiyat = mumlar(p["kod"], p["dilim"])[-1][3]
                once = list(p["bildirilen"])
                olay, bitti = [], False
                if fiyat < p["stop"]:
                    olay, bitti = [("stop", "zarar kes altında (mum kapanışını kontrol edin)")], True
                else:
                    if fiyat <= p["giris"][1]:
                        olay.append(("bolge", "alım bölgesinde"))
                    if "bolge" in once:
                        olay += [(f"h{n}", f"{n}. hedefe ulaştı")
                                 for n, h in enumerate(p["hedef"], 1) if fiyat >= h]
                        bitti = fiyat >= p["hedef"][-1]
                    elif fiyat >= p["hedef"][0]:
                        olay, bitti = [("kacti", "alım bölgesine gelmeden hedefe ulaştı: plan kaçtı. /plan ile yenileyin")], True
                for ad, yazi in olay:
                    if ad not in once:
                        B.bot.send_message(int(uid), f"🔔 <b>{p['kod']}</b> {B.sayi(fiyat)} TL, {yazi}")
                        p["bildirilen"].append(ad)
                if anahtar not in kayit(uid, "izleme"):  # bu arada kullanıcı bırakmış
                    continue
                if bitti or time.time() - p["basla"] > 7 * 86400:
                    guncelle(uid, "izleme", anahtar, None)
                elif p["bildirilen"] != once:
                    guncelle(uid, "izleme", anahtar, p)
            except Exception:
                traceback.print_exc()


def dongu():
    while True:
        time.sleep(120)
        try:
            izleme_tara()
        except Exception:
            traceback.print_exc()


PIYASA_MIN_TL = 5  # mn TL; çok sığ hisseler listeyi bozmasın
PIYASA = {"yuk": ("📈 Günün en çok yükselenleri", "gun_y", True),
          "dus": ("📉 Günün en çok düşenleri", "gun_y", False),
          "gir": ("💰 Para girişi en güçlü", "cmf", True),
          "cik": ("💸 Para çıkışı en güçlü", "cmf", False)}


def piyasa_metni(tur):
    baslik, alan, buyukten = PIYASA[tur]
    kayitlar, kaynak = B.tarama_verisi()
    if not kayitlar:
        return "Veri hazırlanıyor, birkaç dakika sonra tekrar deneyin."
    gun = max(k["tarih"] for k in kayitlar)
    uygun = [k for k in kayitlar if k["tarih"] == gun and k["lik_mn"] >= PIYASA_MIN_TL
             and (k[alan] > 0 if buyukten else k[alan] < 0)]
    satir = [f"<b>{baslik}</b>\n<i>Veri günü {'.'.join(reversed(gun.split('-')))} · {kaynak}</i>", ""]
    for n, k in enumerate(sorted(uygun, key=lambda x: x[alan], reverse=buyukten)[:10], 1):
        satir.append(f"{n}. <b>{k['kod']}</b> {B.sayi(k['fiyat'])} {B.yuzde(k['gun_y'])} | "
                     f"CMF {B.sayi(k['cmf'])} | {B.sayi(k['lik_mn'], 0)}M ₺")
    not_ = f"\nGünlük ortalama işlemi {PIYASA_MIN_TL} mn ₺ altındakiler hariç."
    if alan == "cmf":
        not_ += " Para akışı son 20 günün CMF tahminidir, gerçek para giriş tutarı değildir."
    return "\n".join(satir) + f"\n<i>{not_.strip()}</i>"


def piyasa_dugmeleri():
    kb = B.types.InlineKeyboardMarkup(row_width=2)
    kb.add(*[B._dugme(v[0], f"pz|{t}") for t, v in PIYASA.items()])
    return kb


def baslat():
    threading.Thread(target=dongu, daemon=True).start()


def kur(modul):
    global B
    B = modul
    bot = B.bot
    panel.kur(B, sys.modules[__name__])

    # /tarama sonucunun altına buton ekle
    eski_dugmeler = B.tarama_dugmeleri

    def dugmeli(*a, **k):
        kb = eski_dugmeler(*a, **k)
        kb.row(B._dugme("📊 Günün liderleri", "pz|menu"))
        return kb

    B.tarama_dugmeleri = dugmeli

    @bot.message_handler(commands=["piyasa"])
    def piyasa_komutu(m):
        if not B.izinli_mi(m.from_user.id):
            return
        bot.reply_to(m, "📊 <b>Günün liderleri</b>", reply_markup=piyasa_dugmeleri())

    @bot.callback_query_handler(func=lambda c: c.data.startswith("pz|"))
    def piyasa_dugme(c):
        if B.IZINLI and c.from_user.id not in B.IZINLI:
            return bot.answer_callback_query(c.id, "Bu bot özeldir.")
        bot.answer_callback_query(c.id)
        tur = c.data[3:]
        metin_ = piyasa_metni(tur) if tur in PIYASA else "📊 <b>Günün liderleri</b>"
        bot.send_message(c.message.chat.id, metin_, reply_markup=piyasa_dugmeleri())

    @bot.message_handler(commands=["plan"])
    def plan_komutu(m):
        if not B.izinli_mi(m.from_user.id):
            return
        x = m.text.split()
        kod = B.kod_temizle(x[1]) if len(x) in (2, 3) else None
        dilim = x[2].lower() if len(x) == 3 else "1d"
        if not kod or dilim not in DILIM:
            return bot.reply_to(m, "Örnek: /plan THYAO  veya  /plan THYAO 4h  (15m, 1h, 4h, 1d, 1w)")
        plan_gonder(m.chat.id, m.from_user.id, kod, dilim)

    @bot.message_handler(commands=["radar"])
    def radar_komutu(m):
        if not B.izinli_mi(m.from_user.id):
            return
        with B._kilit:
            k = B.kullanici(B.veri_yukle(), m.from_user.id)
        kodlar = list(dict.fromkeys(k["liste"] + list(k["portfoy"])))
        if not kodlar:
            return bot.reply_to(m, "Takip listen ve portföyün boş.")
        bulunan, hata = [], 0
        for kod in kodlar:
            try:
                if s := supurme(B.gunluk_satirlar(kod)):
                    bulunan.append(f"<b>{kod}</b>: {s}")
            except Exception:
                hata += 1
        sonuc = "\n".join(bulunan) or "Süpürme sinyali yok."
        if hata:
            sonuc += f"\n{hata} hissede veri alınamadı."
        bot.reply_to(m, "📡 <b>Günlük radar</b>\n" + sonuc)

    @bot.message_handler(func=lambda m: bool(m.text) and not m.text.startswith("/"))
    def kod_yazildi(m):
        """THYAO -> grafik ve özet; THYAO 4h -> işlem planı. Listede olması gerekmez."""
        if not B.izinli_mi(m.from_user.id):
            return
        x = m.text.split()
        kod = B.kod_temizle(x[0]) if len(x) in (1, 2) else None
        dilim = x[1].lower() if len(x) == 2 else None
        if not kod or (dilim and dilim not in DILIM) or (not dilim and kod not in B.evren_yukle()):
            return bot.reply_to(m, "Hisse kodu yazın: THYAO  veya  THYAO 4h")
        if dilim:
            plan_gonder(m.chat.id, m.from_user.id, kod, dilim)
        else:
            B.analiz_gonder(m.chat.id, kod)

    @bot.callback_query_handler(func=lambda c: c.data.startswith("p|"))
    def plan_dugme(c):
        if B.IZINLI and c.from_user.id not in B.IZINLI:
            return bot.answer_callback_query(c.id, "Bu bot özeldir.")
        try:
            _, islem, kod, dilim = c.data.split("|")
            if B.kod_temizle(kod) != kod or dilim not in DILIM:
                return bot.answer_callback_query(c.id)
            bot.answer_callback_query(c.id)
            uid, chat, anahtar = c.from_user.id, c.message.chat.id, f"{kod}:{dilim}"
            if islem == "a":
                return plan_gonder(chat, uid, kod, dilim)
            if islem == "b":
                guncelle(uid, "izleme", anahtar, None)
                return bot.send_message(chat, f"{kod} izlemesi durduruldu.")
            p = kayit(uid, "planlar").get(anahtar)
            if not p:
                return bot.send_message(chat, f"Önce yeni plan alın: /plan {kod} {dilim}")
            if islem == "d":
                bot.send_message(chat, metin(mumlar(kod, dilim), p))
            elif islem == "k":
                bot.send_message(chat, kontrol_metni(p, kayit(uid, "portfoy").get(kod)))
            elif islem == "i":
                guncelle(uid, "izleme", anahtar, dict(p, bildirilen=[], basla=time.time()))
                bot.send_message(chat, f"👁 {kod} ({DILIM[dilim][3]}) 7 gün izlenecek.")
        except Exception as ex:
            B.hata_yaz(c.message.chat.id, "Plan", ex)