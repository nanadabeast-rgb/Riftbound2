"""Parties au hasard entre tous les decks : cherche les plantages, états impossibles et rejouages infidèles.
Usage : python -m tests.fuzz [parties] [graine]"""
import sys, time, random, traceback, collections
from multiprocessing import Pool
from riftbound.engine import Game, DECKS
from riftbound.check import check

N = sorted(DECKS)


def rand_agent(rng):
    def f(g, p, kind, opts, it):
        n = len(opts)
        if kind in ('main', 'react', 'focus') and rng.random() < (.05 if kind == 'main' else .4):
            return n - 1
        return rng.randrange(n)
    return f


def deck(n, rng):
    """Deck avec une partie du side, pour que les cartes de side soient aussi éprouvées."""
    d = {k: v for k, v in DECKS[n].items()}
    m = [c for c, k in d['main'].items() for _ in range(k)]
    s = [c for c, k in d['side'].items() for _ in range(k)]
    rng.shuffle(m); rng.shuffle(s)
    k = rng.randrange(len(s) + 1)
    d['main'] = dict(collections.Counter(m[k:] + s[:k])); d['name'] = n
    return d


def one(seed):
    rng = random.Random(seed)
    a, b = rng.choice(N), rng.choice(N)
    ds = [deck(a, rng), deck(b, rng)]
    log = []
    ag = rand_agent(rng)
    g = Game.new(ds, seed, agents=[ag, ag], log=log)
    st = 0
    try:
        while not g.over:
            if st % 7 == 0:
                g = swap(g)
            g.step(); st += 1
            check(g)
            assert st < 20000, 'boucle infinie'
        # rejouage exact à partir de la graine et des choix
        r = Game.new(ds, seed, agents=None, log=(l2 := []))
        r.script = list(g.choices); r.run()
        assert l2 == log and r.pts == g.pts
    except Exception as e:
        return seed, a, b, traceback.format_exc(), log[-12:]
    return seed, a, b, None, (g.turn, len(g.choices), g.endreason, st, log if seed < 0 else None,
                              {x.split(' joue ')[1].split(' [')[0].split(' (')[0].split(' →')[0].split(' +')[0].split(' sur ')[0]
                               for x in log if ' joue ' in x})


def swap(g):
    """Continue sur un clone : prouve que l'état est complet."""
    n = g.clone(); n.log = g.log; n.choices = g.choices
    return n


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    s0 = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    t = time.time(); bad = collections.OrderedDict(); T = []; played = collections.Counter(); why = collections.Counter()
    with Pool(4) as po:
        for s, a, b, err, x in po.imap_unordered(one, range(s0, s0 + n), 5):
            if err:
                bad.setdefault(err.strip().split('\n')[-1][:150], []).append((s, a, b, err, x))
            else:
                T.append(x); why[x[2]] += 1
                played.update(x[5])
    for k, l in bad.items():
        print('ERREUR', len(l), 'fois :', k); print(l[0][3][-1500:]); print(l[0][:3]); print('\n'.join(l[0][4]))
    if T:
        print(f'{len(T)} parties correctes, {time.time() - t:.1f}s, tours {sum(x[0] for x in T) / len(T):.1f}, '
              f'choix {sum(x[1] for x in T) / len(T):.0f}, étapes {sum(x[3] for x in T) / len(T):.0f}, fins {dict(why)}')
        from riftbound.cards import CARDS
        print('jamais jouées :', [c for c, d in CARDS.items() if d.typ in 'USG' and c not in played])
    sys.exit(bool(bad))
