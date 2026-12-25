from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Tendance 12 mois, tous marchés'
RAISON = 'Effet le plus documenté : ce qui monte depuis un an continue souvent, sur actions, obligations et matières premières.'
UNIVERS = 'multi'


@np.errstate(all="ignore")
def positions(d):
    v = variation(d.C, 252)
    return chaque_mois(d, lambda t: (np.nan_to_num(v[t], nan=-1) > 0).astype(float))
