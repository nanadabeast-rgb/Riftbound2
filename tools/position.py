"""Rejoue une décision d'une partie sauvegardée jusqu'à la fin, avec chaque option, dans les mêmes mondes tirés au hasard.
 python -m tools.position FICHIER graine tour joueur type numéro mondes [joueur_des_essais]
Type : main, focus, react, target, loc... ; numéro : rang de cette décision dans le tour (0 = première)."""
import sys
from multiprocessing import Pool
from riftbound import store
from riftbound.engine import Game
from riftbound.agents import make

P = None


def trouve(r, t, p, kind, k):
    it = iter(r['ch']); n = [0]; out = []

    def nom(g, a):
        return f'{a[0]} {g.cdef[a[1]].name}' if isinstance(a, tuple) and a[0] in ('play', 'hide') else f'{g.objs[a].d.name} ({g.mt(g.objs[a])}, lieu {g.objs[a].loc})' \
            if isinstance(a, int) and a in g.objs else str(a)

    def ag(g, q, kd, o, x):
        c = next(it)
        if g.turn == t and q == p and kd == kind:
            if n[0] == k and not out:
                out.append((g.safe.clone(), g.kn[:], [(-1, 0) if z != p and y == 'mulligan' else (i, m) for i, m, z, y in g.since], [nom(g, a) for a in o], c))
            n[0] += 1
        return c
    g = Game.new(store.lists(r), r['seed'], first=r['first'], bfs=r['bfs'], agents=[ag, ag]); g.keep = True
    while not out and not g.over:
        g.step()
    return out[0]


def un(a):
    s, i, p, ag = a; g = P[0].clone(); g.determinize(p, s * 7919 + 13, P[1]); g.choices = []; g.log = None; g.keep = True
    g.script = P[2] + [(i, len(P[3]))]; g.agents = [make(ag, s * 2), make(ag, s * 2 + 1)]
    try:
        g.run(); return s, i, int(g.winner == p)
    except Exception as e:
        if str(e) == 'replay':
            return s, i, None
        raise


def main(f, seed, t, p, kind, k, n, ag='mc:n=6,rep=2'):
    global P
    r = next(r for r in store.load(f) if r['seed'] == int(seed)); p = int(p); P = trouve(r, int(t), p, kind, int(k)); N = len(P[3]); R = {}
    with Pool(4) as po:
        for s, i, w in po.imap_unordered(un, [(s, i, p, ag) for s in range(int(n)) for i in range(N)]):
            R.setdefault(s, {})[i] = w
    Q = [q for q in R.values() if None not in q.values()]; m = len(Q); c = P[4]
    for i in range(N):
        D = [q[i] - q[c] for q in Q]; a = sum(D) / m; e = sum((d - a) ** 2 for d in D) ** .5 / m
        print(f"{100 * sum(q[i] for q in Q) / m:5.1f} %  {P[3][i]}" + ('   <- coup joué' if i == c else f'   écart {100 * a:+.1f} ± {196 * e:.1f}') + f' ({m} mondes)', flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
