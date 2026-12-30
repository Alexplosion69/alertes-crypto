"""« La meilleure action de l'an dernier » en simulation (30/12/2026, accord d'Alex) : aucun argent.

Règle de la vidéo : chaque début janvier, tout mettre sur l'action du S&P 500 qui a le plus monté l'année d'avant, la
garder un an. Pour 2026, c'est Moderna (environ +700 % au 28/12, Sandisk loin derrière à environ +195 %).
Ici : 100 $ fictifs sur Moderna contre 100 $ fictifs sur le S&P 500 (SPY), achetés à la première ouverture de 2027 et
gardés jusqu'à la dernière clôture de 2027. Dividendes compris, frais et impôts non comptés.
Un seul achat par an : cela montre à quoi ressemble la règle, cela ne prouve rien."""
import time
from datetime import date, datetime, timezone

import requests

ACTIFS = [("MRNA", "Moderna"), ("SPY", "S&P 500")]
DEBUT, FIN = date(2027, 1, 4), date(2027, 12, 31)
HEURE_CONTROLE = 21.5                 # heure UTC, après la clôture de New York
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) alertes-crypto/1.0"}


def parcours(sym, now):
    """Gain à chaque clôture depuis la première ouverture de 2027 : [(date, gain)]."""
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", timeout=20, headers=UA,
                     params={"period1": int(datetime(DEBUT.year, DEBUT.month, DEBUT.day, tzinfo=timezone.utc).timestamp()),
                             "period2": int(now.timestamp()), "interval": "1d"})
    r.raise_for_status()
    x = r.json()["chart"]["result"][0]
    q = (x["indicators"].get("quote") or [{}])[0]
    clot = q.get("close") or []
    aj = (x["indicators"].get("adjclose") or [{}])[0].get("adjclose") or clot
    finie = now.hour + now.minute / 60 >= HEURE_CONTROLE
    out, base = [], None
    for t, o, c, a in zip(x.get("timestamp") or [], q.get("open") or [], clot, aj):
        j = datetime.fromtimestamp(t, timezone.utc).date()
        if None in (o, c, a) or not DEBUT <= j <= FIN or j > now.date() or (j == now.date() and not finie):
            continue
        base = base or o * a / c                      # première ouverture, ajustée des dividendes et divisions
        out.append((j.isoformat(), round(a / base - 1, 5)))
    return out


def tick(st):
    """Un calcul par jour de semaine, après la clôture de New York. N'envoie rien : tout est dans le bilan."""
    e = st.setdefault("janvier", {})
    now = datetime.now(timezone.utc)
    auj = now.date()
    if (auj < DEBUT or now.weekday() >= 5 or now.hour + now.minute / 60 < HEURE_CONTROLE or e.get("fini")
            or e.get("controle") == auj.isoformat() or time.time() - e.get("essai", 0) < 900):
        return
    e["essai"] = time.time()
    actifs = {}
    for sym, _ in ACTIFS:
        p = parcours(sym, now)
        if p:
            actifs[sym] = {"gain": p[-1][1], "bas": min(g for _, g in p), "jour": p[-1][0]}
    if len(actifs) == len(ACTIFS):
        e["actifs"] = actifs
        e["fini"] = auj >= FIN
    e["controle"] = auj.isoformat()


def bilan(st):
    a = (st.get("janvier") or {}).get("actifs") or {}
    if not a:
        return [f"🏆 Moderna contre S&P 500 : départ à l'ouverture du {DEBUT.strftime('%d/%m')}, 100 $ fictifs chacun"]
    m, s = a["MRNA"], a["SPY"]
    return [f"🏆 100 $ fictifs depuis le {DEBUT.strftime('%d/%m')} : Moderna {100 * (1 + m['gain']):.0f} $ "
            f"({m['gain'] * 100:+.1f} %, au pire {m['bas'] * 100:+.1f} %) · S&P 500 {100 * (1 + s['gain']):.0f} $ "
            f"({s['gain'] * 100:+.1f} %)",
            "   (terminé)" if (st.get("janvier") or {}).get("fini") else f"   (jusqu'au {FIN.strftime('%d/%m/%Y')} ; un seul achat, donc pour voir, pas une preuve)"]
