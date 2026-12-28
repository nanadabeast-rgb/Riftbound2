# Riftbound2
## Résultats
- **`RAPPORT.html`** : le rapport complet, à ouvrir dans un navigateur ou sur téléphone. `RESUME.md` : le tableau principal.
- `LECONS.md` : erreurs corrigées, avec les mesures avant/après. `STRATEGIE.md` : conseils de vrais joueurs, avec sources.
- `parties/relire/` : 10 parties racontées coup par coup, à relire pour signaler les erreurs.
- `parties/*.jsonl.gz` : toutes les parties sauvegardées (rejouables à l'identique).

## Simulateur
Python 3 seul pour jouer (numpy seulement pour l'apprentissage et l'analyse).

- `python3 -m tests.run` : tous les tests. `python3 -m tests.fuzz 2000 1` : parties au hasard avec contrôle de l'état.
- `python3 -m tools.lire Azir Vex 41 0 mc mc` : raconter une partie (graine 41, le premier deck commence).
- `python3 -m tools.duel mc:n=6,rep=2 simple 200` : un joueur contre un autre.
- `python3 -m tools.serie FICHIER mc:n=6,rep=2 100 [bo=3 side=data/side.json]` : les 28 matchups ; relancer la même commande reprend où elle s'était arrêtée.
- `python3 -m tools.echanges "Kai'Sa" mc:n=4,rep=2 200 "Temporal Breach>Ferrous Forerunner"` : tester un changement de carte.
- `tools/mulligan.py`, `tools/regler.py`, `tools/learn.py`, `tools/cartes.py` : apprentissage (mulligan, réglages par deck, évaluation, valeur des cartes et side).
- `python3 -m tools.analyse` puis `python3 -m tools.rapport` : statistiques et rapport.
- `riftbound/engine.py` : règles ; `effects.py` : cartes ; `policy.py` : joueur simple ; `search.py` : joueur avancé ; `value.py` : évaluation ; `store.py` : sauvegarde.
- `data/` : cartes, decks, poids, mulligan, side. `JOURNAL.md` : choix et règles douteuses.
