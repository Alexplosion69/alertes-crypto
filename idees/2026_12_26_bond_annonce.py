from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = "Grosse hausse d'une action, 20 jours"
RAISON = 'Après une très bonne annonce, le marché met des semaines à digérer la nouvelle (dérive après résultats).'
UNIVERS = 'actions'


@np.errstate(all="ignore")
def positions(d):
    return tenir((variation(d.C, 1) > 0.06) & (ibs(d) > 0.7), 20)
