from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Mardi après un lundi rouge'
RAISON = 'Les mauvaises nouvelles du week-end sont vendues le lundi, parfois trop. Dicton de Wall Street : « turnaround Tuesday ».'
UNIVERS = 'indices_us'


@np.errstate(all="ignore")
def positions(d):
    lundi = np.array([date.fromisoformat(j).weekday() == 0 for j in d.dates])[:, None]
    return (lundi & (variation(d.C, 1) < 0)).astype(float)
