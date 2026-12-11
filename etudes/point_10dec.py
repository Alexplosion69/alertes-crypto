"""Point du 10/12 : bilan complet (Repli contre jumeaux, test Momentum, tendance, fin de mois, Meteora)
et état de la règle des grands événements. Ne lit JAMAIS positions.json (journaux GitHub publics)."""
import json
import re
import sys

sys.path.insert(0, ".")
import alertes as A          # noqa: E402
import evenements            # noqa: E402
import portefeuilles         # noqa: E402
import positions             # noqa: E402
import suivi                 # noqa: E402

positions.charger = lambda: {"offset": 0, "positions": {}, "fermees": [], "epingle": None,
                             "dernier_resume": 0, "derniere_verif": 0}
sortie = []
A.envoyer_long = lambda t: sortie.append(t) or True
st = A.load_state()
A.bilan_quotidien(st, suivi.charger(), portefeuilles.charger(), forcer=True)
print("=== BILAN COMPLET ===")
print(re.sub(r"<[^>]+>", "", sortie[0]) if sortie else "rien")

print("\n=== GRANDS ÉVÉNEMENTS ===")
evenements.charger()
print(re.sub(r"<[^>]+>", "", "\n".join(evenements.resume_hebdo())))
for cle, r in (evenements._etat.get("regle") or {}).items():
    print("\n", cle, json.dumps({k: r.get(k) for k in ("nom", "date", "fiche", "fini", "refus")}, ensure_ascii=False))
    for tk in r["tokens"]:
        print("   ", tk["symbol"], tk["chain"], f"mcap0={tk['mcap0']:.0f}", f"x={tk.get('x', 1):.2f}",
              f"x_max={tk.get('x_max', 1):.2f}", "moitie" if tk["moitie"] else "", "mort" if tk.get("mort") else "",
              f"net={evenements.resultat_token(tk) * evenements.REGLE_MISE:+.2f}€")
print("\nmesures en cours :", list((evenements._etat.get("mesures") or {}).keys()))
