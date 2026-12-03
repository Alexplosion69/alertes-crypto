"""« Riptide » (vidéo Instagram vue par Alex le 03/12) : acheter quand la journée clôture près de son plus bas,
revendre quand une journée clôture près de son plus haut, stop sous le plus bas du jour d'achat, « 4 % de risque
par trade ». C'est la règle connue de l'IBS (position de la clôture dans la bougie : (C − B) / (H − B)).

Règles testées (achats et ventes à la clôture, sans regarder l'avenir) :
  · achat si IBS < 0,2 ; vente à la clôture du premier jour où IBS > 0,8 ;
  · stop au plus bas du jour d'achat (exécuté au stop, ou à l'ouverture si elle est déjà en dessous).
Variante sans stop (x1 et x2), car le stop sous le plus bas est collé à la clôture.
Taille : (1) tout le capital, sans levier ; (2) « 4 % de risque » : position = 4 % du capital / distance du stop,
plafonnée à x4 de levier (c'est ce qui permet de battre « garder » sur la vidéo).
Frais par aller-retour : 0, 0,02 % (courtier ETF ou Hyperliquid mode croissance), 0,118 % (perps Fomo).
Choix 1993-2017, vérification 2018-2026. Données Yahoo, dividendes compris."""
import math
import statistics
import sys
import time

import requests

sys.stdout.reconfigure(line_buffering=True)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) alertes-crypto/1.0"}
COUPE = time.mktime((2018, 1, 1, 0, 0, 0, 0, 0, 0))
TICKERS = ["SPY", "QQQ", "IWM", "DIA", "^FCHI", "^GDAXI"]
FRAIS = (0.0, 0.0002, 0.00118)


def yahoo(sym):
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", timeout=30, headers=UA,
                     params={"period1": 725846400, "period2": int(time.time()), "interval": "1d", "events": "div,split"})
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose") or q["close"]
    out = []
    for t, o, h, l, c, a in zip(res["timestamp"], q["open"], q["high"], q["low"], q["close"], adj):
        if None in (o, h, l, c, a) or not c or h <= l:
            continue
        k = a / c
        out.append((t, o * k, h * k, l * k, a))
    return out


def simule(b, frais, mode):
    """renvoie (trades [(temps, rendement du prix)], courbe du capital jour par jour [(temps, capital)], levier moyen)"""
    cap, pos, trades, courbe, levs = 1.0, None, [], [], []
    for i, (t, o, h, l, c) in enumerate(b):
        if pos:
            entree, stop, lev = pos
            sortie = None
            if stop and l <= stop:
                sortie = min(o, stop)
            elif (c - l) / (h - l) > 0.8:
                sortie = c
            prix = sortie if sortie else c
            cap_jour = max(1e-6, pos_cap * (1 + lev * (prix / entree - 1)))
            if sortie:
                r = sortie / entree - 1
                cap = max(1e-6, pos_cap * (1 + lev * (r - frais)))
                trades.append((t, r - frais))
                pos = None
            courbe.append((t, cap if not pos else cap_jour))
            continue
        courbe.append((t, cap))
        if (c - l) / (h - l) < 0.2 and i > 0:
            dist = (c - l) / c
            if mode in (1, 2):
                lev, stop = (1.0 if mode == 1 else min(4.0, 0.04 / max(dist, 1e-4))), l * 0.999
            else:
                lev, stop = (1.0 if mode == 3 else 2.0), None
            pos, pos_cap = (c, stop, lev), cap
            levs.append(lev)
    return trades, courbe, (statistics.fmean(levs) if levs else 0)


def resume(courbe, ans):
    v = [x[1] for x in courbe]
    haut, pire = v[0], 0.0
    for x in v:
        haut = max(haut, x)
        pire = min(pire, x / haut - 1)
    return (v[-1] / v[0]) ** (1 / ans) - 1, pire


for s in TICKERS:
    try:
        b = yahoo(s)
    except Exception as e:
        print(f"{s} : pas de données ({type(e).__name__})")
        continue
    time.sleep(0.6)
    print(f"\n=== {s} ({time.strftime('%Y', time.gmtime(b[0][0]))} → aujourd'hui) ===")
    for lab, per in (("jusqu'à 2017", lambda t: t < COUPE), ("2018-2026", lambda t: t >= COUPE)):
        bb = [x for x in b if per(x[0])]
        ans = (bb[-1][0] - bb[0][0]) / (365.25 * 86400)
        g_an, g_creux = resume([(x[0], x[4]) for x in bb], ans)
        print(f"   {lab:13} garder {g_an * 100:+5.1f} %/an (pire chute {g_creux * 100:.0f} %)")
        for mode, nom in ((1, "stop serré, x1"), (2, "stop serré, 4 % risque"), (3, "sans stop, x1"), (4, "sans stop, x2")):
            for f in FRAIS:
                tr, courbe, lev = simule(bb, f, mode)
                if len(tr) < 10:
                    continue
                an, creux = resume(courbe, ans)
                gag = sum(r > 0 for _, r in tr) / len(tr)
                expo = sum(1 for i in range(1, len(courbe)) if courbe[i][1] != courbe[i - 1][1]) / len(courbe)
                print(f"      {nom:22} frais {f * 100:.3f} % : {len(tr):4} trades, gagnants {gag * 100:.0f} %, "
                      f"{an * 100:+5.1f} %/an, pire chute {creux * 100:.0f} %, levier moyen x{lev:.1f}, "
                      f"investi ~{expo * 100:.0f} % du temps")
