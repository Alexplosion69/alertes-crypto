from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Plus bas de 20 jours, sortie au plus haut de 5 jours'
RAISON = 'Un nouveau plus bas déclenche les ordres stop de beaucoup de monde en même temps, ce qui pousse le prix trop loin.'
UNIVERS = 'indices_us'


@np.errstate(all="ignore")
def positions(d):
    E, S = np.zeros(d.C.shape, bool), np.zeros(d.C.shape, bool)
    for t in range(20, len(d.C)):
        E[t], S[t] = d.C[t] < d.C[t - 20:t].min(0), d.C[t] > d.C[t - 5:t].max(0)
    return etat(E, S)
