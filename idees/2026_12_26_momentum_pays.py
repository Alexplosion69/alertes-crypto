from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Les 4 pays les plus forts'
RAISON = "Les tendances entre pays durent des mois (croissance, monnaie, flux d'argent)."
UNIVERS = 'pays'


@np.errstate(all="ignore")
def positions(d):
    v = np.full_like(d.C, np.nan)
    v[252:] = d.C[231:-21] / d.C[:-252] - 1
    return chaque_mois(d, lambda t: meilleurs(v[t], 4))
