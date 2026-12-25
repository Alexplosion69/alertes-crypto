from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Les 3 secteurs les plus faibles de la semaine'
RAISON = "À très court terme, les ventes exagérées d'un secteur se corrigent."
UNIVERS = 'secteurs'


@np.errstate(all="ignore")
def positions(d):
    v, P = variation(d.C, 5), np.zeros_like(d.C)
    for t in range(len(P)):
        P[t] = meilleurs(-v[t], 3) if t % 5 == 0 else P[t - 1]
    return P
