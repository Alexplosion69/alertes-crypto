from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Les 4 secteurs les plus calmes'
RAISON = "Les actifs peu agités rapportent plus que prévu pour leur risque, car beaucoup d'investisseurs cherchent du frisson."
UNIVERS = 'secteurs'


@np.errstate(all="ignore")
def positions(d):
    vol = np.sqrt(moyenne(variation(d.C, 1) ** 2, 126))
    return chaque_mois(d, lambda t: meilleurs(-vol[t], 4))
