from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Cryptos au-dessus de leur moyenne 100 jours'
RAISON = "Les hausses et les baisses des cryptos durent des mois, portées par l'arrivée ou le départ des particuliers."
UNIVERS = 'crypto'


@np.errstate(all="ignore")
def positions(d):
    return (d.C > moyenne(d.C, 100)).astype(float)
