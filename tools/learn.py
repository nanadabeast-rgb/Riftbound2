"""Apprend les poids de l'évaluation sur des parties jouées par le programme (il faut numpy, pour cet outil seulement).
 python -m tools.learn jouer FICHIER joueurA joueurB parties [graine]   -> parties (reprise possible)
 python -m tools.learn apprendre SORTIE DEPART|- FICHIER...              -> poids (DEPART : poids de base)
Une position par tour, au début de la phase principale ; réponse à prédire : qui a gagné.
Une partie sur dix (graine multiple de 10) sert seulement à vérifier."""
import sys, json, itertools, random
from multiprocessing import Pool
from riftbound import store
from riftbound.engine import Game, DECKS
from riftbound.value import feats, cards, NAMES

N = sorted(DECKS)


def jobs(n, s0):
    pr = list(itertools.product(N, N)); random.Random(s0).shuffle(pr)
    return [store.job(*pr[k % len(pr)], s0 + k, (k // len(pr)) % 2) for k in range(n)]


def positions(r):
    """Rejoue une partie et relève les positions."""
    g = Game.new(store.lists(r), r['seed'], first=r['first'], bfs=r['bfs'])
    g.script = list(zip(r['ch'], r['n'])); out = []; t = 0; nm = (r['a'], r['b'])
    while not g.over:
        if g.turn > t and g.ph == 5 and not g.chain and not g.newtr and not g.sd:
            t = g.turn; p = g.tp; out.append((nm[p], [float(x) for x in feats(g, p)], cards(g, p), p))
        g.step()
    return [(d, x, c, int(p == g.winner), r['seed'] % 10 == 0) for d, x, c, p in out if g.winner >= 0]


def fit(X, Y, lam, w0):
    """Régression logistique régularisée vers w0 (méthode de Newton)."""
    import numpy as np
    w = w0.copy(); L = np.diag(lam)
    for _ in range(10):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        g = X.T @ (p - Y) + lam * (w - w0); H = (X * (p * (1 - p))[:, None]).T @ X + L
        w = w - np.linalg.solve(H, g)
    return w


def loss(X, Y, w):
    import numpy as np
    p = np.clip(1 / (1 + np.exp(-X @ w)), .02, .98)
    return round(float(-(Y * np.log(p) + (1 - Y) * np.log(1 - p)).mean()), 4), round(float(((p > .5) == Y).mean()), 4)


def one(a):
    """Poids d'un deck, à partir des poids communs."""
    import numpy as np
    d, D, w, sd, prev, lc = a
    keys = sorted({k for x in D for k in x[2]}); cnt = {k: sum(k in x[2] for x in D) for k in keys}
    keys = [k for k in keys if cnt[k] >= 40]; ix = {k: i for i, k in enumerate(keys)}
    X = np.zeros((len(D), len(NAMES) + len(keys)))
    for i, x in enumerate(D):
        X[i, :len(NAMES)] = x[1]
        for k, v in x[2].items():
            if k in ix:
                X[i, len(NAMES) + ix[k]] = v
    Y = np.array([x[3] for x in D], float); te = np.array([x[4] for x in D])
    w0 = np.array([prev.get(n, 0.0) if prev else w[i] for i, n in enumerate(NAMES)] + [prev.get(k, 0.0) if prev else 0.0 for k in keys])
    v = fit(X[~te], Y[~te], np.concatenate([150 * sd ** 2, np.full(len(keys), lc)]), w0)
    return d, dict(zip(NAMES + keys, [round(float(z), 3) for z in v])), loss(X[te], Y[te], w0), loss(X[te], Y[te], v)


def learn(out, prev, files, lc=12.0):
    import numpy as np
    prev = None if prev == '-' else json.load(open(prev))
    rs = [r for f in files for r in store.load(f)]
    with Pool(4) as po:
        D = [x for d in po.map(positions, rs, 16) for x in d]
        X = np.array([x[1] for x in D]); Y = np.array([x[3] for x in D], float); te = np.array([x[4] for x in D])
        sd = X.std(0) + .05
        w0 = np.array([prev['tous'].get(n, 0.0) for n in NAMES]) if prev else np.zeros(len(NAMES))
        w = fit(X[~te], Y[~te], 20 * sd ** 2, w0)
        print(len(rs), 'parties,', len(D), 'positions ; test (perte, justesse) : poids communs', loss(X[te], Y[te], w))
        res = {'tous': dict(zip(NAMES, [round(float(v), 3) for v in w]))}
        for d, r, a, b in po.imap(one, [(d, [x for x in D if x[0] == d], w, sd, prev and prev.get(d), lc) for d in N]):
            res[d] = r; print(f'  {d:8s} avant {a} après {b}')
    json.dump(res, open(out, 'w'), indent=0, ensure_ascii=False)


if __name__ == '__main__':
    if sys.argv[1] == 'jouer':
        _, _, f, a, b, n = sys.argv[:6]
        store.run(jobs(int(n), int(sys.argv[6]) if len(sys.argv) > 6 else 0), f, [a, b])
    else:
        learn(sys.argv[2], sys.argv[3], sys.argv[4:])
