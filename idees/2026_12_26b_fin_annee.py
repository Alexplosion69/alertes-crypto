from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Du 20 décembre au 5 janvier'
RAISON = "Le « rallye de Noël » : peu de vendeurs professionnels pendant les fêtes, optimisme et achats de début d'année."
UNIVERS = 'indices_us'


@np.errstate(all="ignore")
def positions(d):
    m = np.array([j[5:] >= "12-20" or j[5:] <= "01-05" for j in d.dates])[:, None]
    return m * np.ones_like(d.C)
