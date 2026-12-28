"""Essais de cartes : la liste changée contre la liste d'origine, mêmes graines, mêmes adversaires.
 python -m tools.echanges DECK joueur parties_par_adversaire "sort>entre;sort>entre" ["autre essai" ...]"""
import sys
from multiprocessing import Pool
from riftbound import store
from riftbound.engine import DECKS


def one(a):
    d, o, s, pl, ag = a; j = store.job(d, o, s, s % 2, None, [store.swap(DECKS[d], pl), DECKS[o]]); j['ag'] = [ag, ag]
    return o, store.play(j)['w'] == 0


def main(d, ag, n, tests):
    opp = [o for o in sorted(DECKS) if o != d]; base = None
    with Pool(4) as po:
        for t in [''] + tests:
            pl = [x.split('>') for x in t.split(';') if x]; T = {}; W = []
            for o, w in po.imap(one, [(d, o, 8 * 10 ** 8 + i, pl, ag) for i in range(n) for o in opp], 4):
                T.setdefault(o, []).append(w); W.append(w)
            m = len(W); p = 100 * sum(W) / m
            if base is None:
                base = W; print(f'liste d\'origine : {p:.1f} % ± {98 / m ** .5:.1f}', end=' ')
            else:
                D = [int(x) - int(y) for x, y in zip(W, base)]; g = sum(D) / m; se = (sum((x - g) ** 2 for x in D) / m / m) ** .5
                print(f'{t} : {p:.1f} %, gain {100 * g:+.1f} ± {196 * se:.1f}', end=' ')
            print(' '.join(f'{o}:{100 * sum(x) / len(x):.0f}' for o, x in T.items()), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:])
