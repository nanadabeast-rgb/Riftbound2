"""Laboratoire : place une situation précise puis joue des actions, pour tester les cartes une à une.
Lieux : 0/1 bases, 2 champ A, 3 champ B. Le joueur 0 est actif, en phase principale."""
from riftbound.engine import Game, CARDS, TOK, DECKS, BF, DI

DONE = {}


def t(*names):
    """Associe un test à une ou plusieurs cartes / mots-clés."""
    def dec(f):
        for n in names:
            DONE.setdefault(n, []).append(f.__name__)
        return f
    return dec


class Lab:
    def __init__(s, a='Hall of Legends', b='Hall of Legends', legs=('Gloomist', 'Gloomist'), runes=9):
        d = dict(DECKS['Vex']); s.log = []
        g = s.g = Game.new([dict(d, name='A'), dict(d, name='B')], 1, first=0, bfs=[a, b], agents=[s.agent, s.agent],
                           log=s.log)
        g.hand = [[], []]; g.champ = [-1, -1]; g.leg = [CARDS[x] for x in legs]
        g.deck = [[], []]; g.trash = [[], []]
        g.cdef = []; g.own = []; g.kn = []
        for p in (0, 1):
            for _ in range(20):
                g.deck[p].append(s.new('Mega-Mech', p))
        g.turn = 5; g.tp = 0; g.ph = 5; g.tcount = [3, 3]
        g.rdy = [[runes] * 6, [runes] * 6]; g.exh = [[0] * 6, [0] * 6]
        s.q = []; s.asked = []

    def new(s, name, p):
        g = s.g; g.cdef.append(CARDS[name]); g.own.append(p); g.kn.append(0)
        return len(g.cdef) - 1

    def agent(s, g, p, kind, opts, it):
        s.asked.append((p, kind, list(opts)))
        for k, e in enumerate(s.q):
            if e[0] == kind and (len(e) < 3 or e[2] == p):
                s.q.pop(k); v = e[1]
                if isinstance(v, str) and v not in opts:       # nom de carte
                    m = [i for i, o in enumerate(opts) if s.name(o) == v]
                    assert m, (kind, v, [s.name(o) for o in opts])
                    return m[0]
                if hasattr(v, 'uid'):
                    v = v.uid
                if v not in opts and any(x[0] == kind for x in s.q):
                    return s.agent(g, p, kind, opts, it)      # réponse devenue inutile (choix unique automatique)
                assert v in opts, (kind, v, opts)
                return list(opts).index(v)
        if kind in ('react', 'focus', 'main'):
            return len(opts) - 1
        if None in opts:
            return list(opts).index(None)
        return 0

    def name(s, o):
        if isinstance(o, tuple):
            if o[0] == 'play':
                return s.g.cdef[o[1]].name
            return o[0]
        if isinstance(o, int) and 0 <= o < len(s.g.cdef):
            return s.g.cdef[o].name
        return o

    # -- mise en place
    def put(s, name, p=0, loc=None, ex=0, **kw):
        g = s.g; d = TOK.get(name) or CARDS[name]
        i = -1 if d.token else s.new(name, p)
        loc = p if loc is None else loc
        if loc >= 2 and d.typ == 'U' and g.bf[loc].ctl < 0:
            g.bf[loc].ctl = p
        o = g.enter(d, i, p, loc, 1); o.ex = ex
        if g.sd is None and loc >= 2 and not (g.has(loc, 0) and g.has(loc, 1)):
            g.bf[loc].con = -1
        for k, v in kw.items():
            setattr(o, k, v)
        return o

    def hand(s, name, p=0):
        i = s.new(name, p); s.g.hand[p].append(i); s.g.kn[i] = 1 << p
        return i

    def eq(s, name, u):
        e = s.put(name, u.ctl, u.loc); s.g.attach(e, u); e.fresh = 0
        return e

    def hide(s, name, loc, p=0):
        i = s.new(name, p); s.g.bf[loc].fd = (i, p, 1); s.g.kn[i] = 1 << p
        s.g.bf[loc].ctl = p
        return i

    def tr(s, name, p=0):
        i = s.new(name, p); s.g.trash[p].append(i)
        return i

    def topdeck(s, *names, p=0):
        """La première nommée sera piochée en premier."""
        ids = [s.new(n, p) for n in names]
        s.g.deck[p] += ids[::-1]
        return ids

    # -- actions
    def ans(s, *a):
        s.q += a
        return s

    def go(s, a, p=0, *ans):
        s.q += ans
        acts = s.g.acts(p)
        assert a in acts, (a, acts, [s.name(x) for x in acts])
        s.g.do(p, a)
        return s.settle()

    def play(s, name, *ans, p=0, frm='hand', settle=1, **kw):
        g = s.g
        z = {'hand': g.hand[p], 'trash': g.trash[p], 'champ': [g.champ[p]],
             'fd': [b.fd[0] for b in g.bf[2:] if b.fd and b.fd[1] == p]}[frm]
        i = next((i for i in z if g.cdef[i].name == name), None)
        if i is None:
            i = s.hand(name, p)
        for a in ans:
            s.q.append(a if isinstance(a, tuple) else ('target', a))
        acts = g.acts(p)
        same = [a for a in acts if a[0] == 'play' and a[2] == frm and g.cdef[a[1]].name == name]
        assert same, ('injouable', name, [s.name(x) for x in acts])
        g.do(p, same[0])
        if settle:
            s.settle()
        return s

    def can(s, name, p=0, frm='hand'):
        g = s.g
        if frm == 'hand' and not any(g.cdef[i].name == name for i in g.hand[p]):
            i = s.hand(name, p); r = s.can(name, p); g.hand[p].remove(i)
            return r
        return any(a[0] == 'play' and a[2] == frm and g.cdef[a[1]].name == name for a in g.acts(p))

    def settle(s):
        """Fait tourner le moteur jusqu'au retour à un état neutre ouvert."""
        g = s.g
        for _ in range(500):
            if g.over:
                return s
            g.cleanup()
            if not (g.newtr or g.chain or g.sd):
                g.chst = 0
            if not (g.newtr or g.chain or g.sd or any(b.con >= 0 for b in g.bf[2:])):
                return s
            g.step()
        raise AssertionError('boucle')

    def until(s, f):
        for _ in range(500):
            if f(s.g):
                return s
            s.g.step()
        raise AssertionError('jamais atteint')

    def move(s, dest, *us, ans=()):
        s.q += list(ans)
        s.q += [('mover', u.uid) for u in us]
        assert ('move', dest) in s.g.acts(us[0].ctl)
        s.g.do(us[0].ctl, ('move', dest))
        return s.settle()

    def next(s, p):
        """Passe au tour du joueur p, jusqu'à sa phase principale."""
        g = s.g; t0 = g.turn
        return s.until(lambda g: g.turn > t0 and g.tp == p and g.ph == 5 and not g.sd and not g.chain)

    # -- lectures
    def alive(s, o): return o.uid in s.g.objs
    def m(s, o): return s.g.mt(o)
    def toks(s, name, p=0): return [o for o in s.g.objs.values() if o.d.name == name and o.ctl == p]
    def names(s, z, p=0): return sorted(s.g.cdef[i].name for i in getattr(s.g, z)[p])
    def nh(s, p=0): return len(s.g.hand[p])
    def find(s, name, p=0): return next(o for o in s.g.objs.values() if o.d.name == name and o.ctl == p)
    def spent(s, p=0):
        """(énergie dépensée hors recyclage, runes recyclées)"""
        return sum(s.g.exh[p]), len(s.g.rdeck[p]) - 12
