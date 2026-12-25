from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Obligations en deuxième moitié de mois'
RAISON = 'Les gros fonds obligataires rallongent leurs placements en fin de mois, ce qui soutient les prix.'
UNIVERS = 'multi'


@np.errstate(all="ignore")
def positions(d):
    P = np.zeros_like(d.C)
    m = np.array([int(j[8:10]) >= 20 for j in d.dates])
    for a in ("TLT", "IEF", "LQD"):
        P[m, d.actifs.index(a)] = 1
    return P
