from datetime import date  # noqa: F401

from outils_labo import *  # noqa: F401,F403
from outils_labo import np

NOM = 'Repli court dans une tendance (RSI 2)'
RAISON = 'Dans une tendance de fond haussière, une baisse violente de quelques jours vient souvent de vendeurs pressés et se corrige vite. Règle publiée par Connors.'
UNIVERS = 'indices_us'


@np.errstate(all="ignore")
def positions(d):
    v = np.zeros_like(d.C)
    v[1:] = np.diff(d.C, axis=0)
    h, b = np.zeros_like(v), np.zeros_like(v)
    for t in range(1, len(v)):
        h[t] = (h[t - 1] + np.nan_to_num(np.maximum(v[t], 0))) / 2
        b[t] = (b[t - 1] + np.nan_to_num(np.maximum(-v[t], 0))) / 2
    rsi = 100 * h / (h + b)
    return etat((rsi < 10) & (d.C > moyenne(d.C, 200)), d.C > moyenne(d.C, 5))
