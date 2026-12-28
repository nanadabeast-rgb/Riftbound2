"""Mesure le mulligan par simulation : des cartes sont rendues AU HASARD (0, 1 ou 2), puis la partie est jouée.
La régression donne, pour chaque deck, en premier et en second, l'effet de garder chaque carte plutôt que de la rendre.
 python -m tools.mulligan jouer FICHIER joueur parties [graine]
 python -m tools.mulligan bilan SORTIE FICHIER...     (il faut numpy)"""
import sys, json, os, random
from multiprocessing import Pool
from riftbound import store
from riftbound.engine import Game, DECKS
from riftbound.agents import make

N = sorted(DECKS)


class Hasard:
    """Joueur normal, sauf que son mulligan est tiré au hasard."""
    def __init__(s, a, r):
        s.a, s.k, s.r, s.keep = a, r.choice((0, 1, 1, 2, 2)), r, getattr(a, 'keep', False)

    def __call__(s, g, p, kind, opts, it):
        if kind == 'mulligan':
            if len(it) >= s.k:
                return len(opts) - 1
            return s.r.randrange(len(opts) - 1)
        return s.a(g, p, kind, opts, it)


def block(a):
    s0, n, ag = a; out = []
    for s in range(s0, s0 + n):
        r = random.Random(s); A, B = r.sample(N, 2); j = store.job(A, B, s, s % 2)
        g = Game.new(store.lists(j), s, first=s % 2, agents=[Hasard(make(ag, s * 2 + k), r) for k in (0, 1)])
        g.keep = ag != 'simple'; h = [g.hand[p][:] for p in (0, 1)]; g.step()
        x = [[[g.cdef[i].name, int(i in g.hand[p])] for i in h[p]] for p in (0, 1)]; g.run()
        if g.winner >= 0:
            for p, d in ((0, A), (1, B)):
                out.append([d, (B, A)[p], int(s % 2 == p), x[p], int(g.winner == p)])
    return s0, out


def play(path, ag, n, s0=0):
    st = 250 if ag == 'simple' else 8
    done = {json.loads(l)[0] for l in open(path)} if os.path.exists(path) else set()
    with Pool(4) as po, open(path, 'a') as f:
        for r in po.imap(block, [(s, st, ag) for s in range(s0, s0 + n, st) if s not in done]):
            f.write(json.dumps(r, ensure_ascii=False) + '\n'); f.flush()


def bilan(out, files):
    import numpy as np
    D = [x for f in files for l in open(f) for x in json.loads(l)[1]]; res = {}
    for d in N:
        for deb in (1, 0):
            R = [x for x in D if x[0] == d and x[2] == deb]
            C = sorted({c for x in R for c, _ in x[3]}); ix = {c: i for i, c in enumerate(C)}; n = len(C); m = len(N)
            # colonnes : adversaire | carte vue | carte gardée
            X = np.zeros((len(R), m + 2 * n)); Y = np.array([x[4] for x in R], float)
            for i, x in enumerate(R):
                X[i, N.index(x[1])] = 1
                for c, k in x[3]:
                    X[i, m + ix[c]] += 1; X[i, m + n + ix[c]] += k
            L = np.diag([1.0] * m + [30.0] * n + [30.0] * n); A = np.linalg.inv(X.T @ X + L)
            w = A @ (X.T @ Y); s = (Y - X @ w).std()
            res.setdefault(d, {})[str(deb)] = {c: [round(100 * float(w[m + n + i]), 1), round(196 * s * float(A[m + n + i, m + n + i]) ** .5, 1)]
                                               for c, i in ix.items()}
    json.dump(res, open(out, 'w'), indent=0, ensure_ascii=False); return res


if __name__ == '__main__':
    if sys.argv[1] == 'jouer':
        play(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 0)
    else:
        for d, v in bilan(sys.argv[2], sys.argv[3:]).items():
            for deb in ('1', '0'):
                l = sorted(v[deb].items(), key=lambda t: -t[1][0])
                print(d, 'premier' if deb == '1' else 'second', ' '.join(f'{c}:{a:+.0f}±{e:.0f}' for c, (a, e) in l))
