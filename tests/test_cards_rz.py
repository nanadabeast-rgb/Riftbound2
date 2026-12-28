from tests.lab import *

MM = 'Mega-Mech'


@t('Rampage')
def test_rampage():
    L = Lab(); a = L.put('Pit Rookie'); f = L.put('Kai\'Sa, Survivor', 1, 1); L.play('Rampage', ('opt', 1))
    assert not L.alive(f) and not L.alive(a) and L.spent()[1] == 1       # 4 contre 4
    L = Lab(); a = L.put(MM); f = L.put('Pit Rookie', 1, 1); L.play('Rampage'); assert a.dmg == 2 and not L.alive(f)


@t('Rebuke')
def test_rebuke():
    L = Lab(); u = L.put(MM, 1, 2); e = L.eq('Long Sword', u); L.play('Rebuke')
    assert L.names('hand', 1) == [MM] and L.alive(e) and e.loc == 1 and not e.att
    # un jeton renvoyé en main disparaît
    L = Lab(); L.put('Recruit', 1, 2); L.play('Rebuke'); assert L.nh(1) == 0


@t('Reckless Innovator')
def test_innovator():
    L = Lab(); u = L.put('Reckless Innovator'); L.move(2, u); assert len(L.toks('Gold')) == 1
    L = Lab(); u = L.put('Reckless Innovator'); L.move(2, u, ans=[('mode', 1)]); assert L.nh() == 1 and L.spent()[1] == 1
    L = Lab(); L.play('Reckless Innovator'); assert not L.toks('Gold')      # entrer épuisé n'est pas « devenir épuisé »


@t("Rek'Sai, Breacher")
def test_breacher():
    L = Lab(); L.put("Rek'Sai, Breacher"); L.tr(MM); L.play('The Harrowing', ('accel', 1)); assert not L.find(MM).ex
    L.play(MM); assert not any(k == 'accel' and p != 0 for p, k, _ in L.asked) and [k for _, k, _ in L.asked].count('accel') == 1
    u = L.find("Rek'Sai, Breacher"); u.role = 1; u.loc = 2; assert L.m(u) == 4


@t('Rengar, Pouncing')
def test_rengar():
    L = Lab(); f = L.put('Bilgewater Tracker', 1, 2); a = L.put('Recruit'); L.hand('Rengar, Pouncing')
    L.move(2, a, ans=[('focus', 'Rengar, Pouncing', 0), ('loc', 2)]); r = L.find('Rengar, Pouncing')
    assert not L.alive(f) and r.loc == 2
    # le défenseur ne peut le jouer sur le champ que s'il le contrôle (règle générale), pas grâce à son texte
    L = Lab(); L.hand('Rengar, Pouncing'); f = L.put('Recruit', 1, 2); L.play('Rengar, Pouncing'); assert L.find('Rengar, Pouncing').loc == 0


@t('Repulse')
def test_repulse():
    L = Lab(); u = L.put('Recruit', 1, 2); L.put('Recruit', 1, 2); L.hand('Repulse', 1)
    L.play('Hextech Ray', u, ('react', 'Repulse', 1), ('target', u, 1)); assert L.alive(u)
    # inutilisable si le sort choisit deux unités alliées
    L = Lab(); a = L.put('Recruit', 1, 2); b = L.put('Recruit', 1, 2); L.hand('Repulse', 1)
    L.play('Bellows Breath', a, b); assert not L.alive(a) and L.nh(1) == 1


@t('Retreat')
def test_retreat():
    L = Lab(); u = L.put(MM); L.play('Retreat'); assert L.names('hand') == [MM] and len(L.g.rdeck[0]) == 11 and L.spent()[0] == 2


@t('Ride the Wind')
def test_ride():
    L = Lab(); u = L.put(MM, ex=1); L.play('Ride the Wind', 2); assert u.loc == 2 and not u.ex and L.g.pts[0] == 1


@t('Rift Herald')
def test_herald():
    L = Lab(); u = L.put('Rift Herald'); L.topdeck('Gust', 'Pit Rookie', 'Defy'); n = len(L.g.deck[0])
    L.move(2, u, ans=[('pick', 'Pit Rookie')]); assert L.names('hand') == ['Pit Rookie'] and len(L.g.deck[0]) == n - 1
    i = L.hand('Undertitan'); L.ans(('pick', 'Undertitan')); L.g.kill([u]); L.settle()
    assert L.find('Undertitan').loc == 0 and L.spent()[1] == 1 and L.spent()[0] == 0


@t("Ripper's Bay")
def test_ripper():
    L = Lab(a="Ripper's Bay"); L.put('Recruit', 1, 2); L.put(MM, 1, 2)
    L.play('Rebuke', L.toks(MM, 1)[0], ('may', 1, 1)); assert len(L.g.rdeck[1]) == 11 and sum(L.g.exh[1]) == 2


@t('Riposte')
def test_riposte():
    L = Lab(); u = L.put('Recruit', 1, 2); L.hand('Riposte', 1); L.play('Get Excited!', ('react', 'Riposte', 1))
    assert L.alive(u) and L.m(u) == 3 and L.spent(1)[1] == 2


@t('Risen Altar')
def test_altar():
    L = Lab(a='Risen Altar'); k = L.put('Kayle, Justified', 0, 2); L.go(('emp', k.uid)); assert L.spent()[0] == 2


@t('Rockfall Path')
def test_rockfall():
    L = Lab(a='Rockfall Path'); f = L.put(MM, 0, 2); L.play('Pit Rookie'); assert L.find('Pit Rookie').loc == 0
    L.play('Temporal Breach', f); assert L.names('ban') == [MM]
    L.play('Concert Poster', ('loc', 2)); assert L.find('Concert Poster').loc == 2      # les objets restent permis


@t('Ruined Monastery', 'Discard')
def test_monastery():
    L = Lab(a='Ruined Monastery'); u = L.put(MM); L.hand('Gust'); L.move(2, u, ans=[('may', 1)])
    assert L.names('trash') == ['Gust'] and sum(L.g.exh[0]) == 1 and len(L.g.rdeck[0]) == 11


@t('Sabotage')
def test_sabotage():
    L = Lab(); L.hand(MM, 1); L.hand('Gust', 1); L.play('Sabotage'); assert L.names('hand', 1) == [MM]


@t('Sacrifice')
def test_sacrifice():
    L = Lab(); u = L.put('Pit Rookie'); assert not L.can('Sacrifice'); v = L.put(MM); L.play('Sacrifice')
    assert not L.alive(v) and L.alive(u) and L.nh() == 2 and len(L.g.rdeck[0]) == 11
    # le coût est payé même si le sort est contré
    L = Lab(); v = L.put(MM); L.hand('Defy', 1); L.play('Sacrifice', ('react', 'Defy', 1)); assert not L.alive(v) and L.nh() == 0


@t('Salvage')
def test_salvage():
    L = Lab(); g = L.put('Long Sword', 1); L.play('Salvage', g); assert not L.alive(g) and L.nh() == 1
    L.play('Salvage'); assert L.nh() == 2


@t('Scorn of the Moon')
def test_dianaleg():
    L = Lab(legs=('Scorn of the Moon', 'Gloomist'), runes=0); u = L.put('Recruit'); L.hand('Stupefy')
    assert not L.can('Stupefy'); f = L.put('Pit Rookie', 1, 2)
    L.move(2, u, ans=[('focus', 'Stupefy', 0), ('target', f)]); assert L.g.lex[0] and not L.alive(f) and L.nh() == 1


@t('Seat of Power')
def test_seat():
    L = Lab(a='Seat of Power'); u = L.put(MM); L.move(2, u); assert L.nh() == 0
    L = Lab(a='Seat of Power'); u = L.put(MM); L.put(MM, 0, 3); L.move(2, u); assert L.nh() == 1


@t("Shepherd's Heirloom", 'XP')
def test_heirloom():
    L = Lab(); u = L.put('Recruit'); L.play("Shepherd's Heirloom"); assert L.g.xp[0] == 1
    L.go(('equip', L.find("Shepherd's Heirloom").uid)); assert L.g.xp[0] == 0 and L.m(u) == 3 and L.spent() == (2, 0)
    L.put("Shepherd's Heirloom"); assert not any(a[0] == 'equip' for a in L.g.acts(0))


@t('Sky Splitter')
def test_splitter():
    L = Lab(); L.put(MM); f = L.put('Hwei, Brooding Painter', 1, 2); L.play('Sky Splitter'); assert not L.alive(f) and L.spent() == (0, 1)
    L = Lab(runes=1); L.put('Recruit'); L.put(MM, 1, 2); assert not L.can('Sky Splitter'); L.g.rdy[0][0] = 2; assert L.can('Sky Splitter')


@t('Smite', 'Banish')
def test_smite():
    L = Lab(); f = L.put('Ferrous Forerunner', 1, 2); f.dmg = 3; L.play('Smite')
    assert L.names('ban', 1) == ['Ferrous Forerunner'] and not L.toks('Mech', 1)


@t('Smoke Screen')
def test_smoke():
    L = Lab(); u = L.put('Pit Rookie', 1, 1); L.play('Smoke Screen'); assert L.m(u) == 1
    L.g.dobuff(u); assert L.m(u) == 2       # la réduction est figée à -1


@t('Sneaky Deckhand')
def test_deckhand():
    L = Lab(); L.play('Sneaky Deckhand', ('loc', 2)); assert L.g.bf[2].ctl == 0 and L.g.pts[0] == 1
    L = Lab(); L.put('Recruit', 1, 2); L.put('Recruit', 1, 3); L.play('Sneaky Deckhand'); assert L.find('Sneaky Deckhand').loc == 0


@t('Soul Sword', 'Level')
def test_soulsword():
    L = Lab(); u = L.put('Recruit'); L.eq('Soul Sword', u); assert L.m(u) == 2; L.g.xp[0] = 3; assert L.m(u) == 3


@t('Soulgorger')
def test_soulgorger():
    L = Lab(); i = L.tr('Hwei, Brooding Painter'); L.play('Soulgorger', ('may', 1)); assert L.find('Hwei, Brooding Painter') and L.spent()[1] == 3


@t('Spinning Axe', 'Temporary')
def test_axe():
    L = Lab(); u = L.put('Recruit'); L.play('Spinning Axe'); a = L.find('Spinning Axe'); assert a.att == u.uid and L.m(u) == 4
    b = L.put('Spinning Axe'); L.next(0); assert L.alive(a) and not L.alive(b)


@t('Sprite Fountain', 'Sprite')
def test_fountain():
    L = Lab(); L.play('Sprite Fountain'); s = L.toks('Sprite')[0]; assert not s.ex and L.m(s) == 3
    L.next(0); assert not L.alive(s) and len(L.toks('Sprite')) == 1 and not L.toks('Sprite Fountain')


@t('Stalwart Goatherd')
def test_goatherd():
    L = Lab(); a = L.put('Long Sword', 1); L.play('Stalwart Goatherd', ('may', 1)); assert not L.alive(a)
    u = L.find('Stalwart Goatherd'); u.loc = 2; u.role = 2; assert L.m(u) == 4


@t('Star-Crossed')
def test_star():
    L = Lab(); a = L.put('Pit Rookie'); assert not L.can('Star-Crossed'); b = L.put(MM, 1); L.play('Star-Crossed')
    assert L.names('hand') == ['Pit Rookie'] and L.names('hand', 1) == [MM]


@t('Stupefy')
def test_stupefy():
    L = Lab(); u = L.put('Recruit', 1); L.play('Stupefy'); assert L.m(u) == 1 and L.nh() == 1


@t('Sunken Temple')
def test_sunken():
    L = Lab(a='Sunken Temple'); L.move(2, L.put(MM), ans=[('may', 1)]); assert L.nh() == 1 and L.spent()[0] == 1
    L = Lab(a='Sunken Temple'); L.move(2, L.put('Recruit')); assert not any(k == 'may' for _, k, _ in L.asked)


@t('Switcheroo', 'Swap')
def test_switcheroo():
    L = Lab(); a = L.put(MM, 1, 2); b = L.put('Recruit', 1, 2); L.play('Switcheroo', a, b); assert L.m(a) == 1 and L.m(b) == 8
    L.next(1); assert L.m(a) == 8 and L.m(b) == 1


@t('Temporal Breach')
def test_breach():
    L = Lab(); u = L.put('Ferrous Forerunner', 1, 2, dmg=5); e = L.eq('Long Sword', u); L.play('Temporal Breach')
    n = L.find('Ferrous Forerunner', 1); assert n.uid != u.uid and n.loc == 2 and n.ex and not n.dmg and not e.att and L.spent(1) == (0, 0)
    assert not L.toks('Mech', 1)
    L = Lab(); L.put('Recruit', 1, 2); L.play('Temporal Breach'); assert not L.toks('Recruit', 1) and L.g.bf[2].ctl == -1
    # rejoue les effets d'arrivée de sa propre unité
    L = Lab(); u = L.put('Lecturing Yordle'); L.play('Temporal Breach'); assert L.nh() == 1


@t('The Candlelit Sanctum', 'Predict')
def test_candle():
    L = Lab(a='The Candlelit Sanctum'); L.topdeck('Gust', 'Defy'); L.move(2, L.put(MM), ans=[('predict', 1), ('predict', 0)])
    assert L.g.cdef[L.g.deck[0][-1]].name == 'Defy' and L.g.cdef[L.g.deck[0][0]].name == 'Gust'


@t('The Empyrean')
def test_empyrean():
    L = Lab(); L.hand('Star-Crossed'); L.g.agents[0] = lambda g, p, k, o, it: 0 if k == 'showoff' else L.agent(g, p, k, o, it)
    L.play('The Empyrean'); assert L.nh() == 3 and [k for _, k, _ in L.asked].count('predict') == 1
    L = Lab(); L.play('The Empyrean'); assert L.nh() == 0


@t('The Good Stuff')
def test_goodstuff():
    L = Lab(); u = L.put(MM, 0, 2); L.hand('Gust'); L.play('The Good Stuff', ('loc', 2)); assert L.nh() == 3 and L.names('trash') == ['Gust']
    L.next(0); assert 'The Good Stuff' in L.names('hand')


@t('The Harrowing')
def test_harrowing():
    L = Lab(); L.tr('Baron Nashor'); L.play('The Harrowing'); assert L.find('Baron Nashor').loc == 4 and L.spent()[1] == 5
    # puissance impossible à payer : la carte reste dans la défausse
    L = Lab(runes=0); L.g.rdy[0] = [2, 0, 0, 0, 4, 0]; i = L.tr('Baron Nashor'); L.play('The Harrowing')
    assert 'Baron Nashor' in L.names('trash') and not L.toks('Baron Nashor')


@t('Thousand-Tailed Watcher')
def test_watcher():
    L = Lab(); a = L.put(MM, 1, 2); b = L.put('Recruit', 1); c = L.put(MM); L.play('Thousand-Tailed Watcher')
    assert (L.m(a), L.m(b), L.m(c)) == (5, 1, 8)


@t('Tideturner')
def test_tide():
    L = Lab(); u = L.put(MM, 0, 0); L.put('Recruit', 0, 2); L.hide('Tideturner', 2)
    L.play('Tideturner', u, ('may', 1), frm='fd'); assert u.loc == 2 and L.find('Tideturner').loc == 0


@t('Time Warp', 'Extra turn')
def test_timewarp():
    L = Lab(); L.play('Time Warp'); assert L.names('ban') == ['Time Warp']; t0 = L.g.turn
    L.next(0); assert L.g.turn == t0 + 1; L.next(1); assert L.g.turn == t0 + 2


@t('Traveling Merchant')
def test_merchant():
    L = Lab(); L.hand('Gust'); L.move(2, L.put('Traveling Merchant')); assert L.names('trash') == ['Gust'] and L.nh() == 1


@t('Trifarian Captain')
def test_captain():
    L = Lab(); L.topdeck('Gust', 'Punch First', 'Pit Rookie', 'Long Sword'); L.play('Trifarian Captain', ('pick', 'Long Sword'))
    assert L.names('hand') == ['Long Sword'] and [len(o) for _, k, o in L.asked if k == 'pick'] == [3]


@t('Trifarian War Camp')
def test_warcamp():
    L = Lab(a='Trifarian War Camp'); a = L.put('Recruit', 1, 2); assert L.m(a) == 2 and L.m(L.put('Recruit', 1)) == 1


@t('Twilight Shroud')
def test_shroud():
    L = Lab(); u = L.put('Recruit', 0, 2); L.play('Twilight Shroud'); assert L.m(u) == 2 and L.can('Hextech Ray')
    L.g.tp = 1; assert not L.can('Hextech Ray', 1)       # inciblable pour l'adversaire seulement
    L.g.tp = 0; L.next(1); assert L.can('Hextech Ray', 1)


@t('Unchecked Power')
def test_unchecked():
    L = Lab(); a = L.put(MM); b = L.put(MM, 0, 2); c = L.put(MM, 1, 3); d = L.put(MM, 1); L.play('Unchecked Power')
    assert a.ex and [L.alive(x) for x in (a, b, c, d)] == [True, False, False, True]


@t('Undertitan')
def test_undertitan():
    L = Lab(); a = L.put('Recruit'); L.play('Undertitan'); assert L.m(a) == 3 and L.m(L.find('Undertitan')) == 5


@t('Up from the Deep')
def test_deep():
    L = Lab(); L.play('Up from the Deep'); assert len(L.toks('Tentacle')) == 2
    L.play('Up from the Deep', frm='trash'); assert len(L.toks('Tentacle')) == 4


@t('Vex, Apathetic')
def test_vexu():
    L = Lab(); L.put('Vex, Apathetic', 1, 2); L.play("Kai'Sa, Survivor", ('accel', 1)); k = L.find("Kai'Sa, Survivor")
    assert k.stun and not k.ex and ('move', 3) not in L.g.acts(0)
    L.next(0); assert not k.stun and ('move', 3) in L.g.acts(0)
    L = Lab(); L.put('Vex, Apathetic', 1, 1); L.play('Pit Rookie'); assert not L.find('Pit Rookie').stun


@t('Vi, Peacekeeper')
def test_vi():
    L = Lab(); f = L.put(MM, 1, 2); v = L.put('Vi, Peacekeeper'); w = L.put('Hwei, Brooding Painter'); L.move(2, v, w)
    assert not L.alive(f) and L.alive(v) and L.alive(w)


@t('Void Burrower')
def test_reksaileg():
    L = Lab(legs=('Void Burrower', 'Gloomist'), runes=0); L.topdeck('Undertitan', 'Pit Rookie'); L.g.deck[0][-1]
    L.move(2, L.put(MM), ans=[('may', 1), ('pick', 'Pit Rookie')])        # payé avec le +2 d'Undertitan révélé
    assert L.find('Pit Rookie') and L.g.lex[0] and L.g.pen[0] == 0 and L.g.cdef[L.g.deck[0][0]].name == 'Undertitan'


@t('Zaun Warrens')
def test_warrens():
    L = Lab(a='Zaun Warrens'); L.hand('Gust'); L.move(2, L.put(MM)); assert L.names('trash') == ['Gust'] and L.nh() == 1
