from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Trois baisses de suite'
RAISON = 'Après trois séances rouges, les vendeurs pressés ont souvent fini de vendre.'
UNIVERS = 'indices_us'


@np.errstate(all="ignore")
def positions(d):
    b = variation(d.C, 1) < 0
    s = np.zeros(b.shape, bool)
    s[2:] = b[2:] & b[1:-1] & b[:-2]
    return etat(s, variation(d.C, 1) > 0)
