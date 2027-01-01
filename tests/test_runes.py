"""Payer : énergie flottante (règles 164.2 et 167) et Gold (règle 430)."""
import os, sys
from tests.lab import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web'))


@t('runes')
def test_flottante():
    """L'exemple du joueur : 5 runes, équiper Edge of Night, puis une carte à 5 énergies et 1 puissance reste jouable."""
    L = Lab(); g = L.g; g.rdy = [[0, 0, 0, 0, 5, 0], [0] * 6]; u = L.put('Mega-Mech'); e = L.put('Edge of Night'); h = L.hand('Draven, Showboat')
    g.rdy[0] = [2, 0, 0, 0, 3, 0]; a = next(x for x in g.acts(0) if x[0] == 'equip')
    L.go(a, 0, ('target', u.uid)); assert e.att == u.uid and sum(g.rdy[0]) == 4 and g.pen[0] == 1 and not sum(g.exh[0])
    assert any(x[:2] == ('play', h) for x in g.acts(0)); L.go(next(x for x in g.acts(0) if x[:2] == ('play', h)))
    assert L.find('Draven, Showboat') and g.pen[0] == 0 and sum(g.rdy[0]) == 0 and sum(g.exh[0]) == 3      # 5 - 2 recyclées
    L = Lab(); g = L.g; u = L.put('Mega-Mech'); L.put('Edge of Night'); g.rdy[0] = [0, 0, 0, 0, 5, 0]
    L.go(next(x for x in g.acts(0) if x[0] == 'equip'), 0, ('target', u.uid)); assert g.pen[0] == 1; L.next(1); assert g.pen == [0, 0]     # perdue en fin de tour


@t('runes')
def test_epuisee_dabord():
    L = Lab(); g = L.g; g.rdy[0] = [0, 0, 0, 0, 3, 0]; g.exh[0] = [0, 0, 0, 0, 2, 0]; u = L.put('Mega-Mech'); L.put('Edge of Night')
    L.go(next(x for x in g.acts(0) if x[0] == 'equip'), 0, ('target', u.uid)); assert sum(g.rdy[0]) == 3 and sum(g.exh[0]) == 1 and g.pen[0] == 0


@t('Gold')
def test_gold_avant_rune():
    """Sur la page : le Gold prêt paie avant toute rune ; un Gold épuisé ne paie pas."""
    import jeu
    for ex in (0, 1):
        L = Lab(); g = L.g; J = jeu.Jeu('Draven', 'Fiora', 1, 0, 'rapide'); u = L.put('Mega-Mech'); L.put('Boots of Swiftness'); g.rdy[0] = [0, 0, 0, 0, 5, 0]
        o = g.token(0, 'Gold', 0); o = o or L.find('Gold'); o.ex = ex; base = g.agents[0]; h = J.g.agents[0]; vus = []

        def ag(g2, p, kind, opts, it):
            if kind == 'source':
                vus.append(list(opts)); return h(g2, p, kind, opts, it)
            return base(g2, p, kind, opts, it)
        g.agents = [ag, ag]; L.go(next(x for x in g.acts(0) if x[0] == 'equip'), 0, ('target', u.uid))
        assert sum(g.rdy[0]) == (4 if ex else 5) and g.pen[0] == ex and any(x.d.name == 'Gold' for x in g.objs.values()) == bool(ex), (ex, g.rdy, vus)
