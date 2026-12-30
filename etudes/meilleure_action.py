"""Vidéo du 30/12 : chaque 1er janvier, tout mettre sur la meilleure action du S&P 500 de l'année d'avant.
Membres de l'indice à l'époque (dépôt public fja05680/sp500), prix Yahoo ajustés. Limite : les sociétés radiées manquent."""
import csv
import io
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import numpy as np
import requests

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) alertes-crypto/1.0"}
U = "https://raw.githubusercontent.com/fja05680/sp500/master/S%26P%20500%20Historical%20Components.csv"
t = requests.get(U, timeout=60, headers=UA)
t.raise_for_status()
lignes = [(r[0], r[1].split(",")) for r in list(csv.reader(io.StringIO(t.text)))[1:]]
print("composition : du", lignes[0][0], "au", lignes[-1][0])
membres = {}
for y in range(1998, 2026):
    m = [l for l in lignes if l[0] <= f"{y}-12-31"][-1][1]
    membres[y] = {x.strip().split("-")[0].replace(".", "-") for x in m}
tous = sorted(set.union(*membres.values()) | {"SPY"})


def prix(s):
    for e in range(4):
        try:
            r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}", timeout=30, headers=UA,
                             params={"period1": 852076800, "period2": int(time.time()), "interval": "1d"})
            if r.status_code == 404 or r.status_code == 400:
                return s, None
            r.raise_for_status()
            x = r.json()["chart"]["result"][0]
            a = x["indicators"]["adjclose"][0]["adjclose"]
            return s, [(datetime.fromtimestamp(i, timezone.utc).date().isoformat(), c) for i, c in zip(x["timestamp"], a) if c]
        except Exception:
            time.sleep(3 * (e + 1))
    return s, None


with ThreadPoolExecutor(4) as ex:
    P = {s: p for s, p in ex.map(prix, tous) if p}
print("titres :", len(tous), "avec prix :", len(P))
fin = defaultdict(dict)                                       # dernier prix de chaque année, s'il date de fin décembre
for s, p in P.items():
    for j, c in p:
        fin[s][int(j[:4])] = (j, c)


def rend(s, y):
    a, b = fin[s].get(y - 1), fin[s].get(y)
    if not a or not b or a[0][5:] < "12-20" or (y < 2026 and b[0][5:] < "12-20"):
        return None
    return b[1] / a[1] - 1


rangs, R = {}, defaultdict(dict)
for y in range(1999, 2026):
    l = sorted(((rend(s, y), s) for s in membres[y] if s in P and rend(s, y) is not None), reverse=True)
    rangs[y] = [s for _, s in l]
    for k, (r, s) in enumerate(l[:20]):
        R[y + 1][k + 1] = (s, r, rend(s, y + 1))
    print(y + 1, f"couverture {len(l)}/{len(membres[y])}", " | ".join(
        f"{s} {r * 100:+.0f} puis {'?' if n is None else f'{n * 100:+.0f}'}" for s, r, n in (R[y + 1][k] for k in range(1, 6))),
        f"| SPY {rend('SPY', y + 1) * 100:+.0f}")


def suite(debut, k):
    c = 10000.0
    for y in range(debut, 2027):
        c *= 1 + (R[y][k][2] or 0)
    return c


def groupe(debut, n):
    c = 10000.0
    for y in range(debut, 2027):
        c *= 1 + np.mean([R[y][k][2] or 0 for k in range(1, n + 1)])
    return c


def spy(debut):
    c = 10000.0
    for y in range(debut, 2027):
        c *= 1 + rend("SPY", y)
    return c


print("\n10 000 $ deviennent (fin 2026) selon l'année de départ : n°1 | top 5 | top 10 | top 20 | SPY")
for d in range(2000, 2027):
    print(d, f"{suite(d, 1):,.0f} | {groupe(d, 5):,.0f} | {groupe(d, 10):,.0f} | {groupe(d, 20):,.0f} | {spy(d):,.0f}")
print("\nDepuis 2015, tout sur le rang k :", {k: f"{suite(2015, k):,.0f}" for k in range(1, 21)})
print("Depuis 2000, tout sur le rang k :", {k: f"{suite(2000, k):,.0f}" for k in range(1, 21)})
s15 = [R[y][1][2] for y in range(2000, 2015)]
print("\n2000-2014 n°1 :", [f"{x * 100:+.0f}" if x is not None else "?" for x in s15])
# chute maximale de la courbe du n°1 (quotidienne)
for deb in (2000, 2015):
    cap, courbe = 1.0, []
    for y in range(deb, 2027):
        s = R[y][1][0]
        b = fin[s].get(y - 1)
        if not b:
            continue
        an = [(j, c / b[1] * cap) for j, c in P[s] if j[:4] == str(y)]
        courbe += an
        cap = an[-1][1] if an else cap
    v = np.array([x for _, x in courbe])
    dd = v / np.maximum.accumulate(v) - 1
    i = int(dd.argmin())
    h = int(v[:i + 1].argmax())
    print(f"chute maximale depuis {deb} : {dd.min() * 100:.0f} % du {courbe[h][0]} au {courbe[i][0]} ; aujourd'hui {dd[-1] * 100:.0f} % sous le sommet")
    for y in range(deb, 2027):
        x = np.array([c for j, c in P[R[y][1][0]] if j[:4] == str(y)])
        print(y, R[y][1][0], f"pire chute dans l'année {(x / np.maximum.accumulate(x) - 1).min() * 100:.0f} %", end=" ; ")
    print()
