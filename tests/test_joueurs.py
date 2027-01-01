"""Phase 2 : les joueurs. Rien de caché n'influence un choix ; situations à savoir jouer ; reprise."""
import json, os, tempfile
from tests.lab import *
from types import SimpleNamespace as N3
from riftbound import store
from riftbound.agents import make
from riftbound.search import Search
from riftbound.policy import Simple
from riftbound.value import value, feats, NAMES, W


from riftbound.cards import CARDS


def test_rien_de_cache():
    """Même situation visible, mais main adverse, pioches et runes changées en secret : même décision."""
    for d in (('Vex', 'Fiora'), ('Diana', "Rek'Sai")):
        n = [0, 0]

        class Spy(Search):
            def __call__(self, g, p, kind, opts, it):
                k = self.cnt; r = Search.__call__(self, g, p, kind, opts, it)
                if self.cnt > k and kind != 'mulligan' and g.safe.turn > 1:
                    s = g.safe.clone(); s.determinize(p, 999 + self.cnt, g.kn)
                    n[0] += any(a is not b for a, b in zip(s.cdef, g.safe.cdef))
                    b = self.pol(g.view(p), p, kind, opts, it)
                    x = self.think(g.safe, g.kn, p, kind, opts, b, list(g.since)); i = self.info
                    y = self.think(s, g.kn, p, kind, opts, b, list(g.since))
                    assert x == y and i == self.info, (kind, x, y)
                    n[1] += 1
                return r
        g = Game.new([dict(DECKS[x], name=x) for x in d], 4, agents=[Spy(1, n=2, rep=1, m=1), Spy(2, n=2, rep=1, m=1)])
        g.keep = True; g.run()
        assert n[1] > 30 and n[0] > 20, n


def test_vue_masquee():
    """Le joueur simple ne reçoit que la vue : les cartes adverses y sont des cartes inconnues."""
    seen = []

    class A:
        def __init__(self): self.s = make('simple', 1)
        def __call__(self, g, p, k, o, it):
            v = g.view(p); seen.append(all(v.cdef[i].name == '?' or g.kn[i] >> p & 1 for i in v.hand[1 - p] + v.deck[0] + v.deck[1]))
            return self.s(g, p, k, o, it)
    Game.new([DECKS['Vex'], DECKS['Azir']], 1, agents=[A(), A()]).run()
    assert len(seen) > 50 and all(seen)


def test_partie_reproductible():
    j = store.job('Azir', 'Draven', 3, 0); j['ag'] = ['mc:n=2,rep=1,m=2', 'simple']
    a, b = store.play(j), store.play(j); assert a == b
    g, log = store.replay(json.loads(json.dumps(a))); assert g.winner == a['w'] and g.pts == a['pts'] and len(log) > 50


def test_reprise():
    f = tempfile.mktemp(); js = [store.job('Vex', 'Diana', s, s % 2) for s in range(4)]; ag = ['mc:n=1,rep=1,m=1', 'simple']
    try:
        assert store.run(js[:2], f, ag, 1) == 2
        open(f, 'a').write('{"a": "Vex", coupé')
        assert store.run(js, f, ag, 1) == 2 and len(store.load(f)) == 4 and store.run(js, f, ag, 1) == 0
    finally:
        os.remove(f)


def test_deux_manches():
    """Deux manches gagnantes : side dès la 2e manche, champs jamais réutilisés, le perdant commence."""
    side = {'Azir': {'Vex': [['Arise!', 'Charm'], ['Arise!', 'Salvage']]}}
    for s in range(6):
        j = dict(store.job('Azir', 'Vex', s, 0), bo=3, side=side, ag=['simple', 'simple'])
        r = store.match(j); G = r['games']; assert max(r['score']) == 2 and len(G) == sum(r['score'])
        for p in (0, 1):
            assert len({g['bfs'][p] for g in G}) == len(G)
        for x, y in zip(G, G[1:]):
            assert y['first'] == 1 - x['w']
    d = store.swap(DECKS['Azir'], side['Azir']['Vex'])
    assert d['main']['Arise!'] == 1 and d['main']['Charm'] == 1 and sum(d['main'].values()) == sum(DECKS['Azir']['main'].values())


def test_poids():
    assert set(W) >= {'tous', *(k for k in DECKS if k not in ('Riven', 'Kennen Mid Range'))} and all(len(w.g) == len(NAMES) for w in W.values())
    L = Lab(runes=1); assert len(feats(L.g, 0)) == len(NAMES)
    a = value(L.g, 0); L.g.pts = [6, 0]; b = value(L.g, 0); assert 0 < a < b < 1


# ---------------------------------------------------------------- situations à savoir jouer
def lab(**k):
    """Laboratoire où le joueur 0 réfléchit vraiment ; l'adversaire joue simplement."""
    L = Lab(**k); g = L.g; L.s = Search(5, n=16, rep=3); sm = make('simple', 3)
    g.names = ['A', 'B']
    g.agents = [L.s, sm]; g.keep = True; g.kn = [x for x in g.kn]
    return L


def turn(L, stop=None):
    """Joue jusqu'à la fin du tour en cours et renvoie le récit."""
    g = L.g; t = g.turn; n = len(L.log)
    while not g.over and g.turn == t:
        g.step()
    return '\n'.join(L.log[n:])


def test_gagner_maintenant():
    """À 7 points, un champ déjà marqué ce tour : prendre l'autre champ gagne."""
    L = lab(); g = L.g; g.pts = [7, 6]; L.put('Mega-Mech', 0, 2); g.bf[2].scored = 1; L.put('Recruit', 0)
    L.hand('Pit Rookie'); turn(L); assert g.over and g.winner == 0


def test_lame_sur_unite_condamnee():
    """Hidden Blade cachée : l'adversaire va tuer notre unité, on la tue nous-mêmes pour piocher 2."""
    L = lab(runes=1); g = L.g; me = L.put('Recruit', 0, 2); L.hide('Hidden Blade', 2); L.put('Mega-Mech', 1, 3)
    L.put('Mega-Mech', 1); g.tp = 1; g.rdy = [[0] * 6, [3] * 6]
    i = L.hand('Falling Star', 1); g.agents[1] = lambda *a: 0 if a[2] in ('target', 'source') else len(a[3]) - 1
    a = next(a for a in g.acts(1) if a[0] == 'play')
    g.agents[1] = lambda g_, p, k, o, it: (o.index(me.uid) if me.uid in o else o.index(None) if None in o else 0) if k == 'target' else (0 if k == 'source' else len(o) - 1)
    g.do(1, a)
    for _ in range(30):
        g.step()
        if not g.chain:
            break
    s = '\n'.join(L.log); assert 'A joue Hidden Blade (carte cachée) sur Recruit (A' in s, s[-900:]
    assert len(g.hand[0]) == 2


def lame_en_combat(fort):
    """Combat perdu en défense, avec une Hidden Blade cachée. Renvoie le journal et la partie."""
    L = lab(runes=1); g = L.g; L.put('Recruit', 0, 2); L.put('Recruit', 0, 2); L.hide('Hidden Blade', 2)
    if fort:
        g.agents[0] = make('simple', 1)       # la règle seule : ici la pioche ne contient que des Mega-Mech, piocher y vaut trop
    x = L.put('Mega-Mech' if fort else 'Recruit', 1); y = L.put('Mega-Mech' if fort else 'Recruit', 1)
    if not fort:
        x.tm = y.tm = 4                       # grosses pour ce tour seulement
    g.tp = 1; g.rdy = [[0] * 6, [0] * 6]
    g.agents[1] = lambda g_, p, k, o, it: 0 if k == 'mover' else len(o) - 1
    g.do(1, next(a for a in g.acts(1) if a == ('move', 2)))
    for _ in range(40):
        g.step()
        if g.sd is None and not g.bf[2].con >= 0 and not g.chain:
            break
    return '\n'.join(L.log), g


def test_lame_combat_perdu_petite_unite():
    """Remarque du joueur : unité condamnée, adversaire faible gonflé pour un tour -> tuer la sienne et piocher 2."""
    s, g = lame_en_combat(False); assert 'A joue Hidden Blade (carte cachée) sur Recruit (A' in s, s[-900:]
    assert len(g.hand[0]) == 2


def test_lame_combat_perdu_unite_majeure():
    """Contre une unité majeure, la tuer vaut les 2 cartes données."""
    s, g = lame_en_combat(True); assert 'A joue Hidden Blade (carte cachée) sur Mega-Mech (B' in s, s[-900:]


def test_pas_de_suicide():
    """Ne pas attaquer une unité bien plus forte sans rien pour gagner."""
    L = lab(runes=0); L.put('Recruit', 0); L.put('Mega-Mech', 1, 2); L.put('Mega-Mech', 1, 3); L.g.pts = [2, 2]
    s = turn(L); assert 'déplace' not in s, s


def test_empecher_la_victoire():
    """L'adversaire est à 7 et tient un champ faible : il faut l'attaquer, pas l'autre champ vide."""
    L = lab(runes=0); g = L.g; g.pts = [2, 7]; L.put('Mega-Mech', 0); L.put('Recruit', 1, 2)
    turn(L); assert g.bf[2].ctl == 0


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f(); print('ok', k)


def stranger(n, plan=2):
    """n unités de Vex sur un champ, Bedeviling Stranger caché ; une grosse unité attaque."""
    L = lab(runes=0); g = L.g; g.names = ['Vex', 'B']; L.put('Vex, Apathetic', 0, 2)
    if n > 1:
        L.put('Mutated Mouser', 0, 2)
    L.hide('Bedeviling Stranger', 2); L.put('Mega-Mech', 1); g.rdy = [[0] * 6, [0] * 6]; g.tp = 1
    s = make('simple', 1); s.plan = plan; g.agents[0] = s
    g.agents[1] = lambda g_, p, k, o, it: 0 if k == 'mover' else len(o) - 1
    g.do(1, next(a for a in g.acts(1) if a == ('move', 2)))
    for _ in range(40):
        g.step()
        if g.sd is None and g.bf[2].con < 0 and not g.chain:
            break
    return '\n'.join(L.log), g


def test_stranger_defend_a_deux():
    """Plan de Vex : 2 unités + Stranger caché + 1 attaquant = 4 unités, l'attaquant repart en main sans rien dépenser."""
    s, g = stranger(2); assert 'joue Bedeviling Stranger (carte cachée)' in s, s[-900:]
    assert g.bf[2].ctl == 0 and len(g.units(2, 0)) == 3 and not g.units(ctl=1), s[-900:]


def test_stranger_se_cache():
    """Avec 2 unités sur mon champ, Stranger se cache au lieu d'être posé."""
    L = lab(runes=2); g = L.g; g.names = ['Vex', 'B']; L.put('Vex, Apathetic', 0, 2, ex=1); L.put('Mutated Mouser', 0, 2, ex=1)
    L.put('Mega-Mech', 1); L.hand('Bedeviling Stranger'); g.agents[0] = make('simple', 1); s = turn(L)
    assert g.bf[2].fd and g.bf[2].fd[1] == 0, s


def test_plan_baron_defausse():
    """Plan de Kennen : jeter Baron Nashor, sinon un double ; garder Soulgorger."""
    il = 'Illaoi, Prophet of the Great Kraken'
    for main, veut in ((['Soulgorger', il, il], il), (['Soulgorger', 'Baron Nashor', 'Hunting Dog'], 'Baron Nashor')):
        L = lab(); g = L.g; g.names = ['Kennen', 'B']; ids = [L.hand(x) for x in main]; s = make('simple', 1)
        i = s(g, 0, 'discard', ids, None); assert g.cdef[ids[i]].name == veut


def test_plan_baron_lightning_rush():
    """Lightning Rush montre Baron et Soulgorger : prendre Soulgorger, laisser Baron aller à la défausse."""
    L = lab(); g = L.g; g.names = ['Kennen', 'B']
    ids = [L.hand(x) for x in ('Baron Nashor', 'Soulgorger', 'Hunting Dog')]; g.hand[0] = []
    g.rdy[0] = [2] * 2 + [0] * 4
    class I: d = CARDS['Lightning Rush']
    s = make('simple', 1); assert g.cdef[ids[s(g, 0, 'pick', ids + [None], I)]].name == 'Soulgorger'


def test_plan_tideturner_amene_le_baron():
    """Tideturner caché sur mon autre champ : quand on l'attaque, le Baron prend sa place et gagne le combat."""
    L = lab(runes=0); g = L.g; g.names = ['Kennen', 'B']; L.put('Baron Nashor', 0, 3); L.put('Recruit', 0, 2); L.hide('Tideturner', 2)
    L.put('Mega-Mech', 1); g.rdy = [[0] * 6, [0] * 6]; g.tp = 1; g.agents[0] = make('simple', 1)
    g.agents[1] = lambda g_, p, k, o, it: 0 if k == 'mover' else len(o) - 1
    g.do(1, next(a for a in g.acts(1) if a == ('move', 2)))
    for _ in range(40):
        g.step()
        if g.sd is None and g.bf[2].con < 0 and not g.chain:
            break
    s = '\n'.join(L.log); assert 'joue Tideturner (carte cachée)' in s and g.bf[2].ctl == 0 and not g.units(ctl=1), s[-900:]


def plan(deck, **k):
    L = lab(**k); L.g.names = [deck, 'B']; s = make('simple', 1); L.g.agents[0] = s
    return L, L.g, s


def test_plan_fiora_herald_pose_la_plus_grosse():
    """À la mort de Rift Herald, Elder Dragon entre en jeu même avec trop peu de runes pour son énergie."""
    L, g, s = plan('Fiora'); g.rdy[0] = [0, 0, 0, 5, 0, 3]; u = L.put('Rift Herald', 0, 2); L.hand('Elder Dragon'); L.hand('First Mate')
    g.kill([u]); L.settle(); assert L.find('Elder Dragon')


def test_plan_azir_arise():
    """Arise! attend 3 équipements, et 4 valent encore mieux ; en dessous il se garde."""
    L, g, s = plan('Azir'); L.put('Sand Soldier'); L.put('Long Sword'); L.put('Soul Sword'); L.hand('Arise!'); g.pts = [2, 2]
    s(g, 0, 'main', [('end',)], None); a = next(a for a in g.acts(0) if a[0] == 'play')
    s = next(v for v in vars(s).values() if hasattr(v, 'score'))
    x = s.score(g, 0, a); L.put('Long Sword'); y = s.score(g, 0, a); L.put('Soul Sword'); assert x + 3 < y < s.score(g, 0, a)


def test_prudence_carte_cachee():
    """Face à une carte cachée d'un deck violet, attaquer avec une grosse unité seule plaît moins."""
    from riftbound import policy
    L, g, s = plan('Draven'); g.plan = 2; L.put('Mega-Mech'); L.put('Hunting Dog', 1, 2); g.bf[2].ctl = 1
    g.leg[1] = policy.CARDS['Heart of the Tempest']; x = policy.attack(g, 0, 2)[0]; L.hide('Bedeviling Stranger', 2, 1)
    old = policy.PLAN['Draven']; policy.PLAN['Draven'] = {**old, 'prudent': 0}; y = policy.attack(g, 0, 2)[0]
    policy.PLAN['Draven'] = old; assert policy.attack(g, 0, 2)[0] < y, (x, y)


def test_sort_de_force_inutile():
    """Discipline ne sert que si elle change le combat, et jamais sur l'unité adverse."""
    from types import SimpleNamespace as N
    from riftbound.policy import decisif
    L, g, s = plan('Azir'); m = L.put('Sand Soldier', 0, 2); f = L.put('Mega-Mech', 1, 2); L.hand('Discipline'); d = CARDS['Discipline']
    g.rdy[0] = [3] * 6; r = Search(1, util=2); a = next(a for a in g.acts(0) if a[0] == 'play')
    assert r.vain(g, 0, 'main', a)                                    # hors combat : garder la carte
    g.sd = N(loc=2, atk=1, combat=True); assert not decisif(g, 0, d)  # perdu avec ou sans elle : 4 contre 8
    f.dmg = 5; assert decisif(g, 0, d)                                # il reste 3 PV : 2 + 2 suffit
    c = N(d=CARDS['Gust'], ctl=1, kind='card', tg=[[m.uid]]); g.chain.append(c); f.dmg = 0
    assert decisif(g, 0, d); g.chain.pop(); f.dmg = 5                 # 2 + 2 : hors de portée de Gust
    m.stun = 1; f.stun = 1; assert not decisif(g, 0, d)               # étourdies : personne ne meurt de toute façon
    g.sd = None


def test_stupefy():
    """Stupefy vise l'adversaire, et sert seulement si elle change quelque chose, par exemple avec Gust."""
    from types import SimpleNamespace as N
    from riftbound.policy import decisif
    L, g, s = plan('Diana'); m = L.put('Tideturner', 0, 2); f = L.put('Noxus Hopeful', 1, 3); L.hand('Stupefy'); d = CARDS['Stupefy']
    g.rdy[0] = [3] * 6; assert not decisif(g, 0, d); L.hand('Gust'); assert decisif(g, 0, d)          # 4 - 1 = 3
    r = Search(1, n=1, rep=1, util=2); it = N(kind='card', d=d, tg=[[]], key=''); vu = []
    r.trie = lambda g, p, kind, opts, it, k: vu.append(k) or k[0]
    r.normal(g, 0, 'target', [m.uid, f.uid], it); assert vu == [[1]]
    assert r.interdit(g, 0, 'target', m.uid, it) and not r.interdit(g, 0, 'target', f.uid, it)
    it.d = CARDS['Discipline']; r.normal(g, 0, 'target', [m.uid, f.uid], it); assert vu[1] == [0]


def test_defausse_carte_cle():
    """The Empyrean reste en main sans Soulgorger ni The Harrowing, et Mega-Mech aussi s'il est jouable au prochain tour."""
    from riftbound.policy import garder_cle, cache_vaine
    L, g, s = plan('Diana', runes=0); g.hand[0] = []; g.rdy[0] = [0, 0, 5, 0, 0, 0]; g.exh[0] = [0] * 6; g.pts = [0, 0]
    b, t, m, e = [L.hand(n) for n in ('Bedeviling Stranger', 'Temporal Breach', 'Mega-Mech', 'The Empyrean')]
    pol = Simple(1); pol.plan = 2; pol(g, 0, 'main', [('end',)], None)
    assert pol.c_discard(g, 0, [b, t, m, e], None) in (0, 1) and garder_cle(g, 0, m)
    L.put('Traveling Merchant', 0, 2); g.bf[2].ctl = 0; assert cache_vaine(g, 0, t, 2)      # 5 runes : Mega-Mech au prochain tour
    g.hand[0].remove(m); assert not cache_vaine(g, 0, t, 2) and cache_vaine(g, 0, b, 2)     # Stranger avec une seule unité
    g.hand[0].append(L.hand('Soulgorger')); assert pol.c_discard(g, 0, [b, t, e], None) == 2


def test_bouger_avant_de_poser():
    """Prendre un champ libre avant de poser une unité à la base ; garder Stranger cachée si personne n'attaque son champ."""
    from types import SimpleNamespace as N
    L, g, s = plan('Draven'); L.put('Noxus Hopeful'); g.hand[0] = []; L.hand('Vex, Apathetic'); L.hand('Rebuke'); g.rdy[0] = [0, 0, 0, 0, 0, 0]; g.rdy[0][0] = 3; g.rdy[0][4] = 2; pol = Simple(1); pol.plan = 2
    pol(g, 0, 'main', [('end',)], None); s = next(v for v in vars(pol).values() if hasattr(v, 'pl')) if not hasattr(pol, 'pl') else pol
    s.pl = {**s.pl, 'ordre': 1}; o = g.acts(0) + [('end',)]; assert o[pol(g, 0, 'main', o, None)][0] == 'move'
    j = next(a for a in o if a[0] == 'play' and g.cdef[a[1]].typ == 'U'); assert not pol.aide(g, 0, j)      # elle prendrait l'énergie de Rebuke
    L.put('Traveling Merchant', 0, 2); g.bf[2].ctl = 0; i = L.hide('Bedeviling Stranger', 2, 0); r = Search(1, util=2); i = g.bf[2].fd[0]
    assert r.vain(g, 0, 'react', ('play', i, 'fd')); L.put('Mega-Mech', 1, 2); assert not r.vain(g, 0, 'react', ('play', i, 'fd'))


def test_proteger_le_champ_avec_stranger():
    """Fin du tour, 2 unités sur un champ, Stranger en main : elle se cache là, sauf si c'est nettement moins bon ou s'il n'y a qu'une unité."""
    L, g, s = plan('Vex'); L.put('Tideturner', 0, 3); u = L.put('Vex, Apathetic', 0, 3); r = Search(1, util=2); i = L.new('Bedeviling Stranger', 0)
    o = [('hide', i, 3), ('end',)]; r.info = (9, {0: .50, 1: .54}, 0); assert r.proteger(g, 0, o, 1) == 0
    r.info = (9, {0: .30, 1: .54}, 0); assert r.proteger(g, 0, o, 1) == 1
    r.info = (9, {0: .50, 1: .54}, 0); g.kill([u]); assert r.proteger(g, 0, o, 1) == 1


def test_stranger_offerte_a_cull():
    """Cull the Weak adverse, Showboat seule sur mon champ : Stranger cachée se dévoile et meurt à sa place. Sinon elle reste cachée."""
    from types import SimpleNamespace as N
    from riftbound.policy import SANS
    L, g, s = plan('Draven'); g.pts = [7, 6]; L.put('Draven, Showboat', 0, 2); i = L.new('Bedeviling Stranger', 0); g.bf[2].fd = (i, 0, 0); r = Search(1, util=2)
    o = [('play', i, 'fd'), ('pass',)]
    x = s.s; x.pl = SANS; c_react = x.c_react
    g.chain.append(N(d=CARDS['Cull the Weak'], ctl=1, kind='card', key='', tg=[]))
    assert c_react(g, 0, o, None) == 0 and not r.vain(g, 0, 'react', o[0])
    L.put('Recruit', 0, 1); assert c_react(g, 0, o, None) == 1 and r.vain(g, 0, 'react', o[0])       # le Recruit suffit
    g.chain[-1] = N(d=CARDS['Gust'], ctl=1, kind='card', key='', tg=[]); assert r.vain(g, 0, 'react', o[0])


def test_carte_cachee_devoilee_avant_de_perdre_le_champ():
    """Dernière unité du champ visée par un sort, ou combat perdu : la carte cachée se dévoile. Champ sûr : elle reste cachée."""
    from types import SimpleNamespace as N
    from riftbound.policy import derniere
    L, g, s = plan('Draven'); u = L.put('Noxus Hopeful', 0, 2); i = L.new('Evelynn, Entrancing', 0); g.bf[2].fd = (i, 0, 0); g.bf[2].ctl = 0
    o = [('play', i, 'fd'), ('pass',)]; g.chain.append(N(d=CARDS['Gust'], ctl=1, kind='card', key='', tg=[[u.uid]]))
    assert derniere(g, 0, 'react', o) == 0
    v = L.put('Vex, Apathetic', 0, 2); assert derniere(g, 0, 'react', o) == -1
    g.chain.clear(); e = L.put('Mega-Mech', 1, 2); g.sd = N(loc=2, atk=1, combat=1); assert derniere(g, 0, 'focus', o) == (0 if g.mt(e) >= g.mt(u) + g.mt(v) else -1)
    e.stun = 1; assert derniere(g, 0, 'focus', o) == -1


def test_ne_pas_abandonner_sa_carte_cachee():
    """Reculer la seule unité d'un champ où ma carte est cachée la perdrait pour rien. Permis s'il y a une deuxième unité."""
    L, g, s = plan('Draven'); r = Search(1, util=2); L.put('Noxus Hopeful', 0, 2); g.bf[2].ctl = 0
    assert not r.interdit(g, 0, 'main', ('move', 0), None)
    g.bf[2].fd = (L.new('Edge of Night', 0), 0, 0); assert r.interdit(g, 0, 'main', ('move', 0), None)
    assert not r.interdit(g, 0, 'main', ('move', 3), None)
    L.put('Vex, Apathetic', 0, 2); assert not r.interdit(g, 0, 'main', ('move', 0), None)


def test_joueur_appris():
    """im=1,wf=1 : la partie se joue jusqu'au bout avec des coups légaux, et l'estimation change avec le score et la carte cachée."""
    from riftbound import store, value as V
    j = store.job('Vex', 'Draven', 5, 0); j['ag'] = ['mc:n=1,rep=1,plan=2,util=2,im=1,wf=1', 'simple']; r = store.play(j); assert max(r['pts']) >= 8 or r['w'] >= 0
    L, g, s = plan('Vex'); w = V.load(V.ARBRES)['tous']; L.put('Tideturner', 0, 3); L.put('Vex, Apathetic', 0, 3)
    a = V.value(g, 0, w); c = V.cards(g, 0); g.bf[3].fd = (L.new('Bedeviling Stranger', 0), 0, 0); d = V.cards(g, 0)
    assert 'f2' not in c and d['f:Bedeviling Stranger'] == d['2f:Bedeviling Stranger'] == 1
    g.pts = [7, 0]; assert V.value(g, 0, w) > a


def test_lecons_showboat():
    """Showboat attend la fin de partie quand un autre coup vaut presque autant ; une carte cachée reste cachée."""
    L, g, s = plan('Draven'); g.pts = [2, 2]; r = Search(1, util=3); i = L.new('Draven, Showboat', 0); j = L.new('Vex, Apathetic', 0); e = L.new('Evelynn, Entrancing', 0)
    o = [('play', i, 'hand'), ('play', j, 'hand'), ('end',)]; r.info = (9, {0: .50, 1: .47, 2: .30}, 0); assert r.lecons(g, 0, 'main', o, 0) == 1
    r.info = (9, {0: .50, 1: .40, 2: .30}, 0); assert r.lecons(g, 0, 'main', o, 0) == 0
    g.pts = [5, 2]; r.info = (9, {0: .50, 1: .47, 2: .30}, 0); assert r.lecons(g, 0, 'main', o, 0) == 0
    o = [('play', e, 'fd'), ('pass',)]; r.info = (9, {0: .50, 1: .48}, 0); assert r.lecons(g, 0, 'focus', o, 0) == 1


def test_soldat_garde_les_equipements():
    """Un nouveau Sand Soldier prend un équipement libre ; il ne vole pas celui d'un autre soldat."""
    L, g, s = plan('Azir'); m = L.put('Sand Soldier', 0, 2); e = L.put('Doran\'s Shield'); h = L.put('Eye of the Herald'); g.attach(e, m)
    pol = Simple(1); pol.plan = 2; pol(g, 0, 'main', [('end',)], None)
    it = N3(kind='abil', key='weapon', tg=[[]], src=0, d=m.d, ctl=0); g.tslots = lambda i: [N3(k='g')]
    assert pol.c_target(g, 0, [e.uid, h.uid, None], it) == 1 and pol.c_target(g, 0, [e.uid, None], it) == 1


def test_hall_of_legends():
    """Azir utilise sa légende avant de conquérir Hall of Legends, et paie 1 seulement si elle peut resservir."""
    L, g, s = plan('Azir'); L.hand('Eye of the Herald'); pol = Simple(1); pol.plan = 2; pol(g, 0, 'main', [('end',)], None)
    it = N3(key='hall'); g.lex[0] = 1; g.eqp[0] = 1; g.rdy[0] = [0, 2, 0, 0, 0, 0]; assert pol.c_may(g, 0, [0, 1], it) == 1
    g.rdy[0] = [0, 1, 0, 0, 0, 0]; assert pol.c_may(g, 0, [0, 1], it) == 0


def test_mulligan_premier_tour():
    """Aucune unité jouable au premier tour : changer 2 cartes. Une seule : la garder."""
    L, g, s = plan('Draven'); g.first = 0; pol = Simple(1); pol.plan = 2; g.hand[0] = []

    def change(*noms):
        g.hand[0] = [L.hand(n) for n in noms]; back = []
        while len(back) < 2:
            o = [i for i in g.hand[0] if i not in back] + [None]; i = o[pol(g, 0, 'mulligan', o, back)]
            if i is None: break
            back.append(i)
        return [g.cdef[i].name for i in back]
    assert len(change('Noxus Hopeful', 'Rebuke', 'Vex, Apathetic', 'Noxus Hopeful')) == 2
    assert 'Tideturner' not in change('Noxus Hopeful', 'Rebuke', 'Tideturner', 'Ferrous Forerunner')
    assert len(change('Pyke, Returned', 'Rebuke', 'Vex, Apathetic', 'Noxus Hopeful')) == 2      # 3 énergies : trop cher si je commence


def test_tour_gagnant():
    """À 7 points, la recherche de fin trouve la double conquête : le dernier point demande les deux champs."""
    L, g, s = plan('Draven'); L.put('Hunting Dog'); L.put('Mega-Mech'); L.put('Recruit', 1, 2); L.put('Undertitan', 1, 3)
    g.bf[2].ctl = g.bf[3].ctl = 1; g.pts = [7, 7]; g.agents = [make('mc:n=2,rep=1,util=1,plan=2,fin=300', 1), make('simple', 2)]; g.keep = True
    t = g.turn
    while not g.over and g.turn == t: g.step()
    assert g.over and g.winner == 0, '\n'.join(L.log[-20:])


def test_plan_kaisa_esquive():
    """Temporal Breach caché : le sort adverse vise Watcher, elle est rejouée et le sort part dans le vide."""
    L, g, s = plan("Kai'Sa", runes=1); L.put('Thousand-Tailed Watcher', 0, 2); L.hide('Temporal Breach', 2); g.tp = 1
    m = L.put('Mega-Mech', 1); g.rdy = [[0] * 6, [3] * 6]; L.hand('Rebuke', 1)
    g.agents[1] = lambda g_, p, k, o, it: 0 if k == 'target' else len(o) - 1
    g.do(1, next(a for a in g.acts(1) if a[0] == 'play')); L.settle(); t = '\n'.join(L.log)
    assert 'joue Temporal Breach (carte cachée)' in t and L.find('Thousand-Tailed Watcher').loc == 2 and g.mt(m) == 5, t[-700:]


def test_plan_reksai_cull():
    """Cull the Weak tue l'unité qui vient de conquérir, pas celle de la base."""
    L, g, s = plan("Rek'Sai"); a = L.put('Bilgewater Tracker', 0, 2, 1); g.bf[2].scored = 1; b = L.put('Inferna'); L.put('Recruit', 1)
    s(g, 0, 'main', [('end',)], None); assert s(g, 0, 'cull', [b.uid, a.uid], None) == 1


def test_plan_draven_axe():
    """Spinning Axe va sur une unité de 4 de Might, pas sur une petite."""
    L, g, s = plan('Draven'); L.put('Evelynn, Entrancing', 0, 0, 1); k = L.put("Kai'Sa, Survivor", 0, 0, 1)
    L.play('Spinning Axe', settle=0); L.g.agents[0] = s; L.settle(); assert L.find('Spinning Axe').att == k.uid


def test_sort_de_degats_sur_les_miens():
    """Hextech Ray contre Azir, tour 14 (partie de l'utilisateur) : sans cible adverse, ne pas le jouer sur mon propre Poro."""
    from riftbound.agents import make
    L, g, s = plan("Kai'Sa"); u = L.put('Plundering Poro', 0, 2); L.put('Sand Soldier', 1); L.hand('Hextech Ray'); m = make('mc:n=2,rep=1,util=2,plan=2', 1)
    o = next(a for a in g.acts(0) if a[0] == 'play' and g.cdef[a[1]].name == 'Hextech Ray'); assert m.interdit(g, 0, 'main', o, None)
    L.put('Sand Soldier', 1, 2); assert not m.interdit(g, 0, 'main', o, None) and L.alive(u)


def test_contrer_son_propre_sort():
    """Vex, tour 13 (partie de l'utilisateur, 1er janvier) : Claude avait joué Defy sur sa propre Discipline."""
    from types import SimpleNamespace as N
    from riftbound.agents import make
    L, g, s = plan('Vex'); u = L.put('Mega-Mech', 0, 2); h = L.hand('Defy'); m = make('mc:n=2,rep=1,util=2,plan=2', 1)
    for q in (0, 1):
        i = g.mk(q, L.new('Discipline', q), 'hand'); g.chain = [i]
        assert m.interdit(g, 0, 'react', ('play', h, 'hand'), None) == (q == 0)
        assert bool(m.interdit(g, 0, 'target', i.uid, N(kind='card', d=CARDS['Defy']))) == (q == 0)
    g.chain = []
