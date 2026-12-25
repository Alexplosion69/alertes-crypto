from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Rebond après −7 % en un jour (grosses actions)'
RAISON = "Les fonds vendent dans l'urgence une grosse action qui déçoit, parfois trop."
UNIVERS = 'actions'


@np.errstate(all="ignore")
def positions(d):
    return tenir(variation(d.C, 1) < -0.07, 5)
