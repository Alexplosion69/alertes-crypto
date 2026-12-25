"""« Clôture près du plus bas » (IBS) sur les indices US, en simulation (26/12, accord d'Alex) : aucun argent.

Règle : si la séance de New York finit tout près de son plus bas (IBS = (clôture - bas) / (haut - bas) < 0,2),
acheter à l'ouverture suivante ; revendre à l'ouverture qui suit la première clôture avec IBS > 0,8. Pas de stop.
Testée par le labo (branche claude/labo, CONTROLES.md) : achetée à l'ouverture du lendemain, elle bat le hasard avant
et après 2019, mais elle gagne moins que garder l'indice, avec des chutes environ deux fois plus petites.
Ici : SPY et QQQ, 100 € fictifs chacun, frais des perps Fomo (0,118 % l'aller-retour).
Tout est recalculé chaque soir depuis le début, à partir des prix Yahoo (sans dividendes, aucune clé)."""
import time
from datetime import date, datetime, timedelta, timezone

import requests

ACTIFS = [("SPY", "S&P 500"), ("QQQ", "Nasdaq 100")]
DEBUT = date(2026, 12, 28)
POINT = date(2027, 3, 25)             # premier point seulement : trop peu de trades pour juger
VERDICT = date(2027, 12, 28)          # critère fixé d'avance : gain moyen par trade > 0 après frais, sur au moins 40 trades
FRAIS = 0.00118
ACHAT, VENTE = 0.2, 0.8
HEURE_CONTROLE = 21.5                 # heure UTC, après la clôture de New York
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) alertes-crypto/1.0"}


def seances(sym, now):
    """[(date, ouverture, haut, bas, clôture)] des séances terminées, depuis DEBUT."""
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", timeout=20, headers=UA,
                     params={"period1": int(datetime(DEBUT.year, DEBUT.month, DEBUT.day, tzinfo=timezone.utc).timestamp()),
                             "period2": int(now.timestamp()), "interval": "1d"})
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    q = (res["indicators"]["quote"] or [{}])[0]
    finie = now.hour + now.minute / 60 >= HEURE_CONTROLE
    out = []
    for t, o, h, b, c in zip(res.get("timestamp") or [], q.get("open", []), q.get("high", []), q.get("low", []), q.get("close", [])):
        j = datetime.fromtimestamp(t, timezone.utc).date()
        if None in (o, h, b, c) or j < DEBUT or j > now.date() or (j == now.date() and not finie):
            continue
        out.append((j, o, h, b, c))
    return out


def rejouer(s):
    """Rejoue la règle : (trades terminés, position ouverte ou None, ordre prévu à la prochaine ouverture ou None)."""
    trades, pos, ordre = [], None, None
    for j, o, h, b, c in s:
        if ordre == "achat":
            pos = {"date": j.isoformat(), "prix": o}
        elif ordre == "vente":
            trades.append({"achat": pos["date"], "vente": j.isoformat(), "res": round(o / pos["prix"] - 1 - FRAIS, 5)})
            pos = None
        ordre = None
        if h > b:
            ibs = (c - b) / (h - b)
            if pos is None and ibs < ACHAT:
                ordre = "achat"
            elif pos and ibs > VENTE:
                ordre = "vente"
    return trades, pos, ordre


def tick(st):
    """Un calcul par jour de semaine, après la clôture de New York. N'envoie rien : tout est dans le bilan."""
    e = st.setdefault("ibs", {})
    now = datetime.now(timezone.utc)
    auj = now.date()
    if (auj < DEBUT or now.weekday() >= 5 or now.hour + now.minute / 60 < HEURE_CONTROLE
            or e.get("controle") == auj.isoformat() or time.time() - e.get("essai", 0) < 900):
        return
    e["essai"] = time.time()
    actifs = {}
    for sym, _ in ACTIFS:
        s = seances(sym, now)
        if not s:
            continue
        trades, pos, ordre = rejouer(s)
        actifs[sym] = {"trades": trades, "pos": pos, "ordre": ordre, "dernier": s[-1][4],
                       "garder": round(s[-1][4] / s[0][1] - 1, 5)}
    e["actifs"] = actifs
    e["controle"] = auj.isoformat()


def bilan(st):
    actifs = (st.get("ibs") or {}).get("actifs") or {}
    if not actifs:
        return [f"📉 Clôture près du plus bas : la simulation démarre le {DEBUT.strftime('%d/%m')} (S&P 500 et Nasdaq 100)"]
    lignes = [f"📉 Acheter après une journée finie au plus bas (depuis le {DEBUT.strftime('%d/%m')}, frais Fomo compris) :"]
    for sym, nom in ACTIFS:
        a = actifs.get(sym)
        if not a:
            continue
        val = 1.0
        for t in a["trades"]:
            val *= 1 + t["res"]
        n = len(a["trades"])
        txt = f"   · {nom} : {n} trade(s)"
        if n:
            txt += f", {sum(t['res'] > 0 for t in a['trades'])} gagnant(s)"
        if a["pos"]:
            latent = a["dernier"] / a["pos"]["prix"] - 1 - FRAIS
            val *= 1 + latent
            txt += f", un en cours ({latent * 100:+.1f} %)"
        lignes.append(txt + f" · total {(val - 1) * 100:+.1f} % (garder : {a['garder'] * 100:+.1f} %)")
    lignes.append(f"   (premier point le {POINT.strftime('%d/%m')}, verdict sur un an : il faut au moins 40 trades)")
    return lignes


def ligne_labo():
    """Une ligne sur le labo du samedi (résultats publics de la branche claude/labo)."""
    r = requests.get("https://raw.githubusercontent.com/Alexplosion69/alertes-crypto/refs/heads/claude/labo/etat.json",
                     timeout=10, headers=UA)
    r.raise_for_status()
    e = r.json()
    maj = date.fromisoformat(e["maj"])
    recent = date.today() - maj < timedelta(days=8)
    return (f"🔬 Labo : {e['cette_semaine']} nouvelle(s) idée(s) testée(s) cette semaine" if recent
            else f"🔬 Labo : pas de test cette semaine (dernier le {maj.strftime('%d/%m')})") \
        + f" · {e['testees']} en tout, {e.get('solides', 0)} solide(s)"
