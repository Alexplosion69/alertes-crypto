from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Secteurs défensifs quand le marché se dégrade'
RAISON = "Quand la majorité des secteurs passe sous sa moyenne longue, l'argent va vers la santé, l'alimentation et l'électricité."
UNIVERS = 'secteurs'


@np.errstate(all="ignore")
def positions(d):
    m = moyenne(d.C, 200)
    pret = np.isfinite(m).sum(1) >= 5
    part = (d.C > m).sum(1) / np.maximum(np.isfinite(m).sum(1), 1)
    P = np.zeros_like(d.C)
    for a in ("XLV", "XLP", "XLU"):
        P[:, d.actifs.index(a)] = pret & (part < 0.5)
    return P
