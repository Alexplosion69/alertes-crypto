from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Au-dessus de la moyenne 200 jours'
RAISON = 'Les grands marchés baissiers durent des mois : sortir sous la moyenne longue évite le pire.'
UNIVERS = 'indices_us'


@np.errstate(all="ignore")
def positions(d):
    return (d.C > moyenne(d.C, 200)).astype(float)
