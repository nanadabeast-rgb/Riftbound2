"""Cartes de la liste de Riven (1er janvier 2027)."""
from tests.lab import *

MM = 'Mega-Mech'; RV = 'Riven, Deserter'; EX = ('The Exile', 'Gloomist')


@t('The Exile')
def test_exile():
    L = Lab(legs=EX); L.put(MM, 0, 2); L.play('Pit Rookie', ('loc', 2)); assert not L.find('Pit Rookie').ex
    L = Lab(legs=EX); L.put(MM, 0, 2); L.play('Pit Rookie', ('loc', 0)); assert L.find('Pit Rookie').ex          # à la base : épuisée
    L = Lab(); L.put(MM, 0, 2); L.play('Pit Rookie', ('loc', 2)); assert L.find('Pit Rookie').ex                  # autre légende
    L = Lab(legs=EX); L.put(MM, 0, 2); L.play('Up from the Deep', ('tokloc', 2)); assert sorted(x.ex for x in L.toks('Tentacle') if x.loc == 2)[:1] == [0]
    L = Lab(legs=EX); L.put(MM, 0, 2); L.hide('Tideturner', 2); L.play('Tideturner', frm='fd'); assert not L.find('Tideturner').ex


@t('Riven, Deserter')
def test_riven():
    L = Lab(); r = L.put(RV); a = L.put(MM, ex=1); b = L.put('Recruit'); e = L.put('Recruit', 1)
    L.go(('emp', r.uid), 0, ('fatigue', b), ('target', a)); assert b.ex and not a.ex and L.m(r) == 6 and L.spent()[0] == 0
    assert ('emp', r.uid) not in L.g.acts(0)                                       # une fois par tour
    L.move(2, a); assert L.m(r) == 7; L.g.exhaust(e); L.settle(); assert L.m(r) == 7    # unité adverse : rien
    L.next(1); L.next(0); assert L.m(r) == 5 and ('emp', r.uid) in L.g.acts(0)
    # elle peut s'épuiser elle-même pour se redresser : pas de bonus (« une autre unité »)
    L = Lab(); r = L.put(RV); L.go(('emp', r.uid), 0, ('target', r)); assert not r.ex and L.m(r) == 5
    L = Lab(); r = L.put(RV, ex=1); assert ('emp', r.uid) not in L.g.acts(0)       # personne à épuiser
    L = Lab(); r = L.put(RV); i = L.put('Reckless Innovator'); L.go(('emp', r.uid), 0, ('fatigue', i), ('target', i)); assert not i.ex and L.toks('Gold')


@t('Blade of the Exile')
def test_blade():
    L = Lab(); a = L.put(MM, 0, 2); b = L.put('Recruit'); L.play('Blade of the Exile'); e = L.find('Blade of the Exile'); m = L.m(a); r = L.spent()
    L.go(('equip', e.uid), 0, ('coutequip', 1), ('target', a), ('fatigue', b)); assert b.ex and L.m(a) == m + 3 and L.g.gank(a) and L.spent() == r
    L = Lab(); a = L.put(MM, 0, 2); e = L.put('Blade of the Exile'); r = L.spent()[1]
    L.go(('equip', e.uid), 0, ('coutequip', 0), ('target', a)); assert not a.ex and L.spent()[1] == r + 1 and e.att == a.uid
    L = Lab(runes=0); a = L.put(MM, 0, 2, 1); e = L.put('Blade of the Exile'); assert ('equip', e.uid) not in L.g.acts(0)
    b = L.put('Recruit'); L.go(('equip', e.uid), 0, ('target', a)); assert b.ex and e.att == a.uid


@t('Rakelstake')
def test_rakel():
    n = lambda L, p=0: sum(k == 'predict' and q == p for q, k, o in L.asked)
    L = Lab(a='Rakelstake'); L.put(MM, 0, 2); L.play('Pit Rookie', ('loc', 2)); assert n(L) == 1
    L.play('Pit Rookie', ('loc', 2)); assert n(L) == 1                             # une fois par tour
    L = Lab(a='Rakelstake'); L.put(MM, 0, 2); L.play('Pit Rookie', ('loc', 0)); assert n(L) == 0
    L = Lab(a='Rakelstake'); L.put(MM, 0, 2); L.play('Up from the Deep', ('tokloc', 2)); assert n(L) == 1     # un jeton est joué aussi


@t('Tasty Faefolk')
def test_faefolk():
    L = Lab(); u = L.put('Tasty Faefolk'); r = sum(L.g.rdy[0]) + sum(L.g.exh[0]); n = L.nh(); L.g.kill([u]); L.settle()
    assert L.nh() == n + 1 and sum(L.g.rdy[0]) + sum(L.g.exh[0]) == r + 2


@t('Kharox')
def test_kharox():
    L = Lab(); k = L.put('Kharox'); i = L.tr('Baron Nashor', 1); d = len(L.g.deck[1])
    L.go(('emp', k.uid), 0, ('pick', 'Baron Nashor')); b = L.find('Baron Nashor')
    assert b.ctl == 0 and b.own == 1 and len(L.g.deck[1]) == d - 3 and L.spent() == (4, 2) and ('emp', k.uid) not in L.g.acts(0)
    L.g.kill([b]); L.settle(); assert i in L.g.trash[1]                              # à sa mort, il revient à son propriétaire
    # Tornado Warrior le renforce gratuitement, le temps du tour
    L = Lab(); k = L.put('Kharox', 0, 2); L.tr('Pit Rookie', 1); L.hide('Tornado Warrior', 2)
    L.play('Tornado Warrior', k, ('may', 1), ('pick', 'Pit Rookie'), frm='fd'); assert L.find('Pit Rookie').ctl == 0
