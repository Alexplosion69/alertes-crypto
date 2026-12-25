from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'De novembre à avril'
RAISON = 'Effet saisonnier documenté dans beaucoup de pays (« sell in May »).'
UNIVERS = 'pays'


@np.errstate(all="ignore")
def positions(d):
    m = np.array([int(j[5:7]) for j in d.dates])[:, None]
    return ((m >= 11) | (m <= 4)) * np.ones_like(d.C)
