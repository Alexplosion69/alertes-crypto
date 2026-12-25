from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Après un pic de panique'
RAISON = "Quand l'agitation du marché double par rapport à sa normale, les investisseurs paient cher pour sortir : ceux qui achètent alors sont payés pour prendre le risque."
UNIVERS = 'indices_us'


@np.errstate(all="ignore")
def positions(d):
    v = variation(d.C, 1) ** 2
    return (np.sqrt(moyenne(v, 5)) > 2 * np.sqrt(moyenne(v, 252))).astype(float)
