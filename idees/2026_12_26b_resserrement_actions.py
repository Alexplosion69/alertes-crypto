from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Sortie de calme par le haut'
RAISON = "Après une période très calme, une forte hausse signale souvent de gros acheteurs qui n'ont pas fini d'acheter."
UNIVERS = 'actions'


@np.errstate(all="ignore")
def positions(d):
    r = variation(d.C, 1)
    c = np.sqrt(moyenne(r ** 2, 10))
    l = np.sqrt(moyenne(r ** 2, 120))
    s = np.zeros(d.C.shape, bool)
    s[1:] = (c[:-1] < 0.6 * l[:-1]) & (r[1:] > 2 * l[:-1])
    return tenir(s, 10)
