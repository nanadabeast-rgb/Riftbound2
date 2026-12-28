"""Vérification des invariants de l'état (aucune carte perdue ou dupliquée, runes conservées...)."""


def check(g):
    n = len(g.cdef); seen = [0] * n
    for p in (0, 1):
        for z in (g.hand, g.deck, g.trash, g.ban):
            for i in z[p]:
                seen[i] += 1
                assert g.own[i] == p, ('zone du mauvais joueur', i)
        if g.champ[p] >= 0:
            seen[g.champ[p]] += 1
        assert len(g.rdeck[p]) + sum(g.rdy[p]) + sum(g.exh[p]) == 12, 'runes'
        assert min(g.rdy[p] + g.exh[p]) >= 0 and g.pen[p] >= 0 and min(g.ppw[p]) >= 0
        assert g.xp[p] >= 0 and g.pts[p] >= 0
    for b in g.bf[2:]:
        if b.fd:
            seen[b.fd[0]] += 1
            assert g.cdef[b.fd[0]].hidden
    for it in g.chain + g.newtr:
        if it.kind == 'card':
            seen[it.id] += 1
    for u, o in g.objs.items():
        assert u == o.uid
        if o.id >= 0:
            seen[o.id] += 1
            assert g.cdef[o.id] is o.d
        else:
            assert o.d.token
        for e in o.eq:
            assert g.objs[e].att == u and g.objs[e].loc == o.loc
        if o.att:
            assert u in g.objs[o.att].eq
        if o.d.typ == 'U':
            assert o.loc >= 2 or o.loc == o.ctl, ('unité dans la base adverse', o.d.name)
            assert o.ctl == o.own
    assert all(s == 1 for s in seen), [(g.cdef[i].name, s) for i, s in enumerate(seen) if s != 1]
    for nm, l in (('Baron Nashor', g.nbaron), ('Elder Dragon', g.nelder), ("Rek'Sai, Breacher", g.nrek),
                  ('Ezreal, Prodigy', g.nez)):
        for p in (0, 1):
            assert l[p] == sum(o.d.name == nm and o.ctl == p for o in g.objs.values()), nm
