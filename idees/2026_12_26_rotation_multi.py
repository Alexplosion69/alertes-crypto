from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = "Les 3 marchés les plus forts, s'ils montent"
RAISON = 'Combine choix du plus fort et sortie quand tout baisse (double momentum).'
UNIVERS = 'multi'


@np.errstate(all="ignore")
def positions(d):
    v = variation(d.C, 126)
    return chaque_mois(d, lambda t: meilleurs(v[t], 3) * (np.nan_to_num(v[t], nan=-1) > 0))
