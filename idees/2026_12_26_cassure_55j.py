from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Cassure du plus haut de 55 jours'
RAISON = 'Règle des « tortues » : entrer quand un marché sort de sa zone, sortir au plus bas de 20 jours.'
UNIVERS = 'multi'


@np.errstate(all="ignore")
def positions(d):
    E, S = np.zeros(d.C.shape, bool), np.zeros(d.C.shape, bool)
    for t in range(55, len(d.C)):
        E[t], S[t] = d.C[t] > d.H[t - 55:t].max(0), d.C[t] < d.L[t - 20:t].min(0)
    return etat(E, S)
