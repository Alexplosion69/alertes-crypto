from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Cryptos quand le marché est calme'
RAISON = "Les grosses chutes arrivent surtout quand c'est déjà agité : rester dehors à ces moments limite la casse."
UNIVERS = 'crypto'


@np.errstate(all="ignore")
def positions(d):
    vol = np.sqrt(moyenne(variation(d.C, 1) ** 2, 20))
    P = np.zeros_like(d.C)
    for t in range(273, len(d.C)):
        P[t] = vol[t] < np.median(vol[t - 251:t + 1], axis=0)
    return P
