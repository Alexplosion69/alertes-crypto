"""
25/12 (vidéo vue par Alex) : le triangle ascendant testé sur ~100 grosses actions, 10 ans, en journalier.
Règles figées avant de lancer (rien d'optimisé après coup) :
- fenêtre des 40 dernières séances ; plafond = plus haut de la fenêtre ;
- plafond « plat » : au moins 3 contacts distincts à moins de 1 % du plafond (séparés d'au moins 3 séances) ;
- creux montants : le plus bas de chaque tiers de la fenêtre monte (tiers 1 < tiers 2 < tiers 3),
  et le triangle se resserre (écart plafond − dernier creux < 60 % de l'écart plafond − premier creux) ;
- signal : la séance clôture au-dessus du plafond (la veille clôturait en dessous) ;
- achat à cette clôture ; stop au dernier creux (sous la ligne montante) ; objectif 3 fois le risque (1:3) ;
  sortie forcée après 60 séances ; un seul trade à la fois par action ; frais 0,2 % aller-retour.
Témoin : pour chaque signal, 5 achats au hasard sur la même action (jours tirés au hasard) avec le même
stop en % et le même objectif 1:3. Si le triangle n'apporte rien, signal et hasard se valent.
"""
import random
import time
from datetime import datetime, timezone

import requests

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) alertes-crypto/1.0"}
ACTIONS = """AAPL MSFT NVDA AMZN GOOGL META TSLA BRK-B JPM V MA UNH HD PG JNJ XOM CVX LLY ABBV MRK PEP KO COST
WMT BAC WFC CSCO ORCL ADBE CRM AMD INTC QCOM TXN AVGO IBM NFLX DIS NKE MCD SBUX CAT DE BA GE HON LMT RTX UPS
T VZ PFE TMO ABT DHR MDT AMGN GILD BMY CVS MO PM MMM GS MS C AXP BLK SPGI LOW TGT
ASML.AS MC.PA OR.PA TTE.PA SAN.PA AIR.PA SU.PA BNP.PA AI.PA RMS.PA SAP.DE SIE.DE ALV.DE DTE.DE BAS.DE BAYN.DE
MBG.DE BMW.DE NESN.SW NOVN.SW ROG.SW NOVO-B.CO SHEL.L AZN.L HSBA.L ULVR.L BP.L RIO.L GSK.L""".split()
W, CONTACT, ECART_CONTACT, SERRE, R_OBJ, MAX_J, FRAIS = 40, 0.01, 3, 0.6, 3, 60, 0.002


def bougies(sym):
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", timeout=30, headers=UA,
                     params={"range": "11y", "interval": "1d"})
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    adj = (res["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q["close"]
    out = []
    for i, t in enumerate(res["timestamp"]):
        o, h, l, c, a = q["open"][i], q["high"][i], q["low"][i], q["close"][i], adj[i]
        if None in (o, h, l, c, a) or c <= 0:
            continue
        k = a / c                                  # cours ajustés (dividendes, divisions)
        out.append((datetime.fromtimestamp(t, timezone.utc).date(), o * k, h * k, l * k, a))
    return out


def triangle(b, t):
    """Plafond et dernier creux si les séances t-W..t-1 forment un triangle ascendant, sinon None."""
    win = b[t - W:t]
    plafond = max(x[2] for x in win)
    contacts, dernier = 0, -99
    for i, x in enumerate(win):
        if x[2] >= plafond * (1 - CONTACT) and i - dernier >= ECART_CONTACT:
            contacts += 1
            dernier = i
    if contacts < 3:
        return None
    tiers = [win[:W // 3], win[W // 3:2 * W // 3], win[2 * W // 3:]]
    creux = [min(x[3] for x in tr) for tr in tiers]
    if not (creux[0] < creux[1] < creux[2]):
        return None
    if plafond - creux[2] >= SERRE * (plafond - creux[0]):
        return None
    return plafond, creux[2]


def simuler(b, t, entree, stop):
    risque = entree - stop
    if risque <= 0:
        return None
    cible = entree + R_OBJ * risque
    for j in range(t + 1, min(t + 1 + MAX_J, len(b))):
        if b[j][3] <= stop:
            return -1 - FRAIS * entree / risque, j
        if b[j][2] >= cible:
            return R_OBJ - FRAIS * entree / risque, j
    j = min(t + MAX_J, len(b) - 1)
    return (b[j][4] - entree) / risque - FRAIS * entree / risque, j


def resume(nom, rs):
    if not rs:
        return f"{nom} : aucun"
    rs_t = sorted(rs)
    g = sum(1 for r in rs if r > 0)
    return (f"{nom} : {len(rs)} trades · gagnants {g / len(rs) * 100:.0f} % · moyenne {sum(rs) / len(rs):+.2f} R · "
            f"médiane {rs_t[len(rs) // 2]:+.2f} R · sans les 3 meilleurs {sum(rs_t[:-3]) / max(1, len(rs) - 3):+.2f} R")


def main():
    random.seed(1225)
    sig, hasard = [], []
    par_annee = {}
    n_ok = 0
    for sym in ACTIONS:
        try:
            b = bougies(sym)
        except Exception as e:
            print(f"[warn] {sym} : {type(e).__name__}")
            continue
        n_ok += 1
        libre = 0
        for t in range(W + 1, len(b) - 1):
            if t < libre:
                continue
            if not (b[t][4] > 0 and b[t - 1][4]):
                continue
            tri = triangle(b, t)
            if not tri:
                continue
            plafond, creux = tri
            if not (b[t][4] > plafond >= b[t - 1][4]):
                continue
            entree = b[t][4]
            res = simuler(b, t, entree, creux)
            if not res:
                continue
            r, fin = res
            sig.append(r)
            par_annee.setdefault(b[t][0].year, []).append(r)
            libre = fin + 1
            stop_pct = (entree - creux) / entree
            for _ in range(5):
                u = random.randrange(W + 1, len(b) - 2)
                e2 = b[u][4]
                rr = simuler(b, u, e2, e2 * (1 - stop_pct))
                if rr:
                    hasard.append(rr[0])
        time.sleep(0.4)
    print(f"{n_ok} actions lues sur {len(ACTIONS)}, 10 ans en journalier\n")
    print(resume("🔺 Triangles ascendants (cassure, 1:3)", sig))
    print(resume("🎲 Mêmes actions, jours au hasard (même stop, 1:3)", hasard))
    if sig and hasard:
        print(f"→ écart : {sum(sig) / len(sig) - sum(hasard) / len(hasard):+.2f} R par trade")
    print("\nPar année (triangles) :")
    for a in sorted(par_annee):
        rs = par_annee[a]
        print(f"   {a} : {len(rs):3} trades · {sum(rs) / len(rs):+.2f} R")
    moitie = sorted(par_annee)
    m = len(moitie) // 2
    h1 = [r for a in moitie[:m] for r in par_annee[a]]
    h2 = [r for a in moitie[m:] for r in par_annee[a]]
    if h1 and h2:
        print(f"Moitiés : {moitie[0]}-{moitie[m - 1]} {sum(h1) / len(h1):+.2f} R · "
              f"{moitie[m]}-{moitie[-1]} {sum(h2) / len(h2):+.2f} R")


if __name__ == "__main__":
    main()
