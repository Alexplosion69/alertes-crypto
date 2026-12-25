from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Clôture près du plus bas (grosses actions)'
RAISON = 'Même mécanisme que sur les indices, mais une action peut baisser pour de vraies raisons.'
UNIVERS = 'actions'


@np.errstate(all="ignore")
def positions(d):
    return etat(ibs(d) < 0.2, ibs(d) > 0.8)
