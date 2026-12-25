from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Le week-end des cryptos'
RAISON = 'Moins de professionnels le week-end : les particuliers pèsent plus sur les prix.'
UNIVERS = 'crypto'


@np.errstate(all="ignore")
def positions(d):
    j = np.array([date.fromisoformat(x).weekday() in (4, 5) for x in d.dates])[:, None]
    return j * np.ones_like(d.C)
