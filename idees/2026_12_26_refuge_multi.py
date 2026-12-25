from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Actions ou obligations'
RAISON = "Quand le S&P 500 passe sous sa moyenne longue, l'argent se réfugie souvent dans les obligations d'État."
UNIVERS = 'multi'


@np.errstate(all="ignore")
def positions(d):
    s, o = d.actifs.index("SPY"), d.actifs.index("TLT")
    haut = d.C[:, s] > moyenne(d.C, 200)[:, s]
    pret = np.isfinite(moyenne(d.C, 200)[:, s])
    P = np.zeros_like(d.C)
    P[:, s], P[:, o] = haut & pret, ~haut & pret
    return P
