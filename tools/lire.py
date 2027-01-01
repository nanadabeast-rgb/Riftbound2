"""Rejoue une partie et la raconte, avec les mains en début de tour.
Usage : python -m tools.lire deckA deckB graine premier joueurA joueurB"""
import sys
from riftbound import store
from riftbound.engine import Game


def tell(r, short=True):
    log = []; g = Game.new(store.lists(r), r['seed'], first=r['first'], bfs=r['bfs'], log=log)
    g.script = list(zip(r['ch'], r['n'])); t = 0
    while not g.over:
        if g.turn > t and g.ph == 5 and not g.chain and not g.newtr and not g.sd:
            t = g.turn; p = g.tp
            log.append(f'   runes {sum(g.rdy[p])} | main : ' + ', '.join(g.cdef[i].name for i in g.hand[p]))
            for z in (p, 1 - p):
                log.append(f'   plateau {g.nm(z)} : ' + ', '.join(
                    f'{o.d.name}{"" if o.d.typ != "U" else " " + str(g.mt(o))}@{("base", "", "A", "B", "Pit")[o.loc if o.loc > 1 else 0]}{"*" if o.ex else ""}'
                    for o in g.objs.values() if o.ctl == z and not o.att))
        g.step()
    skip = ('canalise', 'recycle', 'subit', 'se résout', '→ base de')
    return [l for l in log if not short or not any(s in l for s in skip) or 'joue' in l or 'canalise' in l and 'épuisée' in l or 'regarde' in l or l.startswith('   ')]


if __name__ == '__main__':
    a, b, s, f, x, y = sys.argv[1:7]
    j = store.job(a, b, int(s), int(f)); j['ag'] = [x, y]
    r = store.play(j); print('\n'.join(tell(r)))
