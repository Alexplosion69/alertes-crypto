from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Les autres cryptos après un gros jour du Bitcoin'
RAISON = "L'argent va d'abord sur le Bitcoin, puis se répand sur les autres cryptos."
UNIVERS = 'crypto'


@np.errstate(all="ignore")
def positions(d):
    b = variation(d.C, 1)[:, d.actifs.index("BTC-USD")] > 0.05
    P = tenir(np.repeat(b[:, None], d.C.shape[1], axis=1), 3)
    P[:, d.actifs.index("BTC-USD")] = 0
    return P
