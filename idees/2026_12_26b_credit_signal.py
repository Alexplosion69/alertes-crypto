from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Actions quand le crédit va bien'
RAISON = "Les prêteurs aux entreprises fragiles s'inquiètent souvent avant les actionnaires : on reste en actions tant que ce crédit monte."
UNIVERS = 'multi'


@np.errstate(all="ignore")
def positions(d):
    x = (d.C > moyenne(d.C, 50))[:, d.actifs.index("HYG")]
    P = np.zeros_like(d.C)
    for a in ("SPY", "EFA", "EEM"):
        P[:, d.actifs.index(a)] = x
    return P
