from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Petites entreprises en janvier'
RAISON = 'En décembre, on vend ses perdantes pour les impôts, surtout des petites entreprises, et on rachète en janvier.'
UNIVERS = 'indices_us'


@np.errstate(all="ignore")
def positions(d):
    P = np.zeros_like(d.C)
    m = np.array([j[5:7] == "01" for j in d.dates])
    P[m, d.actifs.index("IWM")] = 1
    return P
