import numpy as np

NOM = "Clôture près du plus bas (indices US)"
RAISON = ("Une journée qui finit au plus bas traduit souvent des ventes forcées de fin de séance ; sur les indices "
          "américains, elles sont en partie corrigées les jours suivants. Effet connu (IBS), déjà vu le 03/12.")
UNIVERS = "indices_us"


def positions(d):
    """Achat à la clôture si (C-B)/(H-B) < 0,2 ; vente à la première clôture où il dépasse 0,8."""
    with np.errstate(all="ignore"):
        ibs = (d.C - d.L) / (d.H - d.L)
    P, dedans = np.zeros_like(d.C), np.zeros(d.C.shape[1], bool)
    for t in range(len(d.C)):
        dedans = np.where(ibs[t] < 0.2, True, np.where(ibs[t] > 0.8, False, dedans))
        P[t] = dedans
    return P
