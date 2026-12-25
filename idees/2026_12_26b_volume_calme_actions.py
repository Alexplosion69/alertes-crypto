from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Les 10 actions les plus calmes'
RAISON = 'Les actions qui bougent peu sont délaissées car jugées ennuyeuses, donc moins chères pour leur risque.'
UNIVERS = 'actions'


@np.errstate(all="ignore")
def positions(d):
    vol = np.sqrt(moyenne(variation(d.C, 1) ** 2, 126))
    return chaque_mois(d, lambda t: meilleurs(-vol[t], 10))
