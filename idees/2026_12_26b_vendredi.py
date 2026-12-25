from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Du jeudi soir au vendredi soir'
RAISON = 'Ceux qui parient à la baisse rachètent souvent avant le week-end pour ne pas garder le risque.'
UNIVERS = 'indices_us'


@np.errstate(all="ignore")
def positions(d):
    m = np.array([date.fromisoformat(j).weekday() == 3 for j in d.dates])[:, None]
    return m * np.ones_like(d.C)
