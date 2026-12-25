from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = "Matières premières : les perdantes de l'année"
RAISON = "Quand un prix chute longtemps, les producteurs ferment des sites, l'offre baisse et le prix finit par remonter."
UNIVERS = 'multi'


@np.errstate(all="ignore")
def positions(d):
    v, ids = variation(d.C, 252), [d.actifs.index(a) for a in ("GLD", "SLV", "USO", "DBC")]
    P = np.zeros_like(d.C)
    for i in ids:
        P[:, i] = v[:, i] < -0.15
    return P
