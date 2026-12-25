from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Début de mois'
RAISON = "Les versements d'épargne et de retraite arrivent en début de mois et poussent les achats (version sans connaître la fin du mois à l'avance : les 3 premières séances)."
UNIVERS = 'indices_us'


@np.errstate(all="ignore")
def positions(d):
    P, n = np.zeros_like(d.C), 9
    for t in range(1, len(d.dates)):
        n = 1 if d.dates[t][:7] != d.dates[t - 1][:7] else n + 1
        P[t] = n <= 2
    return P
