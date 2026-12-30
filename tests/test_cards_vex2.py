"""Cartes de la nouvelle liste de Vex (30 décembre 2026)."""
from tests.lab import *

MM = 'Mega-Mech'


@t('Scuttle Crab')
def test_crab():
    L = Lab(); L.hand('Defy', 1); i = L.hide('Switcheroo', 3, 1); L.play('Scuttle Crab'); u = L.find('Scuttle Crab')
    assert L.nh() == 1 and L.m(u) == 0 and L.alive(u)
    L.g.kill([u]); L.settle(); assert L.g.xp[0] == 1 and L.g.kn[L.g.hand[1][0]] == 3 and L.g.kn[i] & 1
    # 0 de Might suffit pour conquérir
    L = Lab(); u = L.put('Scuttle Crab'); L.move(2, u); assert L.g.bf[2].ctl == 0 and L.g.pts[0] == 1


@t('Steel Paws')
def test_paws():
    L = Lab(); u = L.put('Steel Paws'); assert L.m(u) == 0 and L.g.defl(u) == 1
    L.go(('emp', u.uid)); assert L.m(u) == 7 and L.spent()[0] == 7 and ('emp', u.uid) not in L.g.acts(0)
    L.next(1); assert L.m(u) == 7                          # payé : reste renforcé
    L = Lab(runes=1); u = L.put('Steel Paws'); assert ('emp', u.uid) not in L.g.acts(0)      # 6 runes
    L = Lab(a='Risen Altar'); u = L.put('Steel Paws', 0, 2); L.go(('emp', u.uid)); assert L.spent()[0] == 6


@t('Tornado Warrior')
def test_tornado():
    L = Lab(); u = L.put('Steel Paws', 0, 2); L.hide('Tornado Warrior', 2); L.play('Tornado Warrior', u, ('may', 1), frm='fd')
    assert L.m(u) == 7; L.next(1); assert L.m(u) == 0 and u.emp == 0
    # depuis la main : aucun effet ; ailleurs : pas une cible
    L = Lab(); u = L.put('Steel Paws'); L.play('Tornado Warrior', ('loc', 0)); assert L.m(u) == 0
    L = Lab(); u = L.put('Steel Paws', 0, 3); L.hide('Tornado Warrior', 2); L.play('Tornado Warrior', frm='fd'); assert L.m(u) == 0


@t('Life from Stone')
def test_life():
    L = Lab(); assert not L.can('Life from Stone'); L.put(MM, 0, 0, 1); assert not L.can('Life from Stone')
    u = L.put('Recruit'); r = sum(L.g.exh[0]); L.play('Life from Stone'); assert u.ex and L.nh() == 1 and sum(L.g.exh[0]) == r + 2


@t('Startipped Peak')
def test_peak():
    L = Lab(a='Startipped Peak'); L.put(MM, 0, 2); L.g.agents[0] = lambda g, p, k, o, it: 1 if k == 'may' else len(o) - 1
    n = sum(L.g.rdy[0]) + sum(L.g.exh[0]); L.next(1); L.next(0); assert L.g.pts[0] == 1 and sum(L.g.rdy[0]) + sum(L.g.exh[0]) == n + 3


@t('Vilemaw')
def test_vilemaw():
    L = Lab(); u = L.put('Vilemaw', 1, 2); r = L.put('Recruit', 1, 2); a = L.put('Pit Rookie'); b = L.put(MM)
    L.g.tp = 0; L.move(2, a); assert not L.alive(a) and L.alive(r) and not r.dmg and not u.dmg      # 2 < 8 : aucun dégât
    L.move(2, b); assert L.g.bf[2].ctl == 1                # à égalité (8 contre 8), l'attaquant inflige ses dégâts
    assert not L.alive(b) and not L.alive(u) and L.alive(r)
    n = []
    for x in ('Vilemaw', MM):
        L = Lab(); L.put(x, 0, 2); L.next(1); L.next(0); n.append(L.nh())
    assert n[0] == n[1] + 1
    L = Lab(); L.put('Recruit', 0, 2); L.g.bf[2].ctl = 0; assert L.can('Vilemaw')


@t("Emperor's Divide")
def test_divide():
    L = Lab(); a = L.put(MM, 0, 2); b = L.put('Recruit', 0, 2); c = L.put(MM, 0, 3)
    L.play("Emperor's Divide", a, b); assert a.loc == b.loc == 0 and c.loc == 3
    L = Lab(); a = L.put(MM, 0, 2); c = L.put(MM, 0, 3); L.hide("Emperor's Divide", 2); L.play("Emperor's Divide", a, frm='fd'); assert a.loc == 0


@t('Tomb-Raider Barbara')
def test_barbara():
    L = Lab(); e = L.put('Long Sword', 1); L.play('Tomb-Raider Barbara', e); assert not L.alive(e)
    L = Lab(runes=1); e = L.put('Long Sword', 1); L.play('Tomb-Raider Barbara'); assert L.alive(e)     # 6 runes
