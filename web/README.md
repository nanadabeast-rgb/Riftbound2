# Jouer contre Claude

Page web pour téléphone. Le moteur et le joueur automatique tournent dans le navigateur, sans appel à un modèle d'IA.

- `jeu.py` : arrête le moteur quand l'humain doit choisir, ne montre que ce qu'il a le droit de voir.
- `worker.js` : lance Python dans le navigateur. `app.js`, `style.css`, `index.html` : affichage.
- `modules.json` : modules de Python nécessaires, envoyés en texte clair.

## Fabriquer la page

1. `python -m tools.compiler C` (fichiers C dans `C/riftbound`).
2. Emscripten 5.0.3 et les en-têtes de Pyodide 314.0.8 (`xbuildenv-314.0.8.tar.bz2`). Pour chaque module :
   `emcc -O2 -g0 -w -fPIC -I INCLUDE -DNDEBUG -sSIDE_MODULE=1 -shared -sWASM_BIGINT X.c -o W/X.cpython-314-wasm32-emscripten.so`
   puis copier `__init__.py`, `agents.py` et `store.py` de `C/riftbound` dans `W`.
3. `npm pack pyodide@314.0.8` ; `python -m tools.images IMG`.
4. `python -m tools.page SORTIE W PYODIDE IMG`

Essai : `python tools/essai_jeu.py C 300`. Une partie sauvegardée se relit avec `store.replay`.
