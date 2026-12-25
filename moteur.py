"""Moteur du labo : teste les idées de idees/*.py, toujours de la même façon. NE PAS MODIFIER pour faire passer une idée.

Une idée = un fichier idees/AAAA_MM_JJ_nom.py avec :
    NOM     = "nom court"
    RAISON  = "pourquoi ça pourrait marcher (écrit AVANT le test)"
    UNIVERS = "indices_us" | "secteurs" | "pays" | "multi" | "crypto" | "actions"
              (« actions » = les géants d'aujourd'hui : liste choisie après coup, donc résultats flattés)
    def positions(d):   # d.dates (liste), d.O d.H d.L d.C : tableaux numpy jours x actifs (NaN si pas coté), d.actifs
        return P        # tableau jours x actifs, entre -1 et 1 : position décidée à la clôture du jour t,
                        # qui touche la variation de t à t+1. 0 = dehors.

Déroulé (identique pour toutes) :
  0. anti-triche : positions() est recalculée en coupant les données ; si le passé change, l'idée est refusée ;
  1. RECHERCHE (avant la réserve) : la période de réserve reste fermée ;
  2. RÉSERVE : ouverte seulement si la recherche passe, une seule fois par idée. Seuil de hasard = 5 % divisé
     par le nombre total de réserves ouvertes (celles de la série en cours comprises) : plus on essaie, plus
     c'est dur ;
  3. SUIVI : une idée validée est figée et suivie sur les jours APRÈS sa validation (aucun argent).
Hasard = la même suite de positions décalée dans le temps (2 000 décalages) : même temps investi, mêmes frais,
mais au mauvais moment. Une idée qui profite seulement de la hausse générale ne bat pas ce hasard."""
import hashlib
import importlib.util
import json
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np

ICI = Path(__file__).parent
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) alertes-crypto/1.0"}
UNIVERS = {   # actifs, frais par ordre, début de la réserve
    "indices_us": (["SPY", "QQQ", "IWM", "DIA", "MDY"], 0.0006, "2019-01-01"),
    "secteurs": (["XLK", "XLF", "XLE", "XLV", "XLI", "XLP", "XLY", "XLU", "XLB", "SMH", "IBB", "XBI", "ITB", "KRE"], 0.0008, "2019-01-01"),
    "pays": (["EWG", "EWQ", "EWU", "EWI", "EWP", "EWL", "EWN", "EWJ", "EWY", "EWT", "EWZ", "EWW", "EWA", "EWC", "INDA", "FXI"], 0.0010, "2019-01-01"),
    "multi": (["SPY", "EFA", "EEM", "TLT", "IEF", "LQD", "HYG", "GLD", "SLV", "USO", "DBC", "UUP", "VNQ"], 0.0008, "2019-01-01"),
    "actions": ("""AAPL MSFT NVDA AMZN GOOGL META TSLA JPM V UNH HD PG JNJ XOM CVX LLY MRK PEP KO COST WMT BAC WFC CSCO
                ORCL ADBE CRM AMD INTC QCOM TXN AVGO IBM NFLX DIS NKE MCD SBUX CAT DE BA GE HON LMT UPS T VZ PFE
                AMGN GILD BMY CVS MO GS MS C AXP LOW TGT F GM""".split(), 0.0010, "2019-01-01"),
    "crypto": (["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "XRP-USD", "DOGE-USD", "ADA-USD", "LTC-USD"], 0.0025, "2023-01-01"),
}
N_HASARD = 2000
MIN_ORDRES = 60


class Donnees:
    def __init__(self, dates, actifs, O, H, L, C):
        self.dates, self.actifs, self.O, self.H, self.L, self.C = dates, actifs, O, H, L, C

    def coupe(self, n):
        return Donnees(self.dates[:n], self.actifs, *(x[:n].copy() for x in (self.O, self.H, self.L, self.C)))


def yahoo(sym):
    import requests
    for essai in range(3):
        try:
            r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", timeout=30, headers=UA,
                             params={"period1": 725846400, "period2": int(time.time()), "interval": "1d", "events": "div,split"})
            r.raise_for_status()
            res = r.json()["chart"]["result"][0]
            break
        except Exception:
            if essai == 2:
                raise
            time.sleep(5)
    q = res["indicators"]["quote"][0]
    adj = (res["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q["close"]
    auj, out = datetime.now(timezone.utc).date().isoformat(), {}
    for t, o, h, l, c, a in zip(res["timestamp"], q["open"], q["high"], q["low"], q["close"], adj):
        j = datetime.fromtimestamp(t, timezone.utc).date().isoformat()
        if None in (o, h, l, c, a) or c <= 0 or l <= 0 or j >= auj:      # le jour en cours n'est pas fini
            continue
        k = a / c
        out[j] = (o * k, h * k, l * k, a)
    return out


def charger(univers):
    actifs = UNIVERS[univers][0]
    series = {}
    for s in actifs:
        series[s] = yahoo(s)
        time.sleep(0.5)
    dates = sorted({j for x in series.values() for j in x})
    M = np.full((4, len(dates), len(actifs)), np.nan)
    idx = {j: i for i, j in enumerate(dates)}
    for n, s in enumerate(actifs):
        for j, v in series[s].items():
            M[:, idx[j], n] = v
    return Donnees(dates, actifs, *M)


def propre(P, d):
    P = np.asarray(P, dtype=float)
    if P.shape != d.C.shape:
        raise ValueError(f"positions() doit renvoyer {d.C.shape}, pas {P.shape}")
    return np.clip(np.where(np.isfinite(P) & np.isfinite(d.C), P, 0.0), -1, 1)


def triche(idee, d, P):
    """Vrai si la position d'un jour change quand on cache les jours suivants (l'idée regarde l'avenir)."""
    n = len(d.dates)
    for f in (0.35, 0.5, 0.65, 0.8, 0.9, 0.97):
        k = int(n * f)
        if not np.allclose(propre(idee.positions(d.coupe(k)), d.coupe(k))[-5:], P[k - 5:k], atol=1e-6):
            return True
    return False


def rendements(d):
    with np.errstate(all="ignore"):
        r = d.C[1:] / d.C[:-1] - 1
    ok = np.isfinite(r)
    return np.where(ok, r, 0.0), ok


def gains(P, r, ok, frais):
    """Gain net par jour du portefeuille (part égale par actif coté), après frais."""
    p = P[:len(r)]
    ordres = np.abs(np.diff(np.vstack([np.zeros(p.shape[1]), p]), axis=0))
    return ((p * r - frais * ordres) * ok).sum(1) / np.maximum(ok.sum(1), 1), ordres


def mesurer(P, r, ok, frais, hasard=True, graine=7):
    g, ordres = gains(P, r, ok, frais)
    cap = np.cumprod(1 + g)
    garde = (r * ok).sum(1) / np.maximum(ok.sum(1), 1)
    capg = np.cumprod(1 + garde)
    n, m = len(g), len(g) // 2
    chute = lambda c: float((c / np.maximum.accumulate(np.maximum(c, 1)) - 1).min())
    an = lambda c: float(max(c[-1], 1e-9) ** (252 / n) - 1)
    res = {"jours": n, "ordres": int((ordres > 0.01).sum()), "investi": round(float(np.abs(P[:n])[ok].mean()), 3),
           "par_an": round(an(cap), 4), "chute": round(chute(cap), 3),
           "cumul": round(float(cap[-1] - 1), 4), "garder_cumul": round(float(capg[-1] - 1), 4),
           "garder_sharpe": round(float(garde.mean() / (garde.std() + 1e-12) * 252 ** 0.5), 2),
           "garder_par_an": round(an(capg), 4), "garder_chute": round(chute(capg), 3),
           "sharpe": round(float(g.mean() / (g.std() + 1e-12) * 252 ** 0.5), 2),
           "moities": [round(float(x.mean() * 252), 4) for x in (g[:m], g[m:])],
           "sans_10_meilleurs_jours": round(float(np.sort(g)[:-10].sum() / n * 252), 4)}
    if hasard:
        rng = np.random.default_rng(graine)
        h = np.array([gains(np.roll(P[:n], int(s), axis=0), r, ok, frais)[0].mean()
                      for s in rng.integers(20, n - 20, N_HASARD)])
        res["hasard_par_an"] = round(float(h.mean() * 252), 4)
        res["moyenne_par_an"] = round(float(g.mean() * 252), 4)
        res["p"] = round(float((1 + (h >= g.mean()).sum()) / (1 + N_HASARD)), 4)
    return res


def juger(m, seuil):
    c = {"assez d'ordres": m["ordres"] >= MIN_ORDRES, "gagne après frais": m["moyenne_par_an"] > 0,
         f"bat le hasard (p < {seuil:.4f})": m["p"] < seuil,
         "gagne sur les deux moitiés": min(m["moities"]) > 0,
         "gagne sans ses 10 meilleurs jours": m["sans_10_meilleurs_jours"] > 0}
    return all(c.values()), c


def importer(f):
    spec = importlib.util.spec_from_file_location(f.stem, f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def chercher(idee, d):
    _, frais, debut = UNIVERS[idee.UNIVERS]
    P = propre(idee.positions(d), d)
    if triche(idee, d, P):
        return {"verdict": "refusée", "pourquoi": "la règle utilise des données du futur"}, None
    r, ok = rendements(d)
    k = next(i for i, j in enumerate(d.dates) if j >= debut)
    a = int(np.argmax(ok.any(1)))
    rech = mesurer(P[a:k], r[a:k - 1], ok[a:k - 1], frais)
    passe, crit = juger(rech, 0.05)
    out = {"recherche": rech, "criteres_recherche": crit}
    if not passe:
        return {**out, "verdict": "ratée", "pourquoi": "échoue en recherche (réserve pas ouverte)"}, None
    return out, (P[k:], r[k:], ok[k:], frais)


def verifier(out, reserve, ouvertes):
    """ouvertes = nombre total de réserves ouvertes, celle-ci et le reste de la série compris."""
    seuil = 0.05 / ouvertes
    res = mesurer(*reserve)
    passe, crit = juger(res, seuil)
    out.update(reserve=res, criteres_reserve=crit, reserve_ouverte=True)
    if not passe:
        return {**out, "verdict": "ratée", "pourquoi": "échoue sur les années gardées de côté"}
    return {**out, "verdict": "validée", "validee_le": date.today().isoformat()}


def tester(idee, d, ouvertes):
    out, reserve = chercher(idee, d)
    return verifier(out, reserve, ouvertes + 1) if reserve else out


def suivre(idee, d, depuis):
    """Une idée figée, sur les jours après sa validation seulement."""
    P = propre(idee.positions(d), d)
    r, ok = rendements(d)
    k = next((i for i, j in enumerate(d.dates) if j >= depuis), None)
    if k is None or len(r) - k < 2:
        return {"jours": 0}
    return mesurer(P[k:], r[k:], ok[k:], UNIVERS[idee.UNIVERS][1], hasard=False)


def main():
    cache, etat = {}, []
    prec = {f.stem: json.loads(f.read_text()) for f in sorted((ICI / "resultats").glob("*.json"))}
    donnees = lambda u: cache.setdefault(u, None) or cache.update({u: charger(u)}) or cache[u]
    idees, attente = {}, {}
    for f in sorted((ICI / "idees").glob("*.py")):          # 1. recherche pour toutes, réserve fermée
        empreinte = hashlib.sha256(f.read_bytes()).hexdigest()[:16]
        try:
            idee = idees[f.stem] = importer(f)
            if f.stem not in prec:
                base = {"nom": idee.NOM, "raison": idee.RAISON, "univers": idee.UNIVERS, "empreinte": empreinte,
                        "teste_le": date.today().isoformat()}
                out, reserve = chercher(idee, donnees(idee.UNIVERS))
                if reserve:
                    attente[f.stem] = ({**base, **out}, reserve)
                else:
                    prec[f.stem] = {**base, **out}
            elif prec[f.stem].get("empreinte") != empreinte:
                prec[f.stem]["modifiee"] = True     # le résultat d'origine reste : une variante = une nouvelle idée
                print(f"[attention] {f.stem} modifiée après son test : ignorée. Crée un nouveau fichier.")
        except Exception as e:
            print(f"[erreur] {f.stem} : {type(e).__name__} {str(e)[:200]} (pas compté, corrige le fichier)")
    # 2. réserves : même seuil pour toute la série, quel que soit l'ordre des fichiers
    ouvertes = sum(1 for x in prec.values() if x.get("reserve_ouverte")) + len(attente)
    for k, (out, reserve) in attente.items():
        prec[k] = verifier(out, reserve, ouvertes)
    for k, res in prec.items():                             # 3. suivi des idées validées, sur les jours nouveaux
        if res["verdict"] == "validée" and not res.get("modifiee") and k in idees:
            try:
                res["suivi"] = suivre(idees[k], donnees(res["univers"]), res["validee_le"])
            except Exception as e:
                print(f"[erreur] suivi {k} : {type(e).__name__} {str(e)[:200]}")
        (ICI / "resultats" / f"{k}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    lignes = ["# Journal du labo", "", "Écrit par moteur.py, ne pas modifier à la main. Aucun argent réel.", "",
              "| Testée le | Idée | Univers | Verdict | Recherche | Réserve | Suivi |", "|---|---|---|---|---|---|---|"]
    fmt = lambda m: f"{m['moyenne_par_an'] * 100:+.1f} %/an (hasard {m['hasard_par_an'] * 100:+.1f}, p {m['p']})" if m else "fermée"
    for k in sorted(prec):
        x = prec[k]
        s = x.get("suivi") or {}
        lignes.append(f"| {x['teste_le']} | {x['nom']} | {x['univers']} | {x['verdict']}"
                      + (f" : {x['pourquoi']}" if x.get("pourquoi") else "")
                      + f" | {fmt(x.get('recherche'))} | {fmt(x.get('reserve'))} | "
                      + (f"{s['jours']} jours, {s['cumul'] * 100:+.1f} % (garder {s['garder_cumul'] * 100:+.1f} %)" if s.get("jours") else "") + " |")
    (ICI / "JOURNAL.md").write_text("\n".join(lignes) + "\n")
    v = [x for x in prec.values() if x["verdict"] == "validée"]
    (ICI / "etat.json").write_text(json.dumps({
        "maj": date.today().isoformat(), "testees": len(prec), "validees": len(v),
        "cette_semaine": sum((date.today() - date.fromisoformat(x["teste_le"])).days < 7 for x in prec.values()),
        "suivis": [{"nom": x["nom"], "depuis": x["validee_le"], "jours": x.get("suivi", {}).get("jours", 0),
                    "gain": x.get("suivi", {}).get("cumul", 0),
                    "garder": x.get("suivi", {}).get("garder_cumul", 0)} for x in v]}, ensure_ascii=False, indent=1) + "\n")
    print("\n".join(lignes))


if __name__ == "__main__":
    sys.exit(main())
