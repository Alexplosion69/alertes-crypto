from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Les 10 actions les plus faibles du mois'
RAISON = 'Sur un mois, les baisses des grosses entreprises viennent souvent de ventes pressées et se corrigent en partie.'
UNIVERS = 'actions'


@np.errstate(all="ignore")
def positions(d):
    v = variation(d.C, 21)
    return chaque_mois(d, lambda t: meilleurs(-v[t], 10))
