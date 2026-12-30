"""Vérifie quelques gagnantes que l'étude meilleure_action a pu rater (sociétés renommées)."""
import time
from datetime import datetime, timezone
import requests
for s in ("CTRA", "COG", "ISRG", "NFLX", "PHM", "SNDK", "WDC", "SPY"):
    x = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}", timeout=30, headers={"User-Agent": "Mozilla/5.0"},
                     params={"period1": 1259625600, "period2": int(time.time()), "interval": "1d"}).json()["chart"]["result"][0]
    if "timestamp" not in x:
        print(s, "début : pas de prix")
        continue
    f, tout = {}, []
    for i, c in zip(x["timestamp"], x["indicators"]["adjclose"][0]["adjclose"]):
        if c:
            j = datetime.fromtimestamp(i, timezone.utc).date(); f[j.year] = c; tout.append((j, c))
    an = [y for y in (2010, 2011, 2012, 2013, 2014, 2025, 2026) if y in f and y - 1 in f]
    m = max((t for t in tout if t[0].year == 2026), key=lambda t: t[1], default=None)
    print(s, "début", tout[0][0], {y: f"{(f[y] / f[y - 1] - 1) * 100:+.0f} %" for y in an}, "sommet 2026", m, "dernier", tout[-1])
