from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'La tech quand les puces mènent'
RAISON = "Les commandes de puces précèdent l'activité : si elles font mieux que le reste, la tech suit souvent."
UNIVERS = 'secteurs'


@np.errstate(all="ignore")
def positions(d):
    v = variation(d.C, 60)
    moy = np.nanmean(v, axis=1)
    P = np.zeros_like(d.C)
    for a in ("XLK", "SMH"):
        P[:, d.actifs.index(a)] = v[:, d.actifs.index("SMH")] > moy
    return P
