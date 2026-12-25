"""Petits outils pour écrire les idées (à importer : from outils_labo import *)."""
import numpy as np


def etat(entree, sortie):
    """1 après un signal d'entrée, jusqu'au premier signal de sortie."""
    P, dedans = np.zeros(entree.shape), np.zeros(entree.shape[1], bool)
    for t in range(len(entree)):
        dedans = np.where(entree[t], True, np.where(sortie[t], False, dedans))
        P[t] = dedans
    return P


def moyenne(x, n):
    """Moyenne des n derniers jours (NaN si l'historique est incomplet)."""
    out = np.full(x.shape, np.nan)
    for t in range(n - 1, len(x)):
        out[t] = x[t - n + 1:t + 1].mean(0)
    return out


def variation(C, n):
    out = np.full(C.shape, np.nan)
    out[n:] = C[n:] / C[:-n] - 1
    return out


def ibs(d):
    return (d.C - d.L) / (d.H - d.L)


def tenir(signal, n):
    """1 pendant n jours après chaque signal."""
    P = np.zeros(signal.shape)
    for k in range(n):
        P[k:] = np.maximum(P[k:], signal[:len(signal) - k])
    return P


def chaque_mois(d, choix):
    """Refait le choix le premier jour de chaque mois, le garde jusqu'au suivant."""
    P, actuel = np.zeros(d.C.shape), np.zeros(d.C.shape[1])
    for t in range(1, len(d.dates)):
        if d.dates[t][:7] != d.dates[t - 1][:7]:
            actuel = choix(t)
        P[t] = actuel
    return P


def meilleurs(score, k):
    """1 pour les k plus gros scores (NaN ignorés)."""
    ok = np.isfinite(score)
    p = np.zeros(len(score))
    if ok.sum() > k:
        p[np.argsort(np.where(ok, score, -np.inf))[-k:]] = 1
    return p
