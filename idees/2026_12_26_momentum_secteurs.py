from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Les 3 secteurs les plus forts'
RAISON = "L'argent met des mois à passer d'un secteur à l'autre : les meneurs continuent souvent."
UNIVERS = 'secteurs'


@np.errstate(all="ignore")
def positions(d):
    v = variation(d.C, 126)
    return chaque_mois(d, lambda t: meilleurs(v[t], 3))
