"""Compare deux joueurs avec les mêmes decks et graines, côtés échangés.
Usage : python -m tools.duel joueurA joueurB parties [graine]"""
import sys, time, itertools
from multiprocessing import Pool
from riftbound import store
from riftbound.engine import DECKS
N = sorted(DECKS)


def one(j):
    r = store.play(j); return j['A'], r['w'], j['a'], j['b'], r['turn'] if 'turn' in r else r['turns']


def duel(A, B, n, s0=0, procs=4, decks=N):
    js = []; k = 0
    pairs = list(itertools.product(decks, decks))
    while len(js) < n:
        a, b = pairs[(k * 37 + s0) % len(pairs)]
        for side in (0, 1):             # même graine, mêmes decks, joueurs échangés
            j = store.job(a, b, s0 + k, k // 2 % 2); j['ag'] = [A, B] if side == 0 else [B, A]; j['A'] = side
            js.append(j)
        k += 1
    t = time.time(); w = 0; per = {}; T = 0
    with Pool(procs) as po:
        for side, win, a, b, tn in po.imap_unordered(one, js, 1 if n < 400 else 8):
            w += win == side; T += tn
            d = (a, b)[side]; x = per.setdefault(d, [0, 0]); x[0] += win == side; x[1] += 1
    e = 1.96 * (w / n * (1 - w / n) / n) ** .5
    print(f'{A} contre {B} : {100 * w / n:.1f} % ± {100 * e:.1f} sur {n} parties, {T / n:.1f} tours, {time.time() - t:.0f}s ;',
          ' '.join(f'{d}:{100 * x[0] // x[1]}' for d, x in sorted(per.items())), flush=True)
    return w / n


if __name__ == '__main__':
    duel(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 0)
