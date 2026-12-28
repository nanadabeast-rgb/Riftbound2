from tests.lab import *

MM = 'Mega-Mech'          # 8 Might, sans texte


@t('Abandon')
def test_abandon():
    L = Lab(); u = L.put(MM, 0, 2)
    L.hand('Abandon', 1)
    L.play('Punch First', u, ('react', 'Abandon', 1))
    assert L.m(u) == 8 and L.names('hand') == ['Punch First'] and L.names('trash', 1) == ['Abandon']
    # sort joué par Flow : banni même si Abandon le renvoie
    L = Lab(); L.tr('Dredge Up'); L.hand('Abandon', 1); L.ans(('react', 'Abandon', 1))
    L.play('Dredge Up', frm='trash')
    assert L.names('ban') == ['Dredge Up'] and L.nh() == 0


@t('Against the Odds')
def test_against():
    L = Lab(); u = L.put(MM, 0, 2)
    L.g.bf[2].con = -1
    L.g.sd = None
    a = L.put('Recruit', 1, 2); b = L.put('Recruit', 1, 2)
    L.g.bf[2].con = 1
    L.hand('Against the Odds'); L.ans(('focus', 'Against the Odds', 0))
    L.until(lambda g: any('+4' in x for x in L.log))


@t('Akshan, Mischievous', 'Weaponmaster')
def test_akshan():
    L = Lab(); foe = L.put(MM, 1, 1); e = L.eq('B.F. Sword', foe)
    assert L.m(foe) == 11
    L.play('Akshan, Mischievous', ('opt', 1))
    a = L.find('Akshan, Mischievous')
    assert e.ctl == 0 and e.att == a.uid and L.m(a) == 7 and L.m(foe) == 8 and L.spent()[1] == 2
    L.g.kill([a]); L.settle()
    assert e.ctl == 1 and e.loc == 1 and not e.att
    # sans payer : rien ; Weaponmaster attache son propre équipement gratuitement
    L = Lab(); mine = L.put("Doran's Blade"); L.put('Long Sword', 1)
    L.play('Akshan, Mischievous', ('may', 1))
    a = L.find('Akshan, Mischievous')
    assert mine.att == a.uid and L.m(a) == 6 and L.spent()[1] == 0


@t("An Offer You Can't Refuse", 'Gold')
def test_offer():
    L = Lab(); L.put('Long Sword', 1)
    L.play("An Offer You Can't Refuse")
    g = L.toks('Gold', 1)
    assert len(g) == 1 and g[0].ex and L.names('trash', 1) == ['Long Sword']
    # le Gold prêt paie une puissance à la place d'une rune
    L = Lab(runes=0); L.g.rdy[0][0] = 1; L.put('Gold'); foe = L.put('Recruit', 1, 2)
    L.play('Hextech Ray', ('source', 'or'))
    assert not L.toks('Gold') and L.g.exh[0][0] == 1 and not L.alive(foe)


@t('Arise!', 'Sand Soldier')
def test_arise():
    L = Lab(); L.put("Doran's Blade"); L.put("Doran's Shield"); L.put('Hand Hammer')
    L.play('Arise!')
    assert len(L.toks('Sand Soldier')) == 3 and all(L.m(o) == 2 and o.ex for o in L.toks('Sand Soldier'))
    L = Lab(); L.put("Doran's Blade"); L.put("Doran's Shield"); L.put('Hand Hammer')
    L.play('Arise!', settle=0)
    L.until(lambda g: any(i.key == 'arise2' for i in g.newtr))
    x = L.toks('Sand Soldier'); L.ans(('target', x[0]), ('target', x[1])); L.settle()
    assert sorted(o.ex for o in x) == [0, 0, 1]


@t('Ashe, Focused')
def test_ashe():
    L = Lab(); L.hand('Defy', 1); i = L.hand('Gust', 1)
    L.play('Ashe, Focused', ('snatch', 'Gust'))
    assert L.names('hand', 1) == ['Defy'] and L.names('ban', 1) == ['Gust'] and L.g.kn[i] == 3
    L.put(MM, 1, 3); L.next(1)
    assert 'Gust' in L.names('hand', 1)


@t('Astral Heron')
def test_heron():
    L = Lab(); L.put('Astral Heron', 0, 2); L.play('Pit Rookie')
    r = sum(L.g.rdy[0])
    L.play('Ferrous Forerunner')           # 6 + 1 puissance -> 4 + 0
    assert r - sum(L.g.rdy[0]) == 4 and L.spent()[1] == 0
    r = sum(L.g.rdy[0]); L.play('Ferrous Forerunner'); assert r - sum(L.g.rdy[0]) == 6
    L = Lab(); L.put('Astral Heron', 0, 0); L.play('Pit Rookie'); L.play('Ferrous Forerunner')
    assert L.spent()[1] == 1               # en base : pas de réduction


@t('Azir, Sovereign', 'Accelerate')
def test_azir():
    L = Lab(); foe = L.put('Astral Heron', 1, 2); s1 = L.put('Sand Soldier'); s2 = L.put('Recruit', 0, 3)
    L.play('Azir, Sovereign', ('accel', 1))
    a = L.find('Azir, Sovereign'); assert not a.ex and L.spent() == (4, 1)
    L.move(2, a, ans=[('target', s1), ('target', s2)])
    assert not L.alive(foe)        # 4 + 2 + 1 = 7


@t('B.F. Sword', "Doran's Blade", 'Equip')
def test_bf():
    for n, k in (('B.F. Sword', 3), ("Doran's Blade", 2)):
        L = Lab(); u = L.put('Pit Rookie', 0, 2); L.play(n); e = L.find(n)
        assert not e.att and L.m(u) == 2
        L.go(('equip', e.uid)); assert L.m(u) == 2 + k and e.loc == 2 and L.spent()[1] == 1
        assert ('equip', e.uid) not in L.g.acts(0)
        L.g.kill([u]); L.settle(); assert e.loc == 0 and not e.att and L.alive(e)


@t('Back Off', 'Stun')
def test_backoff():
    L = Lab(); u = L.put(MM, 1, 2); L.play('Back Off', u)
    assert u.stun and L.nh() == 1
    a = L.put(MM); b = L.put('Recruit'); L.move(2, a)
    assert L.alive(a) and not L.alive(u) and a.dmg == 0      # l'unité étourdie n'inflige rien
    L = Lab(); u = L.put(MM, 1, 1); f = L.put('Pit Rookie', 0, 2); L.hide('Back Off', 2)
    L.play('Back Off', frm='fd'); assert L.nh() == 0 and f.stun and not u.stun     # restreinte au lieu


@t("Bandle Scouts' Academy", 'Hidden')
def test_bandle():
    L = Lab(a="Bandle Scouts' Academy"); L.put(MM, 0, 2); i = L.hand('Tideturner')
    L.go(('hide', i, 2))
    assert len(L.toks('Gold')) == 1 and L.toks('Gold')[0].ex and L.g.bf[2].fd[0] == i and L.spent() == (0, 1)
    assert not L.can('Tideturner', frm='fd')        # pas avant le tour suivant
    assert not any(a[0] == 'hide' for a in L.g.acts(0) if a[-1] == 2)


@t('Baron Nashor', 'Baron Pit')
def test_baron():
    L = Lab(); r = L.put('Recruit', 0, 0); L.play('Baron Nashor', ('loc', 0))
    b = L.find('Baron Nashor')
    assert b.loc == 4 and L.m(b) == 12 and L.m(r) == 3 and L.g.pts[0] == 1 and L.g.bf[4].ctl == 0
    L.g.tp = 1; assert not L.can('Hidden Blade', 1)     # inciblable
    # on peut aller au Baron Pit depuis un autre champ de bataille
    L = Lab(); L.play('Baron Nashor', ('loc', 0)); u = L.put('Recruit', 0, 2); L.move(4, u); assert u.loc == 4
    # un second Baron n'y entre pas automatiquement
    L.play('Baron Nashor', ('loc', 0)); assert sorted(o.loc for o in L.toks('Baron Nashor')) == [0, 4]


@t('Battle Preparations', 'Show Off')
def test_battleprep():
    L = Lab(); u = L.put('Recruit'); L.put('Long Sword'); L.g.rdy[0] = [2, 0, 0, 0, 0, 0]
    L.g.agents[0] = lambda g, p, k, o, it: 0 if k == 'showoff' else L.agent(g, p, k, o, it)
    L.play('Battle Preparations')
    assert L.m(u) == 3 and L.g.rdy[0][0] == 2
    L = Lab(); u = L.put('Recruit'); L.g.rdy[0] = [2, 0, 0, 0, 0, 0]; L.play('Battle Preparations')
    assert L.m(u) == 3 and L.g.rdy[0][0] == 0


@t('Bedeviling Stranger')
def test_bedevil():
    L = Lab(); foe = L.put(MM, 1, 2); L.put('Recruit', 1, 2); L.put('Recruit', 1, 2)
    L.play('Bedeviling Stranger', 2, foe); assert L.alive(foe)           # 3 unités seulement
    L.put('Recruit', 1, 2); L.play('Bedeviling Stranger', 2, foe)
    assert not L.alive(foe) and L.names('hand', 1) == [MM]


@t('Bellows Breath', 'Repeat')
def test_bellows():
    L = Lab(); a = [L.put('Recruit', 1, 2) for _ in range(3)]; c = L.put('Recruit', 1, 1)
    L.play('Bellows Breath', *a); assert not any(map(L.alive, a)) and L.alive(c)
    L = Lab(); a = L.put('Pit Rookie', 1, 2); L.play('Bellows Breath', ('repeat', 1), a, a)
    assert not L.alive(a) and L.spent()[1] == 2


@t('Bilgewater Tracker')
def test_tracker():
    L = Lab(); a = L.put('Recruit', 1, 2); b = L.put('Recruit', 1, 1)
    L.play('Bilgewater Tracker', a, b); assert not L.alive(a) and not L.alive(b)


@t('Black Rose Sanctum', 'Recruit')
def test_rose():
    L = Lab(a='Black Rose Sanctum'); a = L.put(MM, 1, 2); b = L.put(MM, 1, 2)
    L.play('Hidden Blade', a); assert len(L.toks('Recruit', 1)) == 1 and L.toks('Recruit', 1)[0].loc == 1
    L.play('Hidden Blade', b); assert len(L.toks('Recruit', 1)) == 1      # première fois du tour seulement
    L = Lab(a='Black Rose Sanctum'); L.put('Recruit', 1, 2); L.play('Hidden Blade'); assert not L.toks('Recruit', 1)


@t('Blood Rush', 'Assault')
def test_bloodrush():
    L = Lab(); a = L.put('Recruit'); L.play('Blood Rush', ('repeat', 1), a, a)
    assert a.ta == 4 and L.m(a) == 1 and L.spent() == (2, 0)
    foe = L.put('Pit Rookie', 1, 2); foe.buff = 1; L.move(2, a)       # 1+4 = 5 >= 3
    assert not L.alive(foe)


@t('Boots of Swiftness', 'Ganking')
def test_boots():
    L = Lab(); u = L.put('Recruit', 0, 2); assert ('move', 3) not in L.g.acts(0)
    L.eq('Boots of Swiftness', u); assert L.m(u) == 3; L.move(3, u); assert u.loc == 3


@t('Brittle Steel', 'Flow')
def test_brittle():
    L = Lab(); g = L.put('Long Sword', 1); L.play('Brittle Steel'); assert not L.alive(g)
    g = L.put('Long Sword', 1); e, p = L.spent(); L.play('Brittle Steel', frm='trash')
    assert not L.alive(g) and L.names('ban') == ['Brittle Steel'] and L.spent()[1] == p + 1


@t('Brutalizer')
def test_brutalizer():
    L = Lab(); u = L.put('Recruit'); L.play('Brutalizer'); L.go(('equip', L.find('Brutalizer').uid))
    assert L.m(u) == 4                    # 1 + 1 + 2 ce tour
    L.next(1); assert L.m(u) == 2


@t('Call to Glory', 'Buff')
def test_calltoglory():
    L = Lab(runes=0); u = L.put('Recruit'); assert not L.can('Call to Glory')
    b = L.put('Pit Rookie'); b.buff = 1
    L.play('Call to Glory', ('spendbuff', b.uid), u); assert L.m(u) == 4 and not b.buff and L.m(b) == 2
    L = Lab(); u = L.put('Recruit'); u.buff = 1; L.play('Call to Glory'); assert u.buff and L.spent()[0] == 3


@t('Carrion Dredger', 'Hunting Dog', 'Deathknell', 'Bird')
def test_dredger():
    for n in ('Carrion Dredger', 'Hunting Dog'):
        L = Lab(); u = L.put(n, 1, 2); L.play('Hidden Blade')
        b = L.toks('Bird', 1); assert len(b) == 1 and b[0].loc == 1 and L.g.defl(b[0]) == 1 and L.nh(1) == 2


@t('Charm', 'Move')
def test_charm():
    L = Lab(); foe = L.put(MM, 1, 2); L.play('Charm', foe, 1)
    assert foe.loc == 1 and L.g.bf[2].ctl == -1
    # attirer l'ennemi chez soi : il devient l'attaquant
    L = Lab(); foe = L.put('Pit Rookie', 1, 1); me = L.put(MM, 0, 2); L.play('Charm', foe, 2)
    assert not L.alive(foe) and L.alive(me) and L.g.pts == [0, 0]


@t('Cleave')
def test_cleave():
    L = Lab(); u = L.put('Recruit'); L.play('Cleave'); f = L.put('Pit Rookie', 1, 2); f.buff = 1; L.move(2, u)
    assert u.ta == 3 and not L.alive(f)


@t('Concert Poster', 'Deploy')
def test_poster():
    L = Lab(); foe = L.put('Recruit', 1, 2)
    L.play('Concert Poster', ('loc', 2), ('may', 1)); p = L.find('Concert Poster')
    assert p.loc == 2 and len(L.toks('Recruit')) == 1 and L.g.bf[2].ctl == 1 and L.toks('Recruit')[0].loc == 0
    a = L.put(MM); L.move(2, a, ans=[('may', 1), ('may', 1)]); assert len(L.toks('Recruit')) == 2      # conquête
    L.next(1); assert L.alive(p)
    L.g.kill([a]); L.settle(); L.put(MM, 1, 2); L.g.tp = 0; L.g.ph = 5; L.next(1)
    assert not L.alive(p)                 # l'adversaire tient ici : détruite


@t('Cull the Weak')
def test_cull():
    L = Lab(); a = L.put('Recruit'); b = L.put(MM); c = L.put('Recruit', 1); d = L.put(MM, 1)
    L.play('Cull the Weak', ('cull', a.uid, 0), ('cull', d.uid, 1))
    assert [L.alive(x) for x in (a, b, c, d)] == [False, True, True, False]


@t('Daughter of the Void')
def test_kaisaleg():
    L = Lab(legs=('Daughter of the Void', 'Gloomist'), runes=0); L.g.rdy[0] = [1, 0, 0, 0, 0, 0]
    f = L.put('Pit Rookie', 1, 2); L.play('Hextech Ray', ('source', 'legende'))
    assert L.g.lex[0] and L.g.exh[0][0] == 1 and not L.alive(f)
    L = Lab(legs=('Daughter of the Void', 'Gloomist'), runes=0); L.g.rdy[0] = [0, 0, 6, 0, 0, 0]
    assert not L.can('Ferrous Forerunner')           # seulement pour les sorts


@t('Deathgrip')
def test_deathgrip():
    L = Lab(); a = L.put(MM); assert not L.can('Deathgrip'); b = L.put('Recruit')
    L.play('Deathgrip', a, b); assert not L.alive(a) and L.m(b) == 9 and L.nh() == 1


@t('Decree of Focus')
def test_dfocus():
    L = Lab(); u = L.put('Pit Rookie', 1, 2); assert not L.can('Decree of Focus')
    L.hand('Decree of Focus', 1); L.play('Hextech Ray', u, ('react', 'Decree of Focus', 1))
    assert L.alive(u) and L.m(u) == 6 and u.dmg == 3
    L = Lab(); f = L.put("Kai'Sa, Survivor", 1, 2); u = L.put('Pit Rookie'); L.hand('Decree of Focus')
    L.move(2, u, ans=[('focus', 'Decree of Focus', 0)]); assert not L.alive(f)


@t('Decree of Insight')
def test_dinsight():
    L = Lab(); u = L.put('Poppy, Paragon', 1, 2); L.put(MM, 1, 2); L.play('Decree of Insight')
    assert L.m(u) == 0 and L.alive(u) and L.spent() == (1, 0)      # Deflect ignoré, 0 Might ne tue pas


@t('Decree of Rage')
def test_drage():
    L = Lab(); u = L.put('Astral Heron', 1, 2); L.put(MM, 1, 2); L.hand('Defy', 1)
    L.play('Decree of Rage', ('react', 'Defy', 1)); assert u.dmg == 4


@t('Decree of Strength')
def test_dstrength():
    L = Lab(); L.hand(MM, 1); L.hand('Gust', 1); L.play('Decree of Strength')
    assert L.names('hand', 1) == ['Gust'] and L.g.cdef[L.g.deck[1][0]].name == MM


@t('Decree of Unity')
def test_dunity():
    L = Lab(); u = L.put('Vex, Apathetic', 1, 1); L.put(MM, 1); L.play('Decree of Unity')
    assert not L.alive(u) and L.spent()[1] == 2       # 1 + Deflect


@t('Defy')
def test_defy():
    L = Lab(); u = L.put('Recruit', 1, 2); L.hand('Defy', 1); L.play('Hextech Ray', u, ('react', 'Defy', 1))
    assert L.alive(u) and L.names('trash') == ['Hextech Ray']
    L = Lab(); u = L.put('Recruit', 1, 2); L.hand('Defy', 1); L.play('Rebuke', u)       # 2 puissances : hors limite
    assert not any(k == 'react' for _, k, _ in L.asked)


@t('Diana, Lunari')
def test_dianau():
    L = Lab(); d = L.put('Diana, Lunari'); L.topdeck(MM, 'Gust')
    L.move(2, d, ans=[('may', 1), ('predict', 1)]); assert L.names('hand') == ['Gust']
    L = Lab(); d = L.put('Diana, Lunari'); L.move(2, d); assert L.nh() == 0 and L.spent()[0] == 0


@t('Discipline')
def test_discipline():
    L = Lab(); u = L.put('Recruit'); L.play('Discipline'); assert L.m(u) == 3 and L.nh() == 1


@t("Doran's Shield", 'Tank')
def test_dshield():
    L = Lab(); a = L.put('Pit Rookie', 1, 2); b = L.put('Pit Rookie', 1, 2); L.eq("Doran's Shield", b)
    assert L.m(b) == 3 and L.g.tank(b)
    m = L.put('Bilgewater Tracker'); L.move(2, m); assert L.alive(a) and not L.alive(b)


@t('Draven, Showboat')
def test_dravenu():
    L = Lab(); u = L.put('Draven, Showboat'); L.g.pts[0] = 4; assert L.m(u) == 7


@t('Dredge Up')
def test_dredgeup():
    L = Lab(); L.play('Dredge Up'); assert L.nh() == 1 and L.names('trash') == ['Dredge Up']
    L.play('Dredge Up', frm='trash'); assert L.nh() == 2 and L.names('ban') == ['Dredge Up']


@t('Edge of Night')
def test_edge():
    L = Lab(); u = L.put('Recruit', 0, 2); L.put(MM, 0, 0); L.hide('Edge of Night', 2)
    L.play('Edge of Night', frm='fd'); e = L.find('Edge of Night')
    assert e.att == u.uid and L.m(u) == 3 and L.spent() == (0, 0)
    L = Lab(); u = L.put('Recruit'); L.play('Edge of Night'); assert not L.find('Edge of Night').att


@t('Elder Dragon')
def test_elder():
    L = Lab(); a = L.put(MM, 1, 1); b = L.put(MM, 1, 2); c = L.put(MM, 1, 2); L.play('Elder Dragon', a, b)
    assert not L.alive(a) and not L.alive(b) and L.alive(c)
    x = L.put('Recruit'); L.move(2, x); assert not L.alive(c) and not L.alive(x)     # 1 dégât suffit


@t('Emperor of the Sands')
def test_azirleg():
    L = Lab(legs=('Emperor of the Sands', 'Gloomist')); assert ('leg', 'azir') not in L.g.acts(0)
    L.play("Doran's Blade"); L.go(('leg', 'azir'), 0, ('may', 1))
    s = L.toks('Sand Soldier'); assert len(s) == 1 and s[0].loc == 0 and L.g.lex[0] and L.m(s[0]) == 4
    assert L.spent() == (3, 0)


@t('En Garde')
def test_engarde():
    L = Lab(); u = L.put('Recruit'); L.play('En Garde'); assert L.m(u) == 3
    v = L.put('Recruit'); L.play('En Garde', v); assert L.m(v) == 2


@t('Evelynn, Entrancing', 'Backline')
def test_evelynn():
    L = Lab(); foe = L.put('Recruit', 1, 1); L.put(MM, 0, 2); L.hide('Evelynn, Entrancing', 2)
    L.play('Evelynn, Entrancing', foe, ('may', 1), frm='fd'); assert not L.alive(foe)
    L = Lab(); L.put('Recruit', 1, 1); L.play('Evelynn, Entrancing'); assert not any(k == 'may' for _, k, _ in L.asked)
    # Backline : reçoit les dégâts en dernier
    L = Lab(); e = L.put('Evelynn, Entrancing', 1, 2); r = L.put('Pit Rookie', 1, 2); x = L.put('Pit Rookie'); L.move(2, x)
    assert L.alive(e) and not L.alive(r)


@t('Eye of the Herald')
def test_eye():
    L = Lab(); u = L.put('Pit Rookie'); L.eq('Eye of the Herald', u); L.move(2, u)
    r = L.toks('Recruit'); assert len(r) == 1 and r[0].loc == 2


@t('Ezreal, Prodigy')
def test_ezreal():
    L = Lab(); L.hand('Gust'); L.play('Ezreal, Prodigy'); assert L.nh() == 2 and L.names('trash') == ['Gust']
    e = L.spent(); L.play("Kai'Sa, Survivor", ('accel', 1)); assert L.spent()[1] == e[1]      # Accelerate réduit de [A]
