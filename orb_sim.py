"""Setup « range des 30 premières minutes » en simulation (25/12, validé par Alex) : aucun argent.

Règle (vidéo vue par Alex, testée sur 18/11–24/12/2026 : 85 trades, +0,31 R en moyenne après frais) :
range = plus haut / plus bas de 9 h 30 à 10 h (New York) ; première bougie 10 min qui clôture dehors
donne le sens ; entrée au contact de l'EMA 20 en 2 min ; stop au milieu du range ; objectif 2R ;
sinon sortie à 15 h 55. Un trade par jour et par indice. Frais d'un micro-contrat en points.
Verdict fixé d'avance, vers le 25/03/2027 (~60 séances) : positif après frais, positif sans les 3 meilleurs
trades, positif sur les deux moitiés. Données Yahoo 2 min, contrôle une fois par jour après 16 h à New York."""
import time
from datetime import date, datetime
from zoneinfo import ZoneInfo

import requests

NY = ZoneInfo("America/New_York")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) alertes-crypto/1.0"}
MARCHES = {"NQ=F": ("Nasdaq", 0.75), "ES=F": ("S&P 500", 0.5), "YM=F": ("Dow", 2.0), "RTY=F": ("Russell", 0.2)}
DEBUT = "2026-12-28"                  # premier jour compté (règle figée avant)
VERDICT = "2027-03-25"
OBJECTIF_R = 2


def bougies(sym):
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", timeout=30, headers=UA,
                     params={"range": "5d", "interval": "2m", "includePrePost": "true"})
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    out = []
    for i, t in enumerate(res["timestamp"]):
        o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
        if None not in (o, h, l, c):
            out.append((datetime.fromtimestamp(t, NY), o, h, l, c))
    return out


def par_jour(bs):
    k, e, par = 2 / 21, None, {}
    for b in bs:
        e = b[4] if e is None else e + k * (b[4] - e)
        par.setdefault(b[0].date(), []).append((*b, e))
    return par


def trade_du_jour(bars):
    """(sens, entrée, sortie, risque, raison), 'aucun' si pas de signal, None si la séance est incomplète."""
    rth = [b for b in bars if (9, 30) <= (b[0].hour, b[0].minute) < (16, 0)]
    if len(rth) < 150:
        return None
    rng = [b for b in rth if b[0].hour == 9]
    haut, bas = max(b[2] for b in rng), min(b[3] for b in rng)
    milieu = (haut + bas) / 2
    apres = [b for b in rth if (b[0].hour, b[0].minute) >= (10, 0)]
    sens, i_conf = None, None
    for i in range(0, len(apres) - 4, 5):
        bloc = apres[i:i + 5]
        if bloc[0][0].minute % 10:
            continue
        if bloc[-1][4] > haut:
            sens, i_conf = 1, i + 5
            break
        if bloc[-1][4] < bas:
            sens, i_conf = -1, i + 5
            break
    if sens is None:
        return "aucun"
    for j in range(i_conf, len(apres)):
        t, o, h, l, c, e = apres[j]
        if (t.hour, t.minute) >= (15, 30):
            return "aucun"
        if l <= e <= h:
            risque = (e - milieu) * sens
            if risque <= 0:
                return "aucun"
            cible = e + sens * OBJECTIF_R * risque
            for t2, o2, h2, l2, c2, _ in apres[j + 1:]:
                if (l2 <= milieu) if sens == 1 else (h2 >= milieu):
                    return sens, e, milieu, risque, "stop"
                if (h2 >= cible) if sens == 1 else (l2 <= cible):
                    return sens, e, cible, risque, "objectif"
                if (t2.hour, t2.minute) >= (15, 54):
                    return sens, e, c2, risque, "clôture"
            return sens, e, apres[-1][4], risque, "clôture"
    return "aucun"


def tick(st, telegram=None):
    e = st.setdefault("orb", {"trades": [], "fait": {}})
    maintenant = datetime.now(NY)
    if (maintenant.hour, maintenant.minute) < (16, 10) and maintenant.weekday() < 5:
        aujourd_hui_fini = False
    else:
        aujourd_hui_fini = True
    if time.time() - e.get("dernier_essai", 0) < 3600:
        return
    e["dernier_essai"] = time.time()
    for sym, (nom, frais) in MARCHES.items():
        try:
            jours = par_jour(bougies(sym))
        except Exception as ex:
            print(f"[warn] range d'ouverture {sym} : {type(ex).__name__}")
            continue
        for j, bars in sorted(jours.items()):
            cle = j.isoformat()
            if cle < DEBUT or cle in e["fait"].get(sym, []):
                continue
            if j == maintenant.date() and not aujourd_hui_fini:
                continue
            r = trade_du_jour(bars)
            if r is None:
                continue
            e["fait"].setdefault(sym, []).append(cle)
            e["fait"][sym] = e["fait"][sym][-120:]
            if r == "aucun":
                continue
            sens, en, sortie, risque, why = r
            e["trades"].append({"jour": cle, "sym": sym, "sens": sens, "r": round((sens * (sortie - en) - frais) / risque, 3),
                                "sortie": why})


def bilan(st):
    e = st.get("orb") or {}
    tr = e.get("trades") or []
    jours = sorted({j for l in (e.get("fait") or {}).values() for j in l})
    if not tr:
        return [f"⏱️ Range d'ouverture sur les indices US (simulation depuis le {DEBUT[8:]}/{DEBUT[5:7]}) : "
                f"pas encore de trade ({len(jours)} séance(s) vues)"]
    rs = [t["r"] for t in tr]
    moy = sum(rs) / len(rs)
    sans3 = sorted(rs)[:-3] if len(rs) > 3 else []
    moitie = len(rs) // 2
    m1 = sum(rs[:moitie]) / moitie if moitie else 0
    m2 = sum(rs[moitie:]) / (len(rs) - moitie) if len(rs) - moitie else 0
    g = sum(1 for r in rs if r > 0)
    lignes = [f"⏱️ Range d'ouverture sur les indices US (simulation depuis le {DEBUT[8:]}/{DEBUT[5:7]}, "
              f"verdict vers le {VERDICT[8:]}/{VERDICT[5:7]}) : {len(tr)} trades sur {len(jours)} séances · "
              f"gagnants {g / len(rs) * 100:.0f} % · <b>{moy:+.2f} R</b> par trade après frais · cumul {sum(rs):+.1f} R"]
    if len(sans3) >= 3:
        lignes.append(f"   📏 sans les 3 meilleurs {sum(sans3) / len(sans3):+.2f} R · moitiés {m1:+.2f} / {m2:+.2f} R "
                      f"(R = ce qu'on risque par trade)")
    return lignes
