"""Cartes de la liste Kennen Mid Range (1er janvier 2027)."""
from tests.lab import *

MM = 'Mega-Mech'; KN = 'Kennen, Storm of Shuriken'


@t('Kennen, Storm of Shuriken')
def test_storm():
    L = Lab(); n = len(L.g.deck[0]); L.play(KN); assert len(L.g.deck[0]) == n - 2 and len(L.g.trash[0]) == 2
    L = Lab(); k = L.put(KN); i = L.tr('Hextech Ray'); e = L.put('Recruit', 1, 1); assert ('play', i, 'trash') not in L.g.acts(0)
    a = L.put('Recruit', 1, 3); L.move(2, k, ans=[('target', i)]); assert ('play', i, 'trash') in L.g.acts(0); r = L.spent()
    L.play('Hextech Ray', a, frm='trash'); assert i in L.g.ban[0] and not L.alive(a) and sum(L.spent()) == sum(r) + 1     # coût normal, puis bannie
    L = Lab(); k = L.put(KN); i = L.tr('Hextech Ray'); L.put('Recruit', 1, 3); L.move(2, k, ans=[('target', i)]); L.next(1); L.next(0)
    assert ('play', i, 'trash') not in L.g.acts(0)                                  # seulement ce tour


@t('Seal of Discord')
def test_seal():
    L = Lab(); L.play('Seal of Discord'); s = L.find('Seal of Discord'); r = L.spent()[1]; assert not s.ex and r == 1
    L.put(MM, 1, 2); L.play('Rebuke', L.find(MM, 1)); assert s.ex and L.spent()[1] == r + 1       # 1 des 2 puissances vient du sceau
    L.next(1); L.next(0); assert not s.ex                                           # il revient à mon tour, sans mourir
    L = Lab(runes=0); L.put('Seal of Discord'); L.put(MM, 0, 2); i = L.hand('Tideturner'); assert ('hide', i, 2) in L.g.acts(0)
    L.g.do(0, ('hide', i, 2)); assert L.find('Seal of Discord').ex


@t('Hard Bargain')
def test_bargain():
    def f(runes, paie, *a):
        L = Lab(); u = L.put('Recruit', 1, 2); L.g.rdy[0] = [runes] * 6; L.play('Falling Star', u, u, ('react', 'Hard Bargain', 1), ('rancon', paie), *a); return L, u
    L = Lab(); u = L.put('Recruit', 1, 2); L.hand('Hard Bargain', 1); L.play('Hextech Ray', u, ('react', 'Hard Bargain', 1), ('rancon', 1)); assert not L.alive(u)
    L = Lab(); u = L.put('Recruit', 1, 2); L.hand('Hard Bargain', 1); L.play('Hextech Ray', u, ('react', 'Hard Bargain', 1), ('rancon', 0)); assert L.alive(u)
    L = Lab(); u = L.put('Recruit', 1, 2); L.hand('Hard Bargain', 1); L.g.rdy[0] = [2, 0, 0, 0, 0, 0]; L.play('Hextech Ray', u, ('react', 'Hard Bargain', 1)); assert L.alive(u)


@t('Tail-Cloaked Matriarch')
def test_matriarch():
    L = Lab(); m = L.put('Tail-Cloaked Matriarch'); L.tr(MM); L.tr('Tornado Warrior'); r = L.spent()
    L.go(('emp', m.uid), 0, ('may', 1), ('target', 'Tornado Warrior')); u = L.find('Tornado Warrior'); assert u.loc == 0 and sum(L.spent()) == sum(r) + 2
    assert not any(k == 'target' and MM in [L.name(o) for o in x] for _, k, x in L.asked) and ('emp', m.uid) not in L.g.acts(0)      # coût 7 : interdit
    # Tornado Warrior la renforce gratuitement
    L = Lab(); m = L.put('Tail-Cloaked Matriarch', 0, 2); L.tr('Tideturner'); L.hide('Tornado Warrior', 2)
    L.play('Tornado Warrior', m, ('may', 1), ('may', 1), ('target', 'Tideturner'), frm='fd'); assert L.find('Tideturner').loc == 0


@t('Gust Monk')
def test_monk():
    L = Lab(); u = L.put(MM); i = L.tr('Gust', 1); L.play('Gust Monk', ('opt', 1), u, ('pick', 'Gust')); assert u.ta == 2 and i in L.g.ban[1]
    L = Lab(); u = L.put(MM); L.tr('Gust', 1); L.play('Gust Monk', ('opt', 0)); assert u.ta == 0
