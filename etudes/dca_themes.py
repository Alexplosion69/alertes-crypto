"""
50 € par mois (01/12/2026, question d'Alex) : un ETF Monde contre des paris sur un secteur.
Achat chaque fin de mois au cours de clôture (cours ajustés des dividendes, convertis en euros),
sur les 5 et les 10 dernières années. Pour un panier de N actions, les 50 € sont partagés en N.
Frais : sans frais, puis avec 1 € par ordre (tarif courant d'un courtier en ligne ; un plan programmé
d'ETF est souvent gratuit, donc l'ETF Monde reste à 0 €).
Rien n'est lu dans la mémoire du bot.
"""
import time

import requests

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) alertes-crypto/1.0"}
MISE = 50.0
FRAIS_ORDRE = 1.0

GROUPES = {
    "ETF Monde (MSCI World, IWDA)": ["IWDA.AS"],
    "ETF puces (semi-conducteurs, SMH)": ["SMH"],
    "Panier photonique (Coherent, Lumentum, IPG, Ciena, Jenoptik)": ["COHR", "LITE", "IPGP", "CIEN", "JEN.DE"],
    "Une seule action : Tesla": ["TSLA"],
    "Une seule action : Nvidia": ["NVDA"],
}
EUR = {"IWDA.AS", "JEN.DE"}


def mensuel(sym):
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", timeout=30, headers=UA,
                     params={"range": "11y", "interval": "1mo", "events": "div,splits"})
    res = r.json()["chart"]["result"][0]
    ts = res["timestamp"]
    adj = (res["indicators"].get("adjclose") or [{}])[0].get("adjclose")
    close = adj or res["indicators"]["quote"][0]["close"]
    out = {}
    for t, c in zip(ts, close):
        if c:
            out[time.strftime("%Y-%m", time.gmtime(t + 15 * 86400))] = float(c)
    return out


def main():
    series = {}
    for s in {x for l in GROUPES.values() for x in l} | {"EURUSD=X"}:
        try:
            series[s] = mensuel(s)
        except Exception as e:
            print(f"[warn] {s} : {type(e).__name__}")
        time.sleep(1)
    fx = series.get("EURUSD=X", {})
    mois_tous = sorted(fx)
    dernier = mois_tous[-1]
    print(f"Dernier mois disponible : {dernier} (cours du jour pour le mois en cours)")

    def prix_eur(s, m):
        p = series.get(s, {}).get(m)
        if p is None:
            return None
        return p if s in EUR else p / fx[m]

    for annees in (5, 10):
        mois = mois_tous[-(12 * annees):]
        print(f"\n=== {annees} ans : {len(mois)} versements de {MISE:.0f} €, de {mois[0]} à {mois[-1]} ===")
        print(f"{'':62} {'versé':>7} {'valeur':>8} {'gain':>7} {'avec frais':>10} {'pire moment':>11}")
        for nom, syms in GROUPES.items():
            if any(s not in series or mois[0] not in series[s] for s in syms):
                manquent = [s for s in syms if s not in series or mois[0] not in series[s]]
                print(f"{nom:62} pas d'historique complet ({', '.join(manquent)})")
                continue
            parts = {s: 0.0 for s in syms}
            parts_f = {s: 0.0 for s in syms}
            verse, pire = 0.0, 0.0
            frais_ordre = 0.0 if nom.startswith("ETF Monde") else FRAIS_ORDRE
            for m in mois:
                for s in syms:
                    p = prix_eur(s, m)
                    if p is None:
                        continue
                    part = MISE / len(syms)
                    parts[s] += part / p
                    parts_f[s] += max(part - frais_ordre, 0) / p
                verse += MISE
                val = sum(parts[s] * prix_eur(s, m) for s in syms if prix_eur(s, m))
                pire = min(pire, val / verse - 1)
            val = sum(parts[s] * prix_eur(s, mois[-1]) for s in syms)
            val_f = sum(parts_f[s] * prix_eur(s, mois[-1]) for s in syms)
            print(f"{nom:62} {verse:7.0f} {val:8.0f} {(val / verse - 1) * 100:+6.0f}% {(val_f / verse - 1) * 100:+9.0f}% "
                  f"{pire * 100:+10.0f}%")
            if len(syms) > 1:
                det = []
                for s in syms:
                    inv = MISE / len(syms) * len(mois)
                    det.append(f"{s} {(parts[s] * prix_eur(s, mois[-1]) / inv - 1) * 100:+.0f} %")
                print("      détail : " + " · ".join(det))
    print("\n« pire moment » = la plus grosse perte sur l'argent versé, vue à une fin de mois pendant la période.")
    print("« avec frais » = 1 € par ordre (5 ordres de 10 € par mois pour le panier ; ETF Monde en plan gratuit).")


if __name__ == "__main__":
    main()
