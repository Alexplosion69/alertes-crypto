from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Rester quand le marché est calme'
RAISON = 'La volatilité persiste, et les périodes agitées rapportent moins pour le risque pris.'
UNIVERS = 'indices_us'


@np.errstate(all="ignore")
def positions(d):
    r = variation(d.C, 1)
    vol = np.sqrt(moyenne(r ** 2, 20))
    P = np.zeros_like(d.C)
    for t in range(273, len(d.C)):
        P[t] = vol[t] < np.median(vol[t - 251:t + 1], axis=0)
    return P
