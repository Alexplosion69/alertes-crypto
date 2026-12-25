from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = "Près du record de l'année"
RAISON = "Beaucoup vendent dès qu'un prix retrouve son sommet, ce qui freine la hausse, puis elle reprend une fois ces vendeurs épuisés."
UNIVERS = 'pays'


@np.errstate(all="ignore")
def positions(d):
    P = np.zeros_like(d.C)
    for t in range(252, len(d.C)):
        P[t] = d.C[t] > 0.97 * np.nanmax(d.H[t - 251:t + 1], axis=0)
    return P
