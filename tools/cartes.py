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


def bilan(files):
    """Effet d'un exemplaire de chaque carte dans la liste : en général, et contre chaque adversaire
    (moyenne pondérée entre l'effet général et l'effet mesuré dans ce seul matchup)."""
    import numpy as np
    R = {}
    for f in files:
        for l in open(f):
            (A, B, _), g = json.loads(l)
            for ma, mb, w, fi in g:
                R.setdefault((A, B), []).append((ma, w == 0, fi == 0)); R.setdefault((B, A), []).append((mb, w == 1, fi == 1))

    def reg(X, Y, l, w0=None):
        w0 = np.zeros(X.shape[1]) if w0 is None else w0
        A = np.linalg.inv(X.T @ X + np.diag(l)); w = w0 + A @ (X.T @ (Y - X @ w0)); s = (Y - X @ w).std()
        return w, s * np.diag(A) ** .5
    res = {}
    for d in N:
        cs = sorted(pool(d)); X = {}; Y = {}
        for o in N:
            r = R.get((d, o))
            if r:
                X[o] = np.array([[1, x[2]] + [x[0].get(c, 0) for c in cs] for x in r], float); Y[o] = np.array([x[1] for x in r], float)
        ops = list(X); m = len(ops)
        G = np.vstack([np.hstack([np.eye(m)[[i] * len(Y[o])], X[o][:, 1:]]) for i, o in enumerate(ops)])
        mu = G[:, m:].mean(0); G[:, m:] -= mu
        w, se = reg(G, np.concatenate([Y[o] for o in ops]), [1e-3] * m + [1] + [50.0] * len(cs))
        res[d] = {'tous': {c: [round(100 * w[m + 1 + i], 2), round(196 * se[m + 1 + i], 2)] for i, c in enumerate(cs)}}
        for o in ops:
            Z = X[o].copy(); Z[:, 1:] -= Z[:, 1:].mean(0); y = Y[o] - Y[o].mean()
            v, sv = reg(Z, y, [1e-3, 1] + [600.0] * len(cs), np.concatenate([[0], w[m:]]))
            res[d][o] = {c: [round(100 * v[2 + i], 2), round(196 * sv[2 + i], 2)] for i, c in enumerate(cs)}
    json.dump(res, open(OUT, 'w'), indent=0, ensure_ascii=False)
    return res


OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'valeurs.json')


def plans(res, k=5, mini=1.0):
    """Side : jusqu'à k échanges, les plus rentables d'abord, seulement si le gain estimé dépasse mini points."""
    out = {}
    for d in N:
        for o in N:
            if o == d:
                continue
            v = {c: x[0] for c, x in res[d][o].items()}; deck = dict(DECKS[d]['main']); side = dict(DECKS[d]['side']); pl = []
            for _ in range(k):
                a = min((c for c in deck if deck[c]), key=v.get); b = max((c for c in side if side[c] and c != a), key=v.get)
                if v[b] - v[a] < mini:
                    break
                deck[a] -= 1; side[b] -= 1; pl.append([a, b])
            out.setdefault(d, {})[o] = pl
    return out


def essai(a):
    """Le plan de side du deck d contre o, comparé à la liste de départ, sur les mêmes graines."""
    d, o, pl, s0, n, ag = a; r = [0, 0]
    for k in range(s0, s0 + n):
        for i, q in enumerate(([], pl)):
            j = store.job(d, o, k, k % 2, None, [store.swap(DECKS[d], q), DECKS[o]]); j['ag'] = [ag, ag]; r[i] += store.play(j)['w'] == 0
    return d, o, r, n


if __name__ == '__main__':
    if sys.argv[1] == 'bilan':
        V = bilan(sys.argv[2:])
        for d in N:
            print(d, ' '.join(f'{c}:{a:+.1f}' for c, (a, e) in sorted(V[d]['tous'].items(), key=lambda t: -t[1][0])))
    if sys.argv[1] == 'side':        # side SORTIE joueur parties
        P = plans(json.load(open(OUT))); n = int(sys.argv[4]); st = max(1, n // 8); T = {}
        with Pool(4) as po:
            for d, o, r, m in po.imap_unordered(essai, [(d, o, P[d][o], 5 * 10 ** 8 + s, st, sys.argv[3]) for d in N for o in N if o != d and P[d][o] for s in range(0, n, st)]):
                z = T.setdefault((d, o), [0, 0, 0]); z[0] += r[0]; z[1] += r[1]; z[2] += m
        tot = [0, 0, 0]; out = {}
        for (d, o), (x, y, m) in sorted(T.items()):
            gain = 100 * (y - x) / m; ok = gain > 0; tot = [tot[0] + x, tot[1] + y, tot[2] + m]
            out.setdefault(d, {})[o] = P[d][o] if ok else []
            print(f'{d} contre {o} : {100 * x / m:.0f} -> {100 * y / m:.0f} {"" if ok else "(refusé)"}', '; '.join(f'-{a} +{b}' for a, b in P[d][o]))
        print('total', [round(100 * t / tot[2], 1) for t in tot[:2]], tot[2]); json.dump(out, open(sys.argv[2], 'w'), indent=0, ensure_ascii=False)
    if sys.argv[1] == 'jouer':
        play(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 0)
