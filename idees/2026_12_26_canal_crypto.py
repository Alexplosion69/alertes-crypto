from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Canal 20/10 sur les cryptos'
RAISON = "Les cryptos font de longues tendances ; c'est la règle déjà en simulation dans le bot."
UNIVERS = 'crypto'


@np.errstate(all="ignore")
def positions(d):
    E, S = np.zeros(d.C.shape, bool), np.zeros(d.C.shape, bool)
    for t in range(20, len(d.C)):
        E[t], S[t] = d.C[t] > d.H[t - 20:t].max(0), d.C[t] < d.L[t - 10:t].min(0)
    return etat(E, S)
