"""Apprend les poids de l'évaluation sur des parties jouées par le programme.
 python -m tools.learn jouer FICHIER joueurA joueurB parties [graine]   -> parties (reprise possible)
 python -m tools.learn apprendre SORTIE DEPART|- FICHIER...              -> poids (DEPART : poids de base)
Une position par tour, au début de la phase principale ; réponse à prédire : qui a gagné."""
import sys, json, itertools, math, random
from multiprocessing import Pool
from riftbound import store
from riftbound.engine import Game, DECKS
from riftbound.value import feats, NAMES

N = sorted(DECKS)


def jobs(n, s0):
    pr = list(itertools.product(N, N)); random.Random(s0).shuffle(pr)
    return [store.job(*pr[k % len(pr)], s0 + k, (k // len(pr)) % 2) for k in range(n)]


def positions(r):
    """Rejoue une partie et relève les positions."""
    g = Game.new(store.lists(r), r['seed'], first=r['first'], bfs=r['bfs'])
    g.script = list(zip(r['ch'], r['n'])); out = []; t = 0
    while not g.over:
        if g.turn > t and g.ph == 5 and not g.chain and not g.newtr and not g.sd:
            t = g.turn; out.append(((r['a'], r['b'])[g.tp], (r['a'], r['b'])[1 - g.tp], [float(x) for x in feats(g, g.tp)], g.tp))
        g.step()
    return r['seed'], [(a, b, x, int(p == g.winner)) for a, b, x, p in out if g.winner >= 0]


def fit(X, Y, lam, w0=None):
    """Régression logistique régularisée vers w0 (méthode de Newton)."""
    import numpy as np
    X = np.array(X); Y = np.array(Y, float); w0 = np.zeros(X.shape[1]) if w0 is None else np.array(w0)
    w = w0.copy(); L = np.diag(lam)
    for _ in range(12):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        g = X.T @ (p - Y) + L @ (w - w0); H = (X * (p * (1 - p))[:, None]).T @ X + L
        w = w - np.linalg.solve(H, g)
    return w


def loss(X, Y, w):
    import numpy as np
    p = np.clip(1 / (1 + np.exp(-np.array(X) @ w)), .02, .98); Y = np.array(Y)
    return float(-(Y * np.log(p) + (1 - Y) * np.log(1 - p)).mean()), float(((p > .5) == Y).mean())


def learn(out, prev, files):
    import numpy as np
    prev = None if prev == '-' else json.load(open(prev))
    pv = lambda k: None if prev is None else [prev[k].get(n, 0.0) for n in NAMES]
    rs = [r for f in files for r in store.load(f)]
    with Pool(4) as po:
        D = po.map(positions, rs, 16)
    tr = [x for s, d in D for x in d if s % 10]; te = [x for s, d in D for x in d if not s % 10]
    sd = np.array([x[2] for x in tr]).std(0) + .05
    lam = 20 * sd ** 2
    w = fit([x[2] for x in tr], [x[3] for x in tr], lam, pv('tous'))
    print(len(rs), 'parties,', len(tr), 'positions ; test : perte, justesse =', loss([x[2] for x in te], [x[3] for x in te], w))
    res = {'tous': dict(zip(NAMES, [round(float(v), 4) for v in w]))}
    tot = []
    for d in N:                                      # poids propres à chaque deck, proches des poids communs
        a = [x for x in tr if x[0] == d]; b = [x for x in te if x[0] == d]
        v = fit([x[2] for x in a], [x[3] for x in a], 150 * sd ** 2, w if prev is None else w + np.array(pv(d)) - np.array(pv('tous')))
        res[d] = dict(zip(NAMES, [round(float(z), 4) for z in v]))
        tot.append((loss([x[2] for x in b], [x[3] for x in b], w)[0], loss([x[2] for x in b], [x[3] for x in b], v)[0]))
    print('perte moyenne par deck : commun', round(sum(t[0] for t in tot) / 8, 4), 'propre', round(sum(t[1] for t in tot) / 8, 4))
    json.dump(res, open(out, 'w'), indent=0, ensure_ascii=False)
    print(' '.join(f'{n}={x:.2f}' for n, x in zip(NAMES, w)))


if __name__ == '__main__':
    if sys.argv[1] == 'jouer':
        _, _, f, a, b, n = sys.argv[:6]
        store.run(jobs(int(n), int(sys.argv[6]) if len(sys.argv) > 6 else 0), f, [a, b])
    else:
        learn(sys.argv[2], sys.argv[3], sys.argv[4:])
