"""30/12 : la règle principale du pack « Day Trader Skill » (GitHub, 20/10/2026), rejouée sur ~110 grosses actions US,
bougies de 5 min des 60 dernières séances. Règle lue dans son code et son exemple, figée avant de lancer :
range = 9 h 30-9 h 45 ; achat à la première clôture de 5 min au-dessus du range (jusqu'à 15 h 30) ; stop au milieu du
range ; objectif = 1 fois le risque ; tout vendu à 15 h 55. Si stop et objectif tombent dans la même bougie : stop.
Témoin : même action, même heure, même distance de stop, mais un autre jour tiré au hasard (10 tirages par trade)."""
import random
import time
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import requests

NY = ZoneInfo("America/New_York")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) alertes-crypto/1.0"}
A = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO AMD INTC QCOM TXN MU ORCL ADBE CRM CSCO IBM NFLX DIS PLTR SNDK WDC STX
DELL PANW OKTA FTNT CRWD NOW UBER ABNB SHOP COIN HOOD MSTR SMCI ARM MRVL LRCX KLAC AMAT ANET JPM V MA BAC WFC C GS MS
AXP BLK SCHW UNH LLY MRNA PFE MRK ABBV AMGN GILD BMY JNJ TMO ABT BSX XOM CVX OXY SLB MPC VLO HD LOW TGT WMT COST NKE
MCD SBUX CMG PEP KO PG PM MO CAT DE BA GE HON LMT RTX UPS FDX UAL DAL LUV RCL F GM RIVN T VZ TMUS NEM FCX VST CEG NRG
BE PYPL SOFI""".split()


def seances(s):
    for e in range(4):
        try:
            r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}", timeout=30, headers=UA,
                             params={"range": "60d", "interval": "5m"})
            r.raise_for_status()
            break
        except Exception:
            time.sleep(4 * (e + 1))
    else:
        return {}
    x = r.json()["chart"]["result"][0]
    q, J = x["indicators"]["quote"][0], defaultdict(dict)
    for t, h, l, c in zip(x.get("timestamp") or [], q["high"], q["low"], q["close"]):
        d = datetime.fromtimestamp(t, NY)
        m = d.hour * 60 + d.minute
        if None in (h, l, c) or t % 300 or not 570 <= m < 960:
            continue
        J[d.date().isoformat()][m] = (h, l, c)
    return {j: b for j, b in J.items() if len(b) >= 70}     # séances complètes seulement


def sortir(b, m0, prix, stop, obj):
    """Prix de sortie pour un achat à la clôture de la bougie m0 ; tout vendu à 15 h 55 (bougie de 15 h 50)."""
    der = prix
    for m in range(m0 + 5, 955, 5):
        if m not in b:
            continue
        h, l, c = b[m]
        if l <= stop:
            return stop, "stop"
        if h >= obj:
            return obj, "objectif"
        der = c
    return der, "fin"


random.seed(3)
T, H, nb = [], [], 0
for s in A:
    J = seances(s)
    nb += bool(J)
    jours = sorted(J)
    for j in jours:
        b = J[j]
        if not all(m in b for m in (570, 575, 580)):
            continue
        haut, bas = max(b[m][0] for m in (570, 575, 580)), min(b[m][1] for m in (570, 575, 580))
        for m in range(585, 930, 5):                         # clôture au plus tard à 15 h 30
            if m in b and b[m][2] > haut:
                p = b[m][2]
                stop = (haut + bas) / 2
                k = (p - stop) / p
                sortie, motif = sortir(b, m, p, stop, p + (p - stop))
                T.append((j, s, sortie / p - 1, k, motif))
                autres = [x for x in jours if x != j and m in J[x]]
                for x in random.choices(autres, k=10) if autres else []:
                    q = J[x][m][2]
                    H.append((x, s, sortir(J[x], m, q, q * (1 - k), q * (1 + k))[0] / q - 1, k))
                break
    time.sleep(0.4)
r, k = np.array([t[2] for t in T]), np.array([t[3] for t in T])
h, kh = np.array([t[2] for t in H]), np.array([t[3] for t in H])
js = sorted({t[0] for t in T})
print(f"{nb}/{len(A)} actions, {len(js)} séances du {js[0]} au {js[-1]}, {len(T)} trades, risque moyen {k.mean() * 100:.2f} %")
print("sorties :", {m: f"{sum(t[4] == m for t in T) / len(T) * 100:.0f} %" for m in ("objectif", "stop", "fin")})
for f in (0, 0.0005, 0.001):
    n = r - f
    par_jour = np.array([np.mean([t[2] - f for t in T if t[0] == j]) for j in js])
    print(f"frais+écart {f * 100:.2f} % : moyenne {n.mean() * 100:+.3f} % par trade ({(n / k).mean():+.3f} R), gagnants {(n > 0).mean() * 100:.0f} %"
          f" | hasard {(h - f).mean() * 100:+.3f} % ({((h - f) / kh).mean():+.3f} R), gagnants {(h - f > 0).mean() * 100:.0f} %"
          f" | jours : moyenne {par_jour.mean() * 100:+.3f} %, t = {par_jour.mean() / (par_jour.std(ddof=1) / len(js) ** .5):+.2f}, jours gagnants {(par_jour > 0).mean() * 100:.0f} %")
m = len(js) // 2
for nom, g in (("1re moitié", set(js[:m])), ("2e moitié", set(js[m:]))):
    x = np.array([t[2] for t in T if t[0] in g])
    y = np.array([t[2] for t in H if t[0] in g])
    print(nom, f"{x.mean() * 100:+.3f} % par trade avant frais, hasard {y.mean() * 100:+.3f} %")
par = defaultdict(list)
for t in T:
    par[t[1]].append(t[2] - 0.0005)
print("actions gagnantes après 0,05 % :", sum(np.mean(v) > 0 for v in par.values()), "/", len(par))
print("TSLA :", len(par["TSLA"]), f"trades, {np.mean(par['TSLA']) * 100:+.3f} %")
