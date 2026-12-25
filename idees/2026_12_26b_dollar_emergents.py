from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Pays émergents quand le dollar baisse'
RAISON = "Ces pays empruntent en dollars : un dollar faible allège leurs dettes et attire l'argent chez eux."
UNIVERS = 'multi'


@np.errstate(all="ignore")
def positions(d):
    P = np.zeros_like(d.C)
    P[:, d.actifs.index("EEM")] = (d.C < moyenne(d.C, 100))[:, d.actifs.index("UUP")]
    return P
