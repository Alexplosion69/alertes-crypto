"""
25/12 (vidéo vue par Alex) : le setup « range des 30 premières minutes + clôture 10 min dehors +
retour sur l'EMA 20 en 2 min » sur les futures d'indices US. Données Yahoo 2 min (~60 derniers jours).

Règles (fixées avant de lancer, rien d'optimisé) :
- séance 9 h 30 – 16 h, heure de New York ; range = plus haut / plus bas de 9 h 30 à 10 h ;
- après 10 h, première bougie 10 min qui CLÔTURE au-dessus du range → on cherche un achat
  (en dessous → une vente, la version miroir) ; un seul trade par jour ;
- ensuite, en 2 min : première bougie qui touche l'EMA 20 (2 min) → entrée au prix de l'EMA ;
- stop : milieu du range ; objectif : 2 fois le risque ; sinon sortie à 15 h 55 ;
- variantes de sortie affichées à titre d'info : objectif 1R, et tenue jusqu'à la clôture.
Frais : 0,75 point aller-retour (1 tick de glissement de chaque côté + commission d'un micro-contrat).
Comparaison : le même trade dans le sens inverse (pour voir si le sens choisi apporte quelque chose).
"""
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

NY = ZoneInfo("America/New_York")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) alertes-crypto/1.0"}
MARCHES = {"NQ=F": ("Nasdaq-100", 0.75), "ES=F": ("S&P 500", 0.5), "YM=F": ("Dow Jones", 2.0), "RTY=F": ("Russell 2000", 0.2)}


def bougies(sym):
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", timeout=30, headers=UA,
                     params={"range": "60d", "interval": "2m", "includePrePost": "true"})
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    out = []
    for i, t in enumerate(res["timestamp"]):
        o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
        if None in (o, h, l, c):
            continue
        out.append((datetime.fromtimestamp(t, NY), o, h, l, c))
    return out


def ema(vals, n=20):
    k, e, out = 2 / (n + 1), None, []
    for v in vals:
        e = v if e is None else e + k * (v - e)
        out.append(e)
    return out


def jours(bs):
    """Bougies groupées par jour, EMA 20 calculée en continu (comme sur un graphique de futures)."""
    e = ema([b[4] for b in bs])
    par = {}
    for b, ev in zip(bs, e):
        par.setdefault(b[0].date(), []).append((*b, ev))
    return par


def trade_du_jour(bars, sortie_r):
    rth = [b for b in bars if (b[0].hour, b[0].minute) >= (9, 30) and (b[0].hour, b[0].minute) < (16, 0)]
    if len(rth) < 150:
        return None
    rng = [b for b in rth if b[0].hour == 9]
    haut, bas = max(b[2] for b in rng), min(b[3] for b in rng)
    milieu = (haut + bas) / 2
    apres = [b for b in rth if (b[0].hour, b[0].minute) >= (10, 0)]
    # bougies 10 min = 5 bougies de 2 min alignées sur 10 h 00, 10 h 10…
    sens, i_conf = None, None
    for i in range(0, len(apres) - 4, 5):
        bloc = apres[i:i + 5]
        if bloc[0][0].minute % 10:
            continue
        cl = bloc[-1][4]
        if cl > haut:
            sens, i_conf = 1, i + 5
            break
        if cl < bas:
            sens, i_conf = -1, i + 5
            break
    if sens is None:
        return None
    for j in range(i_conf, len(apres)):
        t, o, h, l, c, e = apres[j]
        if (t.hour, t.minute) >= (15, 30):
            return None
        if l <= e <= h:
            entree = e
            stop = milieu
            risque = (entree - stop) * sens
            if risque <= 0:
                return None
            cible = entree + sens * sortie_r * risque if sortie_r else None
            for t2, o2, h2, l2, c2, _ in apres[j + 1:]:
                touche_stop = (l2 <= stop) if sens == 1 else (h2 >= stop)
                touche_cible = cible is not None and ((h2 >= cible) if sens == 1 else (l2 <= cible))
                if touche_stop:                      # prudence : stop compté en premier si les deux
                    return sens, entree, stop, risque, "stop"
                if touche_cible:
                    return sens, entree, cible, risque, "objectif"
                if (t2.hour, t2.minute) >= (15, 54):
                    return sens, entree, c2, risque, "clôture"
            return sens, entree, apres[-1][4], risque, "clôture"
    return None


def main():
    tous = {}
    for sym, (nom, frais) in MARCHES.items():
        try:
            tous[sym] = jours(bougies(sym))
        except Exception as e:
            print(f"[warn] {sym} : {type(e).__name__}")
        time.sleep(1)
    for sortie_r, titre in ((2, "objectif 2R (règle principale)"), (1, "objectif 1R"), (None, "tenu jusqu'à la clôture")):
        print(f"\n=== {titre} ===")
        tot_r, tot_r_net, tot_inv, n_tot, gagnants = 0.0, 0.0, 0.0, 0, 0
        for sym, par in tous.items():
            nom, frais = MARCHES[sym]
            res = [trade_du_jour(b, sortie_r) for _, b in sorted(par.items())]
            res = [r for r in res if r]
            if not res:
                print(f"{nom:13} : aucun trade")
                continue
            rs = [(s * (x - en)) / rk for s, en, x, rk, _ in res]
            rs_net = [(s * (x - en) - frais) / rk for s, en, x, rk, _ in res]
            inv = [(-s * (x - en) - frais) / rk for s, en, x, rk, _ in res]
            g = sum(1 for r in rs_net if r > 0)
            sorties = {}
            for *_, why in res:
                sorties[why] = sorties.get(why, 0) + 1
            print(f"{nom:13} : {len(res):3} trades sur {len(par)} jours · gagnants {g / len(res) * 100:3.0f} % · "
                  f"moyenne {sum(rs) / len(rs):+.2f} R avant frais, {sum(rs_net) / len(rs):+.2f} R après · "
                  f"sens inverse {sum(inv) / len(inv):+.2f} R · sorties {sorties}")
            tot_r += sum(rs); tot_r_net += sum(rs_net); tot_inv += sum(inv); n_tot += len(res); gagnants += g
        if n_tot:
            print(f"TOTAL         : {n_tot} trades · gagnants {gagnants / n_tot * 100:.0f} % · "
                  f"{tot_r / n_tot:+.2f} R avant frais · {tot_r_net / n_tot:+.2f} R après frais · "
                  f"sens inverse {tot_inv / n_tot:+.2f} R · cumul net {tot_r_net:+.1f} R")
    premier = min(min(p) for p in tous.values() if p)
    dernier = max(max(p) for p in tous.values() if p)
    print(f"\nPériode : {premier} → {dernier}. 1 R = la distance entre l'entrée et le stop (milieu du range).")


if __name__ == "__main__":
    main()
