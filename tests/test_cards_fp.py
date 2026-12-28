from tests.lab import *

MM = 'Mega-Mech'


@t('Faithful Manufactor')
def test_manuf():
    L = Lab(); L.put(MM, 0, 2); L.play('Faithful Manufactor', ('loc', 2))
    assert [o.loc for o in L.toks('Recruit')] == [2]


@t('Falling Star')
def test_fallingstar():
    L = Lab(); a = L.put(MM, 1, 1); b = L.put('Pit Rookie', 1, 2); L.play('Falling Star', a, b)
    assert a.dmg == 3 and not L.alive(b)
    L = Lab(); a = L.put('Vex, Apathetic', 1, 1); L.put('Recruit'); L.play('Falling Star', a, a)
    assert not L.alive(a) and L.spent()[1] == 4        # Deflect payé pour chaque choix


@t('Ferrous Forerunner', 'Mech')
def test_forerunner():
    L = Lab(); u = L.put('Ferrous Forerunner', 0, 2); L.g.kill([u]); L.settle()
    m = L.toks('Mech'); assert len(m) == 2 and all(x.loc == 0 and L.m(x) == 3 for x in m)


@t('Fiora, Victorious', 'Mighty', 'Shield')
def test_fiorau():
    L = Lab(); u = L.put('Fiora, Victorious', 0, 2)
    assert L.m(u) == 4 and not L.g.defl(u) and not L.g.gank(u)
    u.buff = 1; assert L.g.defl(u) == 1 and L.g.gank(u) and L.g.shield(u) == 1
    u.role = 2; assert L.m(u) == 6


@t('First Mate')
def test_mate():
    L = Lab(); u = L.put(MM, ex=1); L.play('First Mate'); assert not u.ex and L.find('First Mate').ex


@t('Fizz, Trickster')
def test_fizz():
    L = Lab(); f = L.put('Pit Rookie', 1, 2); L.tr('Hextech Ray'); L.tr('Unchecked Power')
    L.play('Fizz, Trickster', ('may', 1), f)
    assert not L.alive(f) and L.spent() == (1, 2) and L.names('trash') == ['Unchecked Power']
    assert L.g.cdef[L.g.deck[0][0]].name == 'Hextech Ray'        # recyclée


@t('Flash')
def test_flash():
    L = Lab(); a = L.put(MM, 0, 2); b = L.put(MM, 0, 3); L.play('Flash', a, b); assert a.loc == b.loc == 0
    assert L.g.bf[2].ctl == -1


@t('Forbidding Waste')
def test_waste():
    L = Lab(a='Forbidding Waste'); a = L.put(MM, 1, 2); assert L.m(a) == 8
    a.role = 2; assert L.m(a) == 6
    L.put('Recruit', 1, 2); assert L.m(a) == 8


@t('Forge of the Fluft')
def test_forge():
    L = Lab(a='Forge of the Fluft'); u = L.put('Recruit', 0, 2); v = L.put('Recruit'); e = L.eq('Long Sword', v)
    L.go(('leg', 'forge'), 0, ('target', e), ('target', u)); assert e.att == u.uid and L.g.lex[0] and L.m(v) == 1
    assert ('leg', 'forge') not in L.g.acts(0)
    L = Lab(a='Forge of the Fluft'); L.eq('Long Sword', L.put('Recruit')); L.put('Recruit', 1, 2)
    assert ('leg', 'forge') not in L.g.acts(0)       # il faut contrôler le lieu


@t('Fortified Position')
def test_fortified():
    L = Lab(a='Fortified Position'); d = L.put('Pit Rookie', 1, 2); a = L.put('Bilgewater Tracker')
    L.move(2, a, ans=[('target', d)]); assert L.alive(d) and not L.alive(a)      # 2+2 = 4 contre 3
    assert d.ts == 0


@t('Frozen Fortress')
def test_fortress():
    L = Lab(a='Frozen Fortress'); d = L.put('Recruit', 1, 2); e = L.put('Recruit', 1, 1); p = L.g.pts[1]
    L.next(1); assert not L.alive(d) and L.alive(e) and L.g.pts[1] == p       # avant la marque


@t('Get Excited!')
def test_excited():
    L = Lab(); u = L.put(MM, 1, 2); L.hand('Sky Splitter'); L.play('Get Excited!'); assert not L.alive(u)
    L = Lab(); u = L.put(MM, 1, 2); L.hand('Gust'); L.play('Get Excited!'); assert u.dmg == 1


@t('Gloomist')
def test_vexleg():
    L = Lab(); L.put(MM, 0, 2); L.put(MM, 0, 3); L.next(1); h = L.nh()
    L.ans(('may', 1), ('may', 1)); L.next(0); assert L.nh() == h + 2 and L.g.lex[0] and L.g.pts[0] == 2


@t('Glorious Executioner', 'Combat')
def test_dravenleg():
    L = Lab(legs=('Glorious Executioner', 'Gloomist')); a = L.put(MM); L.put('Recruit', 1, 2); L.move(2, a)
    assert L.nh() == 1 and L.g.pts[0] == 1
    # défenseur vainqueur aussi ; égalité avec survivants des deux côtés : personne ne gagne
    L = Lab(legs=('Gloomist', 'Glorious Executioner')); a = L.put('Recruit'); L.put(MM, 1, 2); L.move(2, a)
    assert L.nh(1) == 1
    L = Lab(legs=('Glorious Executioner', 'Glorious Executioner')); a = L.put(MM); b = L.put('Astral Heron', 1, 2)
    b.stun = 1; b.tm = 5; L.move(2, a); assert L.alive(a) and L.alive(b) and a.loc == 0 and L.nh() == L.nh(1) == 0


@t('Grand Duelist')
def test_fioraleg():
    L = Lab(legs=('Grand Duelist', 'Gloomist')); u = L.put('Fiora, Victorious'); r = len(L.g.rdeck[0])
    L.play('Call to Glory', ('may', 1)); assert len(L.g.rdeck[0]) == r - 1 and L.g.lex[0] and sum(L.g.exh[0]) == 4
    L = Lab(legs=('Grand Duelist', 'Gloomist')); L.play(MM); assert not any(k == 'may' for _, k, _ in L.asked)


@t('Guards!')
def test_guards():
    L = Lab(); L.play('Guards!', ('may', 1)); s = L.toks('Sand Soldier'); assert not s[0].ex and L.spent() == (3, 1)
    L = Lab(); L.put(MM, 0, 2); L.hide('Guards!', 2); L.play('Guards!', frm='fd')
    s = L.toks('Sand Soldier'); assert s[0].loc == 2 and s[0].ex


@t('Gust')
def test_gust():
    L = Lab(); a = L.put('Bilgewater Tracker', 1, 2); L.put(MM, 1, 2); L.put('Recruit', 1, 1); L.play('Gust')
    assert not L.alive(a) and L.names('hand', 1) == ['Bilgewater Tracker']


@t('Gutter Guardian')
def test_gutter():
    L = Lab(); L.hand('Tideturner')
    L.g.agents[0] = lambda g, p, k, o, it: 0 if k == 'showoff' else L.agent(g, p, k, o, it)
    L.play('Gutter Guardian'); assert L.g.ppw[0][6] == 1
    L = Lab(); L.play('Gutter Guardian'); assert L.g.ppw[0][6] == 0
    L.next(1); assert L.g.ppw[0][6] == 0


@t('Hall of Legends', 'Conquer')
def test_hall():
    L = Lab(); u = L.put(MM); L.g.lex[0] = 1; L.move(2, u, ans=[('may', 1)])
    assert not L.g.lex[0] and L.spent()[0] == 1 and L.g.pts[0] == 1 and L.g.bf[2].ctl == 0


@t('Hand Hammer')
def test_hammer():
    L = Lab(); u = L.put('Recruit', 0, 2); L.eq('Hand Hammer', u); assert L.m(u) == 2
    v = L.put('Recruit', 0, 2); assert L.m(u) == 4
    L.put('Recruit', 0, 2); assert L.m(u) == 2


@t('Heart of the Tempest', 'Empower')
def test_kennenleg():
    L = Lab(legs=('Heart of the Tempest', 'Gloomist')); u = L.put('Recruit'); L.play('Dredge Up'); assert not L.g.lemp[0]
    L.play('Dredge Up', frm='trash'); assert L.g.lemp[0]
    L.go(('leg', 'kennen')); assert u.ta == 2 and L.g.lex[0] and not L.g.lemp[0]


@t('Hextech Ray')
def test_ray():
    L = Lab(); a = L.put('Bilgewater Tracker', 1, 1); assert not L.can('Hextech Ray')
    b = L.put('Bilgewater Tracker', 1, 2); L.play('Hextech Ray'); assert L.alive(a) and not L.alive(b)


@t('Hidden Blade')
def test_blade():
    L = Lab(); u = L.put('Recruit', 0, 2); L.play('Hidden Blade'); assert not L.alive(u) and L.nh() == 2
    # Smite puis Hidden Blade : l'unité est bannie, pas de pioche
    L = Lab(); u = L.put(MM, 0, 2); L.play('Smite', u); L.play('Hidden Blade', u)
    assert L.names('ban') == [MM] and L.nh() == 0


@t("Hunters' Circle")
def test_circle():
    L = Lab(a="Hunters' Circle"); L.put(MM, 0, 2); L.play('Pit Rookie', ('loc', 2)); assert L.spent()[0] == 1
    L.play('Pit Rookie', ('loc', 2)); assert L.spent()[0] == 3


@t('Hunting Blind')
def test_blind():
    L = Lab(); me = L.put(MM, 0, 2); foe = L.put('Recruit', 1, 1)
    L.play('Hunting Blind', ('loc', 2), ('may', 1), foe); assert not L.alive(foe) and L.alive(me)
    assert L.g.shield(me) == 2; me.role = 2; assert L.m(me) == 10


@t('Hush')
def test_hush():
    L = Lab(); u = L.put(MM, 1, 2); L.hand('Hush', 1); L.play('Rebuke', ('react', 'Hush', 1)); assert L.alive(u)
    L.hand('Hush', 1); L.asked.clear(); L.play('Hextech Ray'); assert not any(k == 'react' for _, k, _ in L.asked)


@t('Hwei, Brooding Painter')
def test_hwei():
    for c, chk in (('Gust', lambda L, h: L.nh() == 2), ('Long Sword', lambda L, h: sum(L.g.exh[0]) == 1),
                   ('Pit Rookie', lambda L, h: L.m(h) == 8)):
        L = Lab(); h = L.put('Hwei, Brooding Painter'); L.hand(c); L.g.exh[0][0] = 3; L.g.rdy[0][0] -= 3
        L.move(2, h, ans=[('discard', c)]); assert L.names('trash') == [c] and chk(L, h), c


@t('Illaoi, Prophet of the Great Kraken', 'Tentacle')
def test_illaoi():
    L = Lab(); L.play('Illaoi, Prophet of the Great Kraken'); i = L.find('Illaoi, Prophet of the Great Kraken')
    assert L.m(i) == 5 and len(L.toks('Tentacle')) == 1
    i.ex = 0; L.move(2, i); assert L.m(i) == 6
    L.next(1); L.next(0); assert L.m(i) == 7


@t('Imperial Decree')
def test_decree():
    L = Lab(); a = L.put(MM, 1, 2); b = L.put(MM, 1, 2); L.play('Imperial Decree'); L.play('Hextech Ray', a)
    assert not L.alive(a) and L.alive(b)
    x = L.put('Recruit'); L.move(2, x); assert not L.alive(b)
    L.next(1); assert L.g.decree == -1


@t('Inferna', 'Ambush')
def test_inferna():
    L = Lab(); foe = L.put('Bilgewater Tracker', 1, 2); a = L.put('Recruit'); L.hand('Inferna')
    L.move(2, a, ans=[('focus', 'Inferna', 0)])       # 1 + (1+2) = 4 >= 3
    assert not L.alive(foe) and L.g.pts[0] == 1
    # le défenseur peut aussi l'utiliser, sans bonus d'Assault
    L = Lab(); d = L.put('Recruit', 1, 2); a = L.put('Pit Rookie'); L.hand('Inferna', 1)
    L.move(2, a, ans=[('focus', 'Inferna', 1)]); assert not L.alive(a)


@t('Janna, Savior', 'Heal')
def test_janna():
    L = Lab(); u = L.put(MM, 0, 2); u.dmg = 5; v = L.put(MM, 0, 3); v.dmg = 5
    L.play('Janna, Savior', ('loc', 2)); assert u.dmg == 0 and v.dmg == 5
    L = Lab(); d = L.put('Recruit', 1, 2); a = L.put(MM); L.hand('Janna, Savior', 1)
    L.move(2, a, ans=[('focus', 'Janna, Savior', 1), ('loc', 2, 1), ('target', a, 1)])
    assert a.loc == 0 and L.alive(d) and L.g.bf[2].ctl == 1 and L.g.pts == [0, 0]


@t("Kai'Sa, Survivor")
def test_kaisau():
    L = Lab(); u = L.put("Kai'Sa, Survivor"); L.move(2, u); assert L.nh() == 1


@t('Kayle, Justified')
def test_kayle():
    L = Lab(); k = L.put('Kayle, Justified', 0, 2)
    for n in (5, 7, 9):
        L.go(('emp', k.uid)); assert L.m(k) == n
    assert ('emp', k.uid) not in L.g.acts(0) and L.g.defl(k) == 3 and L.g.gank(k) and L.spent()[0] == 9
    L.next(1); assert L.m(k) == 9


@t('Kennen, Keeper of Balance')
def test_kennenu():
    L = Lab(); f = L.put('Pit Rookie', 1, 2); k = L.put('Kennen, Keeper of Balance')
    L.move(2, k, ans=[('may', 1), ('target', f)]); assert L.alive(k) and not L.alive(f) and L.spent()[0] == 2
    L = Lab(); f = L.put(MM, 1, 1); L.play('Kennen, Keeper of Balance', ('may', 1), f); assert f.stun and L.spent()[0] == 5


@t("Kha'Zix, Mutating Horror")
def test_kha():
    L = Lab(); f = L.put('Hwei, Brooding Painter', 1, 2); k = L.put("Kha'Zix, Mutating Horror"); L.move(2, k)
    assert not L.alive(f) and L.g.xp[0] == 2 and L.alive(k)
    L = Lab(); f = L.put('Pit Rookie', 1, 2); L.put('Recruit', 1, 2); k = L.put("Kha'Zix, Mutating Horror"); L.move(2, k)
    assert L.g.xp[0] == 0


@t('Lecturing Yordle')
def test_lecturing():
    L = Lab(); L.play('Lecturing Yordle'); assert L.nh() == 1 and L.g.tank(L.find('Lecturing Yordle'))


@t('Lightning Rush')
def test_rush():
    L = Lab(); L.topdeck('Gust', 'Defy', 'Hush', 'Smite'); L.play('Lightning Rush', ('pick', 'Defy'))
    assert L.names('hand') == ['Defy'] and L.names('trash') == ['Gust', 'Hush', 'Lightning Rush']
    L.play('Lightning Rush', ('pick', 'Smite'), frm='trash'); assert 'Lightning Rush' in L.names('ban') and L.spent()[1] == 1


@t('Lingering Animus')
def test_animus():
    L = Lab(); L.play('Lingering Animus'); assert L.find('Lingering Animus').ex
    L = Lab(); L.g.kill([L.put('Long Sword')]); L.play('Lingering Animus'); assert not L.find('Lingering Animus').ex


@t('Long Sword', 'Quick-Draw')
def test_longsword():
    L = Lab(); d = L.put('Pit Rookie', 1, 2); a = L.put('Bilgewater Tracker'); L.hand('Long Sword', 1)
    L.move(2, a, ans=[('focus', 'Long Sword', 1)]); assert L.alive(d) and not L.alive(a) and L.find('Long Sword', 1).att == d.uid


@t('Maddened Marauder')
def test_marauder():
    L = Lab(); f = L.put(MM, 1, 2); L.play('Maddened Marauder'); assert f.loc == 1 and L.g.tank(L.find('Maddened Marauder'))


@t('Mega-Mech')
def test_mm():
    L = Lab(); L.play(MM); assert L.m(L.find(MM)) == 8 and L.spent() == (7, 0) and L.find(MM).ex


@t('Minefield')
def test_minefield():
    L = Lab(a='Minefield'); u = L.put(MM); L.move(2, u); assert L.names('trash') == [MM, MM]


@t('Mischievous Marai')
def test_marai():
    L = Lab(); L.put('Recruit', 0, 2); f = L.put('Pit Rookie', 1, 3); L.play('Mischievous Marai', ('loc', 2)); assert L.alive(f)
    L = Lab(); a = L.put(MM); L.put('Recruit', 1, 2); L.hide('Mischievous Marai', 2, 1); f = L.put('Pit Rookie')
    L.move(2, f, ans=[('focus', 'Mischievous Marai', 1)]); assert not L.alive(f) and len(L.toks('Recruit', 1)) == 1


@t('Monastery of Hirana')
def test_hirana():
    L = Lab(a='Monastery of Hirana'); u = L.put(MM); u.buff = 1; L.move(2, u, ans=[('may', 1)])
    assert not u.buff and L.nh() == 1
    L = Lab(a='Monastery of Hirana'); u = L.put(MM); L.move(2, u); assert not any(k == 'may' for _, k, _ in L.asked)


@t('Moonfall')
def test_moonfall():
    L = Lab(); me = L.put(MM, 0, 2); f = L.put('Pit Rookie', 1, 1); L.play('Moonfall', f)
    assert not L.alive(f) and L.alive(me) and me.dmg == 0       # 2 - 2 = 0 de Puissance


@t('Mordekaiser, Dominating')
def test_morde():
    L = Lab(); f = L.put(MM, 1, 1); L.hand('Gust'); L.play('Mordekaiser, Dominating', ('may', 1), f)
    assert not L.alive(f) and L.names('trash') == ['Gust']
    L = Lab(); f = L.put(MM, 1, 1); L.play('Mordekaiser, Dominating'); assert L.alive(f)     # main vide


@t('Mutated Mouser')
def test_mouser():
    L = Lab(); u = L.put('Mutated Mouser', 1, 2); assert L.m(u) == 1; u.role = 2; assert L.m(u) == 3 and L.g.tank(u)


@t('Not So Fast')
def test_nsf():
    L = Lab(); u = L.put('Recruit', 1, 2); L.hand('Not So Fast', 1); L.play('Hextech Ray', ('react', 'Not So Fast', 1)); assert L.alive(u)
    # contre aussi une capacité
    L = Lab(); u = L.put(MM, 1, 1); L.hand('Not So Fast', 1)
    L.play('Kennen, Keeper of Balance', ('may', 1), u, ('react', 'Not So Fast', 1)); assert not u.stun
    L = Lab(); L.hand('Not So Fast', 1); L.play('Dredge Up'); assert L.nh() == 1 and L.nh(1) == 1


@t('Noxus Hopeful', 'Legion')
def test_hopeful():
    L = Lab(); L.play('Noxus Hopeful'); assert L.spent()[0] == 4
    L.play('Noxus Hopeful'); assert L.spent()[0] == 6


@t('Pillaged Armory')
def test_armory():
    L = Lab(); u = L.put('Recruit'); L.play('Pillaged Armory', ('loc', 2)); assert u.buff and L.m(u) == 2
    v = L.put(MM); L.move(2, v, ans=[('target', v)]); assert v.buff


@t('Piltovan Guidebot')
def test_guidebot():
    L = Lab(); g = L.put('Piltovan Guidebot'); L.play(MM, ('may', 1)); assert L.m(g) == 7
    L.next(1); assert L.m(g) == 3


@t('Pit Rookie')
def test_rookie():
    L = Lab(); u = L.put('Recruit'); L.play('Pit Rookie'); assert u.buff
    L.play('Pit Rookie', u); assert L.m(u) == 2


@t('Plundering Poro')
def test_poro():
    L = Lab(); u = L.put('Plundering Poro'); L.move(2, u); assert L.toks('Gold')[0].ex


@t('Poppy, Paragon', 'Deflect')
def test_poppy():
    L = Lab(); L.g.pts[1] = 4; L.play('Poppy, Paragon'); assert L.find('Poppy, Paragon').ex
    L = Lab(); L.g.pts[1] = 5; L.play('Poppy, Paragon'); p = L.find('Poppy, Paragon'); assert not p.ex and L.g.xp[0] == 3
    L = Lab(runes=0); L.put('Poppy, Paragon', 1, 2); L.g.rdy[0] = [1, 0, 0, 0, 0, 0]; assert not L.can('Hextech Ray')
    L.g.rdy[0] = [1, 0, 1, 0, 0, 0]; assert L.can('Hextech Ray')      # Deflect payable avec tout domaine


@t('Portable Portal')
def test_portal():
    L = Lab(); u = L.put('Recruit', 0, 2, ex=1); L.play('Portable Portal', ('loc', 2), ('may', 1)); assert not u.ex and L.spent()[1] == 1
    L.move(3, u); assert u.loc == 3


@t('Punch First')
def test_punch():
    L = Lab(); u = L.put('Recruit'); L.play('Punch First'); assert L.m(u) == 6 and L.spent() == (0, 2)


@t('Pyke, Dockside Butcher')
def test_pyke1():
    L = Lab(); L.play('Pyke, Dockside Butcher', ('opt', 1)); u = L.find('Pyke, Dockside Butcher'); assert not u.ex and L.m(u) == 4
    L = Lab(); L.play('Pyke, Dockside Butcher'); u = L.find('Pyke, Dockside Butcher'); assert u.ex and L.m(u) == 2 and L.g.gank(u)


@t('Pyke, Returned')
def test_pyke2():
    L = Lab(); L.put('Pyke, Returned', 0, 2); a = L.put(MM, 1, 3); b = L.put(MM, 1, 3)
    L.play('Hidden Blade', a); assert len(L.toks('Gold')) == 1 and L.toks('Gold')[0].ex
    L.play('Hidden Blade', b); assert len(L.toks('Gold')) == 1
