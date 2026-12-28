"""Mesure la valeur de chaque carte (principal et side) contre chaque adversaire.
Des listes de 39 cartes sont tirées au hasard parmi les 49 cartes possibles (principal + side) : la régression dit
quelles cartes font gagner plus souvent quand elles sont dans la liste.
 python -m tools.cartes jouer FICHIER joueur parties_par_matchup [graine]
 python -m tools.cartes bilan FICHIER...   -> data/valeurs.json"""
import sys, json, random, os, itertools
from multiprocessing import Pool
from riftbound import store
from riftbound.engine import DECKS

N = sorted(DECKS)
PAIRS = [(a, b) for a, b in itertools.combinations(N, 2)]


def pool(d):
    m = dict(DECKS[d]['main'])
    for k, v in DECKS[d]['side'].items():
        m[k] = m.get(k, 0) + v
    return m


def rand(d, r):
    """Liste au hasard : on enlève 10 cartes de l'ensemble."""
    l = [k for k, v in pool(d).items() for _ in range(v)]; r.shuffle(l); l = l[10:]; m = {}
    for k in l:
        m[k] = m.get(k, 0) + 1
    return dict(DECKS[d], main=m)


def block(a):
    A, B, s0, n, ag = a; out = []
    for k in range(s0, s0 + n):
        r = random.Random(k); da, db = rand(A, r), rand(B, r)
        j = store.job(A, B, k, k % 2, None, [da, db]); j['ag'] = [ag, ag]
        g = store.play(j)
        if g['w'] >= 0:
            out.append([da['main'], db['main'], g['w'], k % 2])
    return A, B, out


def play(path, ag, n, s0=0):
    st = 25 if ag == 'simple' else 5
    done = set()
    if os.path.exists(path):
        done = {tuple(json.loads(l)[0]) for l in open(path)}
    js = [(a, b, s0 + i * 1000 + k, st, ag) for k in range(0, n, st) for i, (a, b) in enumerate(PAIRS)]
    js = [j for j in js if (j[0], j[1], j[2]) not in done]
    with Pool(4) as po, open(path, 'a') as f:
        for j, r in zip(js, po.imap(block, js, 1)):
            f.write(json.dumps([[j[0], j[1], j[2]], r[2]], ensure_ascii=False) + '\n'); f.flush()


if __name__ == '__main__':
    if sys.argv[1] == 'jouer':
        play(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 0)
