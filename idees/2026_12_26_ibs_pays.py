from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Clôture près du plus bas (ETF pays)'
RAISON = "Ces ETF cotent à New York quand leur Bourse est souvent fermée : les excès de fin de séance s'y corrigent peut-être plus."
UNIVERS = 'pays'


@np.errstate(all="ignore")
def positions(d):
    return etat(ibs(d) < 0.2, ibs(d) > 0.8)
