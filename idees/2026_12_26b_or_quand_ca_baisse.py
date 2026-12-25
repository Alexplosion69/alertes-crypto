from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = "L'or quand les actions baissent"
RAISON = "En période de peur, l'argent cherche une valeur refuge."
UNIVERS = 'multi'


@np.errstate(all="ignore")
def positions(d):
    m = moyenne(d.C, 100)
    P = np.zeros_like(d.C)
    P[:, d.actifs.index("GLD")] = (d.C < m)[:, d.actifs.index("SPY")]
    return P
