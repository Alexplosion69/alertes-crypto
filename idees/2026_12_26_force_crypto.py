from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Les 2 cryptos les plus fortes du mois'
RAISON = "La hype attire la hype : les meneuses d'un mois gardent souvent l'attention."
UNIVERS = 'crypto'


@np.errstate(all="ignore")
def positions(d):
    v, P = variation(d.C, 30), np.zeros_like(d.C)
    for t in range(len(P)):
        P[t] = meilleurs(v[t], 2) * (np.nan_to_num(v[t], nan=-1) > 0) if t % 7 == 0 else P[t - 1]
    return P
