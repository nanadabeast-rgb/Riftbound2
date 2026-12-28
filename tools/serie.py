"""Grande série : chaque matchup, chaque deck commence une partie sur deux. Reprise automatique.
 python -m tools.serie FICHIER joueur parties_par_matchup [bo=3] [graine=N] [seuls=A/B,C/D] [side=data/side.json]"""
import sys, json, itertools
from riftbound import store
from riftbound.engine import DECKS

N = sorted(DECKS); PAIRS = list(itertools.combinations(N, 2))


def table(rs):
    """(deck, adversaire) -> [victoires, parties] ; parties simples ou matchs."""
    T = {}
    for r in rs:
        if r['w'] < 0:
            continue
        for x, y, w in ((r['a'], r['b'], r['w'] == 0), (r['b'], r['a'], r['w'] == 1)):
            z = T.setdefault((x, y), [0, 0]); z[0] += w; z[1] += 1
    return T


def show(rs):
    T = table(rs); print('deck     ' + ' '.join(f'{x[:7]:>7s}' for x in N) + '    total')
    for a in N:
        v = [T.get((a, b), [0, 0]) for b in N]; w, n = sum(x[0] for x in v), sum(x[1] for x in v)
        print(f'{a:8s} ' + ' '.join(f'{100 * x[0] / x[1]:7.0f}' if x[1] else '      -' for x in v) + (f'   {100 * w / n:.1f} ± {98 / n ** .5:.1f} ({n})' if n else ''))


def main(path, ag, n, bo=1, graine=1000000, seuls=None, side=None):
    P = [tuple(sorted(x.split('/'))) for x in seuls.split(',')] if seuls else PAIRS; js = []
    pl = json.load(open(side)) if side else {}
    for k in range(int(n)):
        for i, (a, b) in enumerate(P):
            j = store.job(a, b, int(graine) + k * 28 + PAIRS.index((a, b)), k % 2)
            if int(bo) == 3:
                j.update(bo=3, side={a: {b: pl.get(a, {}).get(b, [])}, b: {a: pl.get(b, {}).get(a, [])}})
            js.append(j)
    store.run(js, path, [ag, ag]); show(store.load(path))


if __name__ == '__main__':
    main(*sys.argv[1:4], **dict(x.split('=', 1) for x in sys.argv[4:]))
