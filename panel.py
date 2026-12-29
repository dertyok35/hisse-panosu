# -*- coding: utf-8 -*-
"""GİR/HAZIRLAN/BEKLE paneli, tarama modelleri, sonuç kaydı ve maliyete göre plan. Test edilmemiş kurallardır."""
import json, os, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor

B = P = None  # bot.py ve plan.py
_tarama_kilidi = threading.Lock()
_son = {"zaman": 0, "veri": None}


def ema(x, n):
    y, k = [x[0]], 2 / (n + 1)
    for v in x[1:]:
        y.append(y[-1] + k * (v - y[-1]))
    return y


def rsi_seri(c, n=14):
    art = eks = 0.0
    y = [50.0] * len(c)
    for i in range(1, len(c)):
        d = c[i] - c[i - 1]
        w = min(i, n)
        art += (max(d, 0) - art) / w
        eks += (max(-d, 0) - eks) / w
        y[i] = 100 * art / (art + eks) if art + eks else 50.0
    return y


def adx(h, l, c, n=14):
    tr = arti = eksi = sonuc = 0.0
    for i in range(1, len(c)):
        yuk, asa = h[i] - h[i - 1], l[i - 1] - l[i]
        g = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
        tr += (g - tr) / n
        arti += ((yuk if yuk > asa and yuk > 0 else 0) - arti) / n
        eksi += ((asa if asa > yuk and asa > 0 else 0) - eksi) / n
        dx = 100 * abs(arti - eksi) / (arti + eksi) if arti + eksi else 0
        sonuc += (dx - sonuc) / n
    return sonuc


def sar(h, l, adim=.02, tavan=.2):
    yukari, s, uc, hiz = True, l[0], h[0], adim
    for i in range(1, len(h)):
        s += hiz * (uc - s)
        if yukari:
            s = min(s, l[i - 1], l[max(i - 2, 0)])
            if l[i] < s:
                yukari, s, uc, hiz = False, uc, l[i], adim
            elif h[i] > uc:
                uc, hiz = h[i], min(hiz + adim, tavan)
        else:
            s = max(s, h[i - 1], h[max(i - 2, 0)])
            if h[i] > s:
                yukari, s, uc, hiz = True, uc, h[i], adim
            elif l[i] < uc:
                uc, hiz = l[i], min(hiz + adim, tavan)
    return s


def wma(x, n):
    return sum(v * i for i, v in enumerate(x[-n:], 1)) / (n * (n + 1) / 2)


def hull9(c):
    ara = [2 * wma(c[:i], 4) - wma(c[:i], 9) for i in range(len(c) - 2, len(c) + 1)]
    return wma(ara, 3)


def olcumler(a):
    o, h, l, c, v = ([r[i] for r in a] for i in range(5))
    r14 = rsi_seri(c)
    stok = []
    for i in range(len(c) - 20, len(c)):
        p = r14[i - 13:i + 1]
        stok.append(100 * (r14[i] - min(p)) / ((max(p) - min(p)) or 1))
    k = [sum(stok[i - 2:i + 1]) / 3 for i in range(2, len(stok))]
    macd = [x - y for x, y in zip(ema(c, 12), ema(c, 26))]
    ay = a[-1][5][:7]
    onceki_ay = [r[5][:7] for r in a if r[5][:7] < ay]
    ayl = [r for r in a if onceki_ay and r[5][:7] == onceki_ay[-1]] or a[-22:]
    return dict(
        ac=o[-1], f=c[-1], hacim=v[-1], rel=v[-1] / ((sum(v[-11:-1]) / 10) or 1),
        e20=ema(c, 20)[-1], e50=ema(c, 50)[-1], e100=ema(c, 100)[-1], e200=ema(c, 200)[-1],
        rsi=r14[-1], rsi7=rsi_seri(c, 7)[-1], sk=k[-1], sd=sum(k[-3:]) / 3,
        macd=macd[-1], sinyal=ema(macd, 9)[-1], adx=adx(h, l, c), sar=sar(h, l), hull=hull9(c),
        kijun=(max(h[-26:]) + min(l[-26:])) / 2, cmf=B.cmf(h, l, c, v) or 0,
        atr=sum(x - y for x, y in zip(h[-14:], l[-14:])) / 14,
        pivot=(max(r[1] for r in ayl) + min(r[2] for r in ayl) + ayl[-1][3]) / 3,
        egim=B.seviyeler.regresyon(c)["egim"])


KOSULLAR = {
    "mom": [("Fiyat > Hull 9", lambda m: m["f"] > m["hull"]), ("SAR < fiyat", lambda m: m["sar"] < m["f"]),
            ("Ichimoku taban < fiyat", lambda m: m["kijun"] < m["f"]), ("CMF > 0", lambda m: m["cmf"] > 0),
            ("RSI 45-70", lambda m: 45 <= m["rsi"] <= 70), ("Hacim > 10 gün ort.", lambda m: m["rel"] > 1),
            ("ADX > 20", lambda m: m["adx"] > 20), ("EMA20 > EMA50", lambda m: m["e20"] > m["e50"])],
    "den": [("Fiyat > açılış", lambda m: m["f"] > m["ac"]), ("Hacim 1-50 milyon", lambda m: 1e6 <= m["hacim"] <= 50e6),
            ("RSI 45-65", lambda m: 45 <= m["rsi"] <= 65), ("RSI7 en çok 70", lambda m: m["rsi7"] <= 70),
            ("SAR < fiyat", lambda m: m["sar"] < m["f"]), ("CMF -0,2 ile 0,3", lambda m: -.2 <= m["cmf"] <= .3),
            ("Hull 9 < fiyat", lambda m: m["hull"] < m["f"]), ("Stokastik K > D", lambda m: m["sk"] > m["sd"]),
            ("Pivot < fiyat", lambda m: m["pivot"] < m["f"]), ("Ichimoku taban < fiyat", lambda m: m["kijun"] < m["f"]),
            ("Göreceli hacim > 0,72", lambda m: m["rel"] > .72)],
}
ADLAR = {"mom": "🚀 Momentum", "den": "⚖️ Dengeli"}
MODELLER = {t: (ADLAR[t], lambda m, t=t: all(f(m) for _, f in KOSULLAR[t])) for t in KOSULLAR}

# Panel kararı listeleri: koşul olcumler ile değil, tara() içinde karar() ile belirlenir
PANEL_LISTE = {"gir": ("🟢 Panel: GİR", "GİR"), "haz": ("🟡 Panel: HAZIRLAN", "HAZIRLAN")}
MODELLER.update({t: (ad, lambda m: False) for t, (ad, _) in PANEL_LISTE.items()})


def neden_metni(kod):
    a = B.gunluk_satirlar(kod)
    if len(a) < 100:
        raise ValueError("en az 100 günlük veri gerekir")
    m, s = olcumler(a), B.sayi
    satir = [f"🔎 <b>{kod}</b> tarama koşulları"]
    for t, liste in KOSULLAR.items():
        sonuc = [(ad, f(m)) for ad, f in liste]
        satir.append(f"\n<b>{ADLAR[t]}</b> ({sum(ok for _, ok in sonuc)}/{len(sonuc)})")
        satir += [f"{'✅' if ok else '❌'} {ad}" for ad, ok in sonuc]
    satir.append(f"\nRSI {s(m['rsi'], 0)} | ADX {s(m['adx'], 0)} | CMF {s(m['cmf'])} | "
                 f"EMA20 {s(m['e20'])} | EMA50 {s(m['e50'])}")
    return "\n".join(satir)


# ------------------------------------------------------------ panel
def karar(a):
    m = olcumler(a)
    f = m["f"]
    destek, direnc = B.seviyeler.destek_direnc(a)
    stop = min(destek[0] - .3 * m["atr"], f - m["atr"]) if destek else 0  # en az 1 ATR
    oran = (direnc[0] - f) / max(f - stop, 1e-9) if destek and direnc else 0
    yon = [f > m["e20"], f > m["e50"], f > m["e200"], f > m["e100"], m["e20"] > m["e50"],
           m["egim"] > 0, m["macd"] > m["sinyal"]]
    konum = [f - m["e20"] <= 1.5 * m["atr"], m["rsi"] < 70, oran >= 1.5, bool(destek), f > m["kijun"], m["sk"] < 80]
    itki = [m["rel"] > 1, m["cmf"] > 0, m["adx"] > 20, m["rsi"] > 50, m["sar"] < f, m["hull"] < f, f > m["ac"]]
    onay = {"Yön": (sum(yon) >= 5, sum(yon), 7), "Konum": (sum(konum) >= 5 and oran >= 1.5, sum(konum), 6),
            "İtki": (sum(itki) >= 5, sum(itki), 7)}
    n = sum(x[0] for x in onay.values())
    sonuc = "🟢 GİR" if n == 3 else "🟡 HAZIRLAN" if n == 2 else "🔴 BEKLE"
    return sonuc, onay, oran, direnc, destek


def panel_metni(uid, kod):
    a = B.gunluk_satirlar(kod)
    if len(a) < 100:
        raise ValueError("Panel için en az 100 günlük veri gerekir")
    sonuc, onay, oran, direnc, destek = karar(a)
    _, p = P.plan_yap(kod, "1d")
    s, f = B.sayi, a[-1][3]
    soz = {"Yön": ("yukarı", "net değil"), "Konum": ("uygun", "uygun değil"), "İtki": ("güçlü", "zayıf")}
    satir = [f"🚦 <b>{kod}: {sonuc}</b>  |  {s(f)} TL", ""]
    satir += [f"{'✅' if ok else '❌'} <b>{ad}:</b> {soz[ad][0 if ok else 1]} ({say}/{top})"
              for ad, (ok, say, top) in onay.items()]
    if direnc and destek:
        satir.append(f"\nYakın direnç {s(direnc[0])}, destek {s(destek[0])}, risk/kazanç 1 / {s(oran, 1)}")
    if sonuc.endswith("GİR"):
        atr = sum(r[1] - r[2] for r in a[-14:]) / 14
        stop = min(destek[0] - .3 * atr, f - atr)
        satir.append(f"Zarar kes: {s(stop)} altında kapanış\nHedefler: {' / '.join(map(s, direnc))}")
    else:
        satir.append(f"Geri çekilme planı: alım {s(p['giris'][0])} – {s(p['giris'][1])}, zarar kes {s(p['stop'])}")
    satir.append(portfoy_metni(uid, kod, p, f))
    satir.append(f"\nVeri günü: {'.'.join(reversed(a[-1][5].split('-')))}\n<i>Kurallar test edilmedi, yatırım tavsiyesi değildir.</i>")
    return "\n".join(x for x in satir if x)


def portfoy_metni(uid, kod, p, fiyat):
    """Portföyde varsa seviyelerin maliyete göre TL karşılığı."""
    kayit = P.kayit(uid, "portfoy").get(kod)
    if not kayit:
        return ""
    adet, ort, s = float(kayit["adet"]), float(kayit["ort"]), B.sayi
    kz = lambda x: f"{'+' if x >= ort else '-'}{s(abs(x - ort) * adet, 0)} TL ({B.yuzde((x / ort - 1) * 100)})"
    satir = [f"\n💼 <b>Sizin planınız</b> ({s(adet, 0)} adet, maliyet {s(ort)})", f"Şu an: {kz(fiyat)}"]
    if fiyat < p["stop"]:
        satir.append(f"Fiyat zarar kes seviyesinin ({s(p['stop'])}) altında: plan bozulmuş, ekleme yapılmaz.")
    else:
        satir.append(f"{s(p['stop'])} altında kapanışta çıkılırsa: {kz(p['stop'])}")
    satir += [f"{n}. hedef {s(h)}: {kz(h)}" for n, h in enumerate(p["hedef"], 1) if h > fiyat]
    return "\n".join(satir)


# ------------------------------------------------------------ tarama
def gecmis_dosyasi():
    return os.path.join(B.KLASOR, "tarama_gecmisi.json")


def gecmis_oku():
    try:
        with open(gecmis_dosyasi(), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def tara():
    """Tüm hisseler. 30 dakika içinde tekrar istenirse aynı sonuç kullanılır."""
    with _tarama_kilidi:
        if _son["veri"] and time.time() - _son["zaman"] < 1800:
            return _son["veri"]

        def tek(kod):
            try:
                a = B.gunluk_satirlar(kod)
                if len(a) < 100:
                    return None
                m = olcumler(a)
                uyan = [k for k, (_, kural) in MODELLER.items() if kural(m)]
                sonuc = karar(a)[0].split()[-1]
                uyan += [k for k, (_, ad) in PANEL_LISTE.items() if ad == sonuc]
                return kod, a[-1][5], m["f"], uyan
            except Exception:
                return None

        evren = list(B.evren_yukle())
        with ThreadPoolExecutor(8) as h:
            sonuc = [x for x in h.map(tek, evren) if x]
        if len(sonuc) < len(evren) * .5:
            raise RuntimeError("verinin yarısından fazlası alınamadı, sonra tekrar deneyin")
        gun = max(x[1] for x in sonuc)
        veri = {"gun": gun, "say": len(sonuc), "fiyat": {x[0]: x[2] for x in sonuc},
                "model": {k: {x[0]: x[2] for x in sonuc if x[1] == gun and k in x[3]} for k in MODELLER}}
        g = gecmis_oku()
        g[gun] = veri["model"]
        with open(gecmis_dosyasi() + ".tmp", "w", encoding="utf-8") as f:
            json.dump(g, f)
        os.replace(gecmis_dosyasi() + ".tmp", gecmis_dosyasi())
        _son.update(zaman=time.time(), veri=veri)
        return veri


def model_metni(tur):
    v = tara()
    liste = v["model"][tur]
    diger = {k for t, l in v["model"].items() if t != tur and t in KOSULLAR and tur in KOSULLAR for k in l}
    satir = [f"<b>{MODELLER[tur][0]}</b>: {len(liste)} hisse",
             f"Veri günü {'.'.join(reversed(v['gun'].split('-')))} · {v['say']} hisse tarandı", ""]
    for kod in sorted(liste, key=lambda k: (k not in diger, k))[:60]:
        satir.append(f"<b>{kod}</b> {B.sayi(liste[kod])}" + (" ⭐ iki modelde" if kod in diger else ""))
    satir.append("\nAyrıntı için hisse düğmesine dokunun.\n<i>Liste alım sinyali değildir.</i>")
    return "\n".join(satir)


def gecmis_metni():
    v, g = tara(), gecmis_oku()
    satir = ["📒 <b>Sonuç takibi</b> (listelendiği günden bugüne ortalama değişim)"]
    for gun in sorted((x for x in g if x < v["gun"]), reverse=True)[:10]:
        for tur, liste in g[gun].items():
            d = [(v["fiyat"][k] / f - 1) * 100 for k, f in liste.items() if k in v["fiyat"]]
            if d:
                satir.append(f"{'.'.join(reversed(gun.split('-')))} {MODELLER[tur][0]}: "
                             f"{B.yuzde(sum(d) / len(d))} ({sum(x > 0 for x in d)}/{len(d)} yükselmiş)")
    if len(satir) == 1:
        satir.append("Henüz karşılaştıracak eski kayıt yok. Sonraki işlem günlerinde tekrar tarayın.")
    else:
        satir.append("<i>Bölünme ve temettü etkisi ayıklanmaz.</i>")
    return "\n".join(satir)


def model_dugmeleri(tur=None):
    kb = B.types.InlineKeyboardMarkup(row_width=2)
    if tur in MODELLER:  # listedeki her hisse için panel düğmesi
        kodlar = sorted(tara()["model"][tur])[:60]
        for i in range(0, len(kodlar), 3):
            kb.row(*[B._dugme(f"🚦 {k}", f"pn|{k}") for k in kodlar[i:i + 3]])
    kb.add(*[B._dugme(v[0], f"pm|{k}") for k, v in MODELLER.items()])
    kb.row(B._dugme("📒 Sonuç takibi", "pm|gecmis"))
    return kb


def panel_gonder(chat, uid, kod):
    try:
        B.bot.send_message(chat, panel_metni(uid, kod))
    except Exception as ex:
        B.hata_yaz(chat, kod, ex)


def kur(bot_modul, plan_modul):
    global B, P
    B, P = bot_modul, plan_modul
    bot = B.bot

    onceki = B.tarama_dugmeleri

    def dugmeli(*a, **k):
        kb = onceki(*a, **k)
        kb.row(B._dugme("🧪 Tarama modelleri", "pm|menu"))
        return kb

    B.tarama_dugmeleri = dugmeli

    @bot.message_handler(commands=["model"])
    def model_komutu(m):
        if B.izinli_mi(m.from_user.id):
            bot.reply_to(m, "🧪 <b>Tarama modelleri</b>", reply_markup=model_dugmeleri())

    @bot.message_handler(commands=["panel"])
    def panel_komutu(m):
        if not B.izinli_mi(m.from_user.id):
            return
        x = m.text.split()
        kod = B.kod_temizle(x[1]) if len(x) == 2 else None
        if not kod:
            return bot.reply_to(m, "Örnek: /panel DEVA")
        panel_gonder(m.chat.id, m.from_user.id, kod)

    @bot.message_handler(commands=["neden"])
    def neden_komutu(m):
        if not B.izinli_mi(m.from_user.id):
            return
        x = m.text.split()
        kod = B.kod_temizle(x[1]) if len(x) == 2 else None
        if not kod:
            return bot.reply_to(m, "Örnek: /neden DEVA")
        try:
            bot.reply_to(m, neden_metni(kod))
        except Exception as ex:
            B.hata_yaz(m.chat.id, kod, ex)

    @bot.callback_query_handler(func=lambda c: c.data.startswith(("pm|", "pn|")))
    def panel_dugme(c):
        if B.IZINLI and c.from_user.id not in B.IZINLI:
            return bot.answer_callback_query(c.id, "Bu bot özeldir.")
        bot.answer_callback_query(c.id)
        tur, deger = c.data.split("|", 1)
        chat = c.message.chat.id
        if tur == "pn":
            if B.kod_temizle(deger) == deger:
                panel_gonder(chat, c.from_user.id, deger)
            return
        if deger == "menu":
            return bot.send_message(chat, "🧪 <b>Tarama modelleri</b>", reply_markup=model_dugmeleri())
        if deger != "gecmis" and deger not in MODELLER:
            return
        bot.send_message(chat, "⏳ Hazırlanıyor, ilk tarama birkaç dakika sürebilir.")

        def calis():
            try:
                bot.send_message(chat, gecmis_metni() if deger == "gecmis" else model_metni(deger),
                                 reply_markup=model_dugmeleri(deger))
            except Exception as ex:
                traceback.print_exc()
                bot.send_message(chat, f"Tarama yapılamadı: {type(ex).__name__}")

        threading.Thread(target=calis, daemon=True).start()