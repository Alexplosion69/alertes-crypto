from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Rebond après −10 % en un jour (crypto)'
RAISON = 'Les liquidations forcées des positions à levier font tomber les prix trop bas.'
UNIVERS = 'crypto'


@np.errstate(all="ignore")
def positions(d):
    return tenir(variation(d.C, 1) < -0.10, 3)
