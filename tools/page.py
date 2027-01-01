"""Assemble la page web jouable : moteur compilé pour le navigateur, images, affichage.
 python -m tools.page SORTIE DOSSIER_WASM DOSSIER_PYODIDE DOSSIER_IMAGES
DOSSIER_WASM contient les modules compilés avec Emscripten (voir web/README.md)."""
import base64, glob, json, os, re, shutil, sys, zipfile

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(out, wasm, pyo, img):
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out + '/py'); os.makedirs(out + '/moteur'); F = []
    for x in ('index.html', 'style.css', 'app.js', 'worker.js', 'conseils.json'):
        shutil.copy(f'{ICI}/web/{x}', out)
    for x in ('pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'pyodide-lock.json'):
        shutil.copy(f'{pyo}/{x}', out + '/py')
    # bibliothèque de Python en texte clair (l'hébergeur n'accepte pas les archives) : seulement les modules utiles
    with zipfile.ZipFile(f'{pyo}/python_stdlib.zip') as z:
        json.dump([[m, z.read(m).decode('utf8')] for m in json.load(open(ICI + '/web/modules.json'))], open(out + '/py/python.json', 'w'), ensure_ascii=False, indent=0)

    def add(src, name, vers):
        shutil.copy(src, f'{out}/moteur/{name}'); F.append({'de': 'moteur/' + name, 'vers': vers})
    for x in sorted(glob.glob(wasm + '/*.so')):
        b = os.path.basename(x); add(x, b.split('.')[0] + '.wasm', 'riftbound/' + b)
    for x in ('__init__', 'agents', 'store'):
        add(f'{wasm}/{x}.py', x.strip('_') + '.txt', f'riftbound/{x}.py')
    add(ICI + '/web/jeu.py', 'jeu.txt', 'jeu.py')
    for x in ('anciens', 'arbres', 'cards', 'decks', 'imite', 'mulligan', 'plans', 'poids', 'reglages'):
        add(f'{ICI}/data/{x}.json', x + '.json', f'data/{x}.json')
    # images en 6 paquets ; les légendes, montrées dès l'accueil, dans le premier
    from riftbound.cards import DECKS
    slug = lambda n: re.sub('[^a-z0-9]+', '-', n.lower().replace("'", '')).strip('-')
    leg = {slug(d['legend']) for d in DECKS.values()}; L = sorted((os.path.basename(x)[:-5] for x in glob.glob(img + '/*.webp')), key=lambda n: (n not in leg, n))
    n = len(leg); G = [L[:n]] + [L[n + k::5] for k in range(5)]
    for k, g in enumerate(G):
        json.dump([[n, 'data:image/webp;base64,' + base64.b64encode(open(f'{img}/{n}.webp', 'rb').read()).decode()] for n in g], open(f'{out}/images{k}.json', 'w'), indent=0)
    t = sum(os.path.getsize(f'{out}/{x["de"]}') for x in F) + os.path.getsize(out + '/py/pyodide.asm.wasm') + os.path.getsize(out + '/py/python.json')
    json.dump({'total': t, 'fichiers': F}, open(out + '/moteur.json', 'w'))
    print(out, t // 1000, 'ko à charger')


if __name__ == '__main__':
    main(*sys.argv[1:5])
