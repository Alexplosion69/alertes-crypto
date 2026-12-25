from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'La semaine des options'
RAISON = 'Avant le troisième vendredi du mois, les banques qui ont vendu des options ajustent leurs couvertures, plutôt dans le sens de la hausse.'
UNIVERS = 'indices_us'


@np.errstate(all="ignore")
def positions(d):
    P = np.zeros_like(d.C)
    for t, j in enumerate(d.dates):
        x = date.fromisoformat(j)
        lundi = x.day - x.weekday()
        P[t] = 11 <= lundi <= 17 and x.weekday() <= 3
    return P
