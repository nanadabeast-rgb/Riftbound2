"""Corrige les notes du joueur simple avec ce qu'il a appris des parties du joueur avancé (tools/imiter.py, data/imite.json).
Pour chaque coup possible, une liste de mots décrit le coup et la situation ; chaque mot a un poids appris."""
import json, os
from .cards import CARDS

BAS = -8.0        # en dessous, le joueur simple juge le coup impossible
PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'imite.json')


def situation(g, p, kind):
    """Mots communs à tous les coups d'une décision."""
    q = 1 - p; e = g.pen[p] + sum(g.rdy[p]); a = g.pts[p]; b = g.pts[q]; t = g.turn
    mi = ad = 0
    for l in g.bfl():
        c = g.bf[l].ctl
        if c == p:
            mi += 1
        elif c == q:
            ad += 1
    un = [0, 0]; pr = 0
    for o in g.objs.values():
        if o.d.typ == 'U':
            un[o.ctl] += 1
            if o.ctl == p and not o.ex and o.loc < 2:
                pr += 1
    T = '0' if t < 3 else '1' if t < 5 else '2' if t < 8 else '3' if t < 12 else '4'
    c = ['T' + T, 'C%d%d' % (mi, ad), 'E%d' % min(e, 6), 'H%d' % min(len(g.hand[p]), 6), 'P' + ('7' if a >= 7 else '5' if a >= 5 else '0') + ('7' if b >= 7 else '5' if b >= 5 else '0'),
         'U%d%d' % (min(un[p], 4), min(un[q], 4)), 'R%d' % min(pr, 3), 'D%d' % (b + ad >= 8)]
    if g.chain:
        x = g.chain[-1]; m = 0
        for z in x.tg:
            for u in z:
                if u in g.objs and g.objs[u].ctl == p:
                    m = 1
        c.append('X%s%d' % (x.d.name if x.d else x.key, m) if x.ctl != p else 'Xmoi')
    if g.sd:
        l = g.sd.loc; x = y = n = m = 0
        for o in g.objs.values():
            if o.loc == l and o.d.typ == 'U':
                if o.ctl == p:
                    x += max(0, g.mt(o)); n += 1
                else:
                    y += max(0, g.mt(o)); m += 1
        c.append('S%d%s' % (g.sd.atk == p, 'v' if not m else 'n' if not n else str(max(-3, min(3, x - y)))))
        c.append('N%d%d' % (min(n, 3), min(m, 3)))
    return c, e


def mots(g, p, a, e):
    """Mots propres à un coup : famille, coup précis, puis détails."""
    k = a[0]; q = 1 - p
    if k == 'play':
        d = g.cdef[a[1]]; n = d.name; f = a[2]
        if f == 'fd':
            return 'V', 'V' + n, []
        r = e - d.E; dt = ['r%d' % max(-2, min(r, 4)), 'n%d' % min(g.np[p], 2)]
        if any(g.cdef[i].E <= r for i in g.hand[p] if i != a[1]):
            dt.append('suite')
        return 'J' + d.typ, 'J' + n, dt
    if k == 'hide':
        n = m = 0; l = a[2]
        for o in g.objs.values():
            if o.loc == l and o.d.typ == 'U' and o.ctl == p:
                n += 1; m += max(0, g.mt(o))
        return 'K', 'K' + g.cdef[a[1]].name, ['u%d' % min(n, 3), 'm%d' % min(m // 2, 5), 'e%d' % min(e, 3)]
    if k == 'move':
        l = a[1]
        if l < 2:
            return 'MB', 'MB', []
        n = m = x = y = 0
        for o in g.objs.values():
            if o.d.typ == 'U':
                if o.loc == l:
                    if o.ctl == p:
                        n += 1; m += max(0, g.mt(o))
                    else:
                        x += 1; y += max(0, g.mt(o))
        c = g.bf[l].ctl; h = g.bf[l].fd; z = 'A' if x else 'R' if c == p else 'L'
        pr = sum(max(0, g.mt(o)) for o in g.objs.values() if o.ctl == p and o.d.typ == 'U' and not o.ex and o.loc != l)
        dt = ['b' + g.bf[l].d.name, 'h%d' % (h is not None), 's%d' % (g.bf[l].scored >> p & 1)]
        if x:
            dt += ['d%d' % max(-4, min(4, pr - y)), 'x%d' % min(x, 3)]
        if n:
            dt.append('n%dm%d' % (min(n, 3), min(m // 2, 4)))
        return 'M' + z, 'M' + z, dt
    if k == 'equip':
        return 'Q', 'Q' + g.objs[a[1]].d.name, []
    return k, k, []


def traits(g, p, kind, opts, sc):
    """Liste de mots pour chaque coup, et sa note simple (None si jugé impossible)."""
    c, e = situation(g, p, kind); out = []; D = g.names[p] + '|'
    h = max(sc)
    for a, s in zip(opts, sc):
        f, n, dt = mots(g, p, a, e); k = [f, n, D + n]
        for x in dt:
            k.append(f + x); k.append(n + x)
        for x in c:
            k.append(f + x); k.append(D + n + x)
        k.append(D + n + '~' + g.names[1 - p])
        if s >= h:                      # le choix du joueur simple
            k.append('*'); k.append('*' + f); k.append('*' + n); k.append('*' + D + n)
            for x in c:
                k.append('*' + f + x)
        elif s >= BAS:
            k.append('-%d' % min(5, h - s)); k.append('-' + f + str(min(3, int(h - s))))
        if s < BAS:
            k.append('0' + f); k.append('0' + n)
        out.append(k)
    return out


def corrige(g, p, kind, opts, sc, W):
    """Nouvelles notes, dans la même échelle que les anciennes."""
    w = W[kind]; a = W['a_' + kind]; L = traits(g, p, kind, opts, sc); r = []
    for k, s in zip(L, sc):
        z = a * (s if s >= BAS else 0.0)
        for x in k:
            if x in w:
                z += w[x]
        r.append(z * W['z_' + kind])
    return r


def load(path=PATH):
    return json.load(open(path)) if os.path.exists(path) else None
