"""Juge une décision : depuis ce moment, la partie est finie de nombreuses fois par les joueurs avancés, avec chaque option.
Les cartes cachées sont redistribuées à chaque fois. Les deux options reçoivent les mêmes mondes.
 python -m tools.rejuger DECK_A DECK_B graine premier tour joueur type numero essais optionA optionB"""
import sys
from multiprocessing import Pool
from riftbound import store
from riftbound.engine import Game
from riftbound.agents import make


POS = None          # transmis aux processus par fork


def position(a, b, s, f, t, p, kind, k):
    """Rejoue la partie jusqu'au k-ième choix de ce type du joueur p pendant le tour t."""
    j = store.job(a, b, s, f); A = [make('mc', s * 2 + i) for i in (0, 1)]; out = []; n = [0]

    def ag(g, q, kd, opts, it):
        if g.turn == t and q == p and kd == kind and not out:
            if n[0] == k:
                out.append((g.safe.clone(), g.kn, [(i, m) for i, m, _, _ in g.since], list(opts),
                            [f'{o[0]}{" " + g.cdef[o[1]].name if o[0] in ("play", "hide") else " " + str(o[1:]) if len(o) > 1 else ""}' for o in opts]))
            n[0] += 1
        return A[q](g, q, kd, opts, it)
    g = Game.new(store.lists(j), s, first=f, agents=[ag, ag]); g.keep = True
    while not out and not g.over:
        g.step()
    return out[0]


def one(a):
    p, sd, i, ag = a; pos = POS; g = pos[0].clone()
    g.determinize(p, sd * 7919 + 13, pos[1]); g.choices = []; g.log = None; g.keep = True
    g.agents = [make(ag, sd * 2 + k) for k in (0, 1)]; g.script = pos[2] + [(i, len(pos[3]))]
    try:
        g.run(); return sd, i, int(g.winner == p)
    except Exception as e:
        return sd, i, None if 'replay' in str(e) else repr(e)


def main(a, b, s, f, t, p, kind, k, n, oa, ob):
    global POS
    POS = pos = position(a, b, int(s), int(f), int(t), int(p), kind, int(k)); print(list(enumerate(pos[4])))
    R = {}
    with Pool(4) as po:
        for sd, i, w in po.imap_unordered(one, [(int(p), x, i, 'mc:n=4,rep=2') for x in range(int(n)) for i in (int(oa), int(ob))]):
            R.setdefault(sd, {})[i] = w
    bad = {str(v) for r in R.values() for v in r.values() if isinstance(v, str)}
    if bad:
        print(bad)
    P = [(r[int(oa)], r[int(ob)]) for r in R.values() if all(isinstance(v, int) for v in r.values())]; m = len(P)
    D = [x - y for x, y in P]; g = sum(D) / m; se = (sum((d - g) ** 2 for d in D) / m / m) ** .5
    print(f'{pos[4][int(oa)]} : {100 * sum(x for x, _ in P) / m:.1f} % ; {pos[4][int(ob)]} : {100 * sum(y for _, y in P) / m:.1f} % ; écart {100 * g:+.1f} ± {196 * se:.1f} ({m} mondes)')


if __name__ == '__main__':
    main(*sys.argv[1:12])
