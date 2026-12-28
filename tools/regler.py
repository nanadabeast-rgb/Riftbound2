"""Règle le joueur simple deck par deck. Dans chaque partie, tous les réglages (seuils et envie de jouer chaque carte)
bougent un peu au hasard ; la régression dit dans quel sens chacun fait gagner. Puis on avance d'un pas et on recommence.
 python -m tools.regler parties tours     -> data/reglages.json (il faut numpy)"""
import sys, json, os, random, time
from multiprocessing import Pool
from riftbound import policy
from riftbound.engine import Game, DECKS
from riftbound.cards import CARDS

N = sorted(DECKS)
D0 = dict(pt=2, vide=1.5, risque=.5, perte=.3, gain=.3, rate=.6, garde=.4, sept=2, urgence=2, unite=1.5, uE=.25, uM=.2, reac=.6,
          fd=1, mat=1, equip=1.5, leg=2, emp=2, cache=1.2, caches=.8, sE=.35, sP=.4, bf=1, lame=1, dev=1, focus=.4, react=.4,
          contre=1, fE=.1, fP=.15, defend=.8, base=.6)
OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'reglages.json')


def keys(d):
    k = dict(D0)
    for c in DECKS[d]['main']:
        k['j:' + c] = 1.5
        if CARDS[c].typ == 'S' or CARDS[c].reaction or CARDS[c].hidden:
            k['f:' + c] = 1.0
        if CARDS[c].hidden:
            k['h:' + c] = 1.5
    return k


K = {d: keys(d) for d in N}


def seuils(x):
    return policy.Seuils({k: v + policy.BASE.get(k, 0) for k, v in x.items()})


def block(a):
    s0, n, cur = a; out = []
    for s in range(s0, s0 + n):
        r = random.Random(s); ds = r.sample(N, 2); ag = []; Z = []
        for k, d in enumerate(ds):
            z = [r.choice((-1, 0, 1)) for _ in K[d]]; x = dict(cur.get(d, {}))
            for (q, dl), v in zip(K[d].items(), z):
                x[q] = x.get(q, 0) + v * dl
            ag.append(policy.Simple(s * 2 + k, .05, seuils(x))); Z.append(z)
        g = Game.new([dict(DECKS[d], name=d) for d in ds], s, first=s % 2, agents=ag); g.choices = None; w = g.run()
        for p in (0, 1):
            out.append((ds[p], ds[1 - p], int(s % 2 == p), Z[p], int(w == p)))
    return out


def vs(a):
    s0, n, x, y = a; res = []
    for s in range(s0, s0 + n):
        r = random.Random(s); ds = [r.choice(N), r.choice(N)]
        for h in (0, 1):
            ag = [policy.Simple(s * 2 + k, .05, seuils((x if k == h else y).get(ds[k], {}))) for k in (0, 1)]
            g = Game.new([dict(DECKS[d], name=d) for d in ds], s, first=s % 2, agents=ag); g.choices = None
            res.append((ds[h], int(g.run() == h)))
    return res


def compare(po, x, y, n, s0):
    d = {}
    for l in po.imap_unordered(vs, [(s, 50, x, y) for s in range(s0, s0 + n, 50)]):
        for a, w in l:
            z = d.setdefault(a, [0, 0]); z[0] += w; z[1] += 1
    t = [sum(v[i] for v in d.values()) for i in (0, 1)]
    return f'{100 * t[0] / t[1]:.1f} % ± {98 / t[1] ** .5:.1f} ' + ' '.join(f'{k}:{100 * v[0] / v[1]:.0f}' for k, v in sorted(d.items()))


def main(n, tours):
    import numpy as np
    cur = json.load(open(OUT)) if os.path.exists(OUT) else {}; start = cur; s0 = random.randrange(10 ** 6) * 1000
    with Pool(4) as po:
        for t in range(tours):
            t0 = time.time(); D = [x for l in po.imap_unordered(block, [(s, 100, cur) for s in range(s0, s0 + n, 100)]) for x in l]
            s0 += n; new = {}
            for d in N:
                R = [x for x in D if x[0] == d]; ks = list(K[d]); m = len(N) + 1
                X = np.zeros((len(R), m + len(ks))); Y = np.array([x[4] for x in R], float)
                X[np.arange(len(R)), [N.index(x[1]) for x in R]] = 1; X[:, m - 1] = [x[2] for x in R]; X[:, m:] = [x[3] for x in R]
                A = np.linalg.inv(X.T @ X + np.eye(X.shape[1])); w = A @ (X.T @ Y); se = (Y - X @ w).std() * np.diag(A) ** .5
                z = dict(cur.get(d, {})); top = []
                for i, k in enumerate(ks):
                    T = w[m + i] / se[m + i]
                    if abs(T) > 1:                      # pas proportionnel à la confiance, au plus un cran
                        z[k] = round(z.get(k, 0) + K[d][k] * float(np.clip(T / 4, -1, 1)), 3)
                    top.append((abs(T), f'{k}{"+" if T > 0 else "-"}{100 * abs(w[m + i]):.1f}'))
                new[d] = z; print(' ', d, ' '.join(x for _, x in sorted(top, reverse=True)[:9]))
            print(f'tour {t}: nouveau contre ancien', compare(po, new, cur, 6000, 10 ** 9 + t * 10 ** 5), f'{time.time() - t0:.0f}s', flush=True); cur = new
            json.dump(cur, open(OUT + '.tmp', 'w'), indent=0, ensure_ascii=False)
        print('final contre départ', compare(po, cur, start, 12000, 2 * 10 ** 9), flush=True)


if __name__ == '__main__':
    main(int(sys.argv[1]), int(sys.argv[2]))
