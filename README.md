# Riftbound2
## Simulateur (phase 1 : arbitre)

Python 3 seul, aucune installation.

- `python3 -m tests.run` : tous les tests (moins d'une seconde).
- `python3 -m tests.fuzz 2000 1` : 2 000 parties au hasard avec contrôle de l'état.
- `riftbound/engine.py` : règles ; `riftbound/effects.py` : effets des cartes ; `riftbound/agents.py` : joueurs ;
  `riftbound/store.py` : parties sauvegardées (une ligne par partie, reprise automatique, rejouage).
- `data/` : cartes et decks, fabriqués par `tools/build_data.py`.
- `JOURNAL.md` : choix, règles douteuses, simplifications.
