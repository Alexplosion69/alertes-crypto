"""Contre-visite des idées validées. Ne change aucun verdict : cherche ce qui pourrait rendre un bon résultat faux.

Question principale : la règle est calculée avec la clôture ET achète à cette même clôture. En vrai, c'est impossible
à la seconde près, et une clôture un peu trop basse (écart achat/vente) fabrique un faux rebond le lendemain.
On rejoue donc chaque règle en achetant et vendant plus tard, à l'ouverture du lendemain.

Critère écrit le 26/12/2026 avant de voir les chiffres : une idée est « solide » si, à l'ouverture du lendemain, elle
gagne encore après frais ET bat le hasard (p < 0,01) sur la recherche et sur la réserve. Sinon elle est « fragile »."""
import json
import sys
from pathlib import Path

import numpy as np

import moteur as m

ICI = Path(__file__).parent


def ouverture(d):
    """Variation de l'ouverture t+1 à l'ouverture t+2 : ce que touche une position décidée à la clôture t."""
    with np.errstate(all="ignore"):
        r = np.full(d.O.shape, np.nan)
        r[:-2] = d.O[2:] / d.O[1:-1] - 1
    r = r[:-1]
    ok = np.isfinite(r)
    return np.where(ok, r, 0.0), ok


def main():
    cache, lignes, gains_j, solides = {}, ["# Contre-visite des idées validées", "",
        "Écrit par controles.py. Gain moyen par an après frais ; « hasard » = mêmes ordres au mauvais moment.", ""], {}, {}
    for f in sorted((ICI / "resultats").glob("*.json")):
        x = json.loads(f.read_text())
        if x["verdict"] != "validée" or x.get("modifiee"):
            continue
        u = x["univers"]
        if u not in cache:
            cache[u] = m.charger(u)
        d, (_, frais, debut) = cache[u], m.UNIVERS[u]
        P = m.propre(m.importer(ICI / "idees" / f"{f.stem}.py").positions(d), d)
        rc, okc = m.rendements(d)
        ro, oko = ouverture(d)
        k, a = next(i for i, j in enumerate(d.dates) if j >= debut), int(np.argmax(okc.any(1)))
        P1 = np.vstack([np.zeros((1, P.shape[1])), P[:-1]])
        lignes += [f"## {x['nom']} ({u})", "", "| Exécution | Recherche | Réserve | Garder, réserve |", "|---|---|---|---|"]
        res = {}
        for nom, pos, r, ok, fr in (("à la clôture (test d'origine)", P, rc, okc, frais),
                                    ("à l'ouverture du lendemain", P, ro, oko, frais),
                                    ("à la clôture du lendemain", P1, rc, okc, frais),
                                    ("à la clôture, frais doublés", P, rc, okc, 2 * frais)):
            A, B = m.mesurer(pos[a:k], r[a:k - 1], ok[a:k - 1], fr), m.mesurer(pos[k:], r[k:], ok[k:], fr)
            res[nom] = (A, B)
            t = lambda z: f"{z['moyenne_par_an'] * 100:+.1f} % (hasard {z['hasard_par_an'] * 100:+.1f}, p {z['p']}, pire chute {z['chute'] * 100:.0f} %)"
            lignes.append(f"| {nom} | {t(A)} | {t(B)} | {B['garder_par_an'] * 100:+.1f} %/an, chute {B['garder_chute'] * 100:.0f} % |")
        A, B = res["à l'ouverture du lendemain"]
        solides[x["nom"]] = all(z["moyenne_par_an"] > 0 and z["p"] < 0.01 for z in (A, B))
        lignes += ["", f"**{'SOLIDE' if solides[x['nom']] else 'FRAGILE'}** au critère fixé d'avance.", ""]
        gc, go = m.gains(P, rc, okc, frais)[0], m.gains(P, ro, oko, frais)[0]
        an = np.array([int(j[:4]) for j in d.dates[:len(gc)]])
        lignes += ["| Années | Clôture | Ouverture du lendemain |", "|---|---|---|"]
        for y in range(max(1993, an[a]) // 4 * 4, an[-1] + 1, 4):
            s = (an >= y) & (an < y + 4)
            if s.sum() > 100:
                lignes.append(f"| {y}-{min(y + 3, an[-1])} | {gc[s].mean() * 25200:+.1f} %/an | {go[s].mean() * 25200:+.1f} %/an |")
        with np.errstate(all="ignore"):                      # où se fait le gain : la nuit ou le jour suivant ?
            nuit, jour = d.O[1:] / d.C[:-1] - 1, d.C[1:] / d.O[1:] - 1
        s = P[:-1] > 0
        lignes += ["", f"Par jour investi, avant frais : nuit {np.nanmean(nuit[s]) * 100:+.3f} %, séance suivante "
                   f"{np.nanmean(jour[s]) * 100:+.3f} % (tous les jours : {np.nanmean(nuit) * 100:+.3f} % et {np.nanmean(jour) * 100:+.3f} %).", ""]
        gains_j[x["nom"]] = dict(zip(d.dates, gc))
    noms = list(gains_j)
    if len(noms) > 1:
        com = sorted(set.intersection(*(set(j for j in g if j >= "2013-01-01") for g in gains_j.values())))
        c = np.corrcoef([[gains_j[n][j] for j in com] for n in noms])
        lignes += ["## Se ressemblent-elles ? (corrélation des gains par jour, 1 = la même chose)", "",
                   "| |" + "|".join(str(i + 1) for i in range(len(noms))) + "|", "|---" * (len(noms) + 1) + "|"]
        lignes += [f"| {i + 1}. {n} |" + "|".join(f"{v:.2f}" for v in c[i]) + "|" for i, n in enumerate(noms)]
    (ICI / "CONTROLES.md").write_text("\n".join(lignes) + "\n")
    p = ICI / "etat.json"
    e = json.loads(p.read_text())
    for s in e["suivis"]:
        s["solide"] = solides.get(s["nom"])
    e["solides"] = sum(solides.values())
    p.write_text(json.dumps(e, ensure_ascii=False, indent=1) + "\n")
    print("\n".join(lignes))


if __name__ == "__main__":
    sys.exit(main())
