# Le labo

Chaque samedi soir, un agent Claude propose 3 à 5 idées de stratégies ; `moteur.py` les teste toutes de la même façon.
Aucun argent réel, aucun ordre. Le bot (branche main) n'est jamais modifié d'ici.

- `idees/` : une idée par fichier, avec sa raison écrite avant le test. Le format est en tête de `moteur.py`.
- `controles.py` → `CONTROLES.md` : contre-visite des idées validées (achat à l'ouverture du lendemain, frais doublés).
  Une idée « fragile » ne part pas en simulation dans le bot.
- `resultats/`, `JOURNAL.md`, `etat.json`, `DERNIER_LANCEMENT.txt` : écrits par le serveur après chaque poussée.

## Règles
1. Pas plus de 5 idées par semaine, choisies avant de voir le moindre résultat (exception : les deux séries de
   départ du 26/12/2026, 25 puis 20 idées, chacune écrite en entier avant son test).
2. Une idée ratée reste ratée : pas de retouche de réglages pour la faire passer. Une vraie variante est une nouvelle
   idée, avec sa propre raison, et elle compte dans le total.
3. `moteur.py`, les résultats et le journal ne se modifient pas à la main. Dans `outils_labo.py`, on peut ajouter une
   fonction, jamais changer une fonction existante : des idées figées s'en servent.
4. Une idée validée est figée, puis suivie au moins 3 mois sur des jours nouveaux avant qu'on en parle comme d'une piste.

## Limites à garder en tête
- Achats supposés au prix de clôture : un peu optimiste.
- Clôture près du plus bas : ses années 2018-2026 avaient déjà été regardées le 03/12, sa réserve n'est donc pas neuve.
- Univers « actions » : les géants d'aujourd'hui, choisis après coup. Un bon résultat y est flatté, il se compare
  toujours au hasard sur les mêmes actions, jamais au S&P 500.
- Données journalières : pas de day trading ici (Yahoo ne garde qu'un mois environ de bougies de 2 min).
