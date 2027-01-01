"""Règles générales, informations cachées, sauvegarde. Les numéros renvoient aux Core Rules."""
import json, os
from tests.lab import *
from riftbound.engine import Game, HIDDEN
from riftbound.check import check
from tests.fuzz import rand_agent, deck
import random

MM = 'Mega-Mech'


def test_all_cards_covered():
    from tests import test_cards_ae, test_cards_fp, test_cards_rz, test_cards_vex2  # noqa
    miss = [n for n in CARDS if n not in DONE]
    assert not miss, miss
    kw = ['Accelerate', 'Assault', 'Shield', 'Tank', 'Backline', 'Deflect', 'Ganking', 'Ambush', 'Temporary', 'Deploy', 'Quick-Draw',
          'Weaponmaster', 'Hidden', 'Action', 'Reaction', 'Flow', 'Repeat', 'Legion', 'Show Off', 'Predict', 'Deathknell', 'Empower',
          'Mighty', 'Level', 'Equip', 'Stun', 'Buff', 'Gold']
    miss = [k for k in kw if k not in DONE]
    assert not miss, miss


def fresh(first=0, **k):
    log = []; ag = lambda g, p, kind, o, it: len(o) - 1
    return Game.new([dict(DECKS['Vex'], name='A'), dict(DECKS['Fiora'], name='B')], 3, first=first, agents=[ag, ag], log=log, **k)


def test_setup():
    g = fresh(); assert [len(h) for h in g.hand] == [4, 4] and [len(d) for d in g.deck] == [35, 35]
    assert [sum(map(len, [d])) for d in g.rdeck] == [12, 12] and g.cdef[g.champ[0]].name == 'Vex, Apathetic'


def test_first_turns():
    """Le premier joueur pioche ; le second canalise 3 runes à son premier tour, puis 2."""
    g = fresh()
    seen = []
    while g.turn < 5:
        g.step()
        if g.ph == 5 and (not seen or seen[-1][0] != g.turn):
            seen.append((g.turn, sum(g.rdy[g.tp]), len(g.hand[g.tp])))
    assert seen[:4] == [(1, 2, 5), (2, 3, 5), (3, 4, 6), (4, 5, 6)]


def test_mulligan():
    log = []; h0 = []

    def ag(g, p, kind, o, it):
        if kind == 'mulligan' and p == 0:
            return 0
        return len(o) - 1
    g = Game.new([dict(DECKS['Vex'], name='A'), dict(DECKS['Fiora'], name='B')], 3, first=0, agents=[ag, ag], log=log)
    h0 = list(g.hand[0]); g.step()
    assert g.mull == [2, 0] and len(g.hand[0]) == 4 and len(set(h0) & set(g.hand[0])) == 2
    assert set(g.deck[0][:2]) == set(h0) - set(g.hand[0])      # recyclées dessous, après la pioche


def test_final_point():
    """Règle 473.1.b : à 7 points, conquérir un seul champ fait piocher ; les deux dans le tour donnent la victoire."""
    L = Lab(); L.g.pts[0] = 7; L.move(2, L.put(MM)); assert L.g.pts[0] == 7 and L.nh() == 1 and not L.g.over
    L.move(3, L.put(MM)); L.g.cleanup(); assert L.g.pts[0] == 8 and L.g.over and L.g.winner == 0
    # tenir donne le dernier point
    L = Lab(); L.g.pts[0] = 7; L.put(MM, 0, 2); L.until(lambda g: g.over); assert L.g.winner == 0
    # avec le Baron Pit en jeu il faut marquer les trois
    L = Lab(); L.play('Baron Nashor'); L.g.bf[4].scored = 0; L.g.pts[0] = 7
    L.move(2, L.put(MM)); L.move(3, L.put(MM)); assert L.g.pts[0] == 7


def test_score_once():
    """Règle 472 : un champ ne se marque qu'une fois par tour."""
    L = Lab(); u = L.put(MM); L.move(2, u); u.ex = 0; L.move(0, u); assert L.g.bf[2].ctl == -1
    u.ex = 0; L.move(2, u); assert L.g.pts[0] == 1 and L.g.bf[2].ctl == 0


def test_combat_damage():
    """Règle 467 : létal unité par unité, choix de l'ordre par le joueur, soins complets après le combat."""
    L = Lab(); a = L.put('Pit Rookie', 1, 2); b = L.put('Bilgewater Tracker', 1, 2); x = L.put("Kai'Sa, Survivor")
    L.move(2, x, ans=[('assign', b.uid)]); assert L.alive(a) and not L.alive(b) and a.dmg == 0
    L = Lab(); x = L.put(MM); y = L.put(MM, 1, 1); y.dmg = 3; f = L.put('Pit Rookie', 1, 2); L.move(2, x)
    assert x.dmg == 0 and y.dmg == 0 and x.loc == 2       # toutes les unités sont soignées
    # attaquant rappelé si un défenseur survit
    L = Lab(); x = L.put(MM); d = [L.put('Bilgewater Tracker', 1, 2) for _ in range(2)]; e = L.put('Bilgewater Tracker', 1, 2); e.stun = 1
    L.move(2, x); assert x.loc == 0 and x.ex and L.alive(x) and L.alive(e) and L.g.bf[2].ctl == 1


@t('Action', 'Reaction', 'Showdown')
def test_timing():
    L = Lab(); L.put('Recruit', 1, 2); L.g.tp = 1
    assert L.g.acts(0) == []                           # rien sur le tour adverse en état neutre
    L = Lab(); u = L.put(MM); L.put('Recruit', 1, 2); L.hand('Smite'); L.hand('Falling Star'); L.hand('Discipline', 1); L.hand('Pit Rookie', 1)
    L.move(2, u)
    f = [(p, sorted(L.name(x) for x in o)) for p, k, o in L.asked if k == 'focus']
    assert f == [(0, ['Smite', 'pass']), (1, ['Discipline', 'pass'])]     # Action et Reaction seulement ; l'attaquant d'abord


def test_chain_lifo():
    """La dernière carte jouée se résout en premier ; les deux joueurs doivent passer."""
    L = Lab(); u = L.put('Recruit', 1, 2); L.hand('Discipline', 1); L.play('Hextech Ray', ('react', 'Discipline', 1))
    a = [x for x in L.log if 'se résout' in x]; assert a == ['Discipline se résout.', 'Hextech Ray se résout.'] and not L.alive(u)
    L = Lab(); u = L.put('Pit Rookie', 1, 2); L.hand('Discipline', 1); L.play('Hextech Ray', ('react', 'Discipline', 1)); assert L.alive(u)


def test_target_moved():
    """Cible devenue illégale : l'instruction est ignorée, le sort est quand même joué."""
    L = Lab(); u = L.put('Recruit', 1, 2); L.hand('Flash', 1); L.play('Hextech Ray', ('react', 'Flash', 1), ('target', u, 1))
    assert L.alive(u) and u.loc == 1 and L.names('trash') == ['Hextech Ray']


def test_hidden_lost():
    L = Lab(); u = L.put('Recruit', 0, 2); L.hide('Tideturner', 2); L.g.kill([u]); L.settle()
    assert L.g.bf[2].fd is None and L.names('trash') == ['Tideturner']


def test_hidden_play():
    """Jouée gratuitement dès le tour suivant, en réaction ; Deflect reste dû."""
    L = Lab(); L.put(MM, 0, 2); i = L.hide('Hidden Blade', 2); L.g.bf[2].fd = (i, 0, L.g.turn); assert not L.can('Hidden Blade', frm='fd')
    L.g.bf[2].fd = (i, 0, L.g.turn - 1); assert L.can('Hidden Blade', frm='fd')
    f = L.put(MM, 1); L.g.tp = 1; L.move(2, f, ans=[('focus', 'Hidden Blade', 0), ('target', f)]); assert not L.alive(f) and L.spent() == (0, 0)
    # le champion peut être caché
    L = Lab(); L.put(MM, 0, 2); L.g.champ[0] = L.new('Kennen, Keeper of Balance', 0); assert ('hide', L.g.champ[0], 2) in L.g.acts(0)


def test_burnout():
    L = Lab(); L.g.deck[0] = []; L.tr('Gust'); L.g.draw(0); assert L.names('hand') == ['Gust'] and L.g.pts[1] == 1
    L = Lab(); L.g.deck[0] = []; L.g.draw(0); assert L.g.over and L.g.winner == 1


def test_runes_reset():
    L = Lab(runes=0); L.g.rdy[0] = [3, 0, 0, 0, 0, 0]; L.g.rdeck[0] = [1] * 9; L.put('Recruit', 1, 2)
    L.play('Hextech Ray'); assert L.g.rdeck[0][0] == 0 and L.g.rdy[0][0] == 2 and L.g.exh[0][0] == 0
    L.next(0); assert sum(L.g.rdy[0]) == 4


def test_views():
    """Un joueur ne voit ni la main, ni les pioches, ni les cartes cachées adverses."""
    ds = [dict(DECKS['Vex'], name='A'), dict(DECKS['Diana'], name='B')]; n = 0
    for seed in range(12):
        ag = rand_agent(random.Random(seed)); g = Game.new(ds, seed, agents=[ag, ag])
        while not g.over:
            g.step(); n += 1
            if n % 9 == 0:
                for p in (0, 1):
                    v = g.view(p); q = 1 - p
                    for i in g.hand[q] + g.deck[q] + g.deck[p]:
                        assert v.cdef[i] is (g.cdef[i] if g.kn[i] >> p & 1 else HIDDEN)
                    for i in g.hand[p]:
                        assert v.cdef[i] is g.cdef[i]
                    for b, w in zip(g.bf[2:], v.bf[2:]):
                        if b.fd and b.fd[1] == q:
                            assert v.cdef[b.fd[0]] is (g.cdef[b.fd[0]] if g.kn[b.fd[0]] >> p & 1 else HIDDEN)      # Scuttle Crab la montre
                    assert v.rs == 0 and v.log is None and v.choices is None and v.agents is None
                    assert v.rdeck[p] == sorted(g.rdeck[p]) and v.rdeck[q] == sorted(g.rdeck[q])


def test_determinize():
    """Un monde possible garde tout ce que le joueur sait et rebat le reste, sans toucher à la vraie partie."""
    ds = [dict(DECKS['Vex'], name='A'), dict(DECKS['Kennen'], name='B')]; diff = 0
    for seed in range(8):
        ag = rand_agent(random.Random(seed)); g = Game.new(ds, seed, agents=[ag, ag])
        for k in range(150):
            if g.over:
                break
            g.step()
            if k % 10 == 0 and not g.over:
                p = k // 10 % 2; before = list(g.cdef); w = g.clone(); w.determinize(p, seed * 1000 + k); check(w)
                assert g.cdef == before
                for i, d in enumerate(g.cdef):
                    if g.kn[i] >> p & 1:
                        assert w.cdef[i] is d
                assert sorted(d.name for i, d in enumerate(w.cdef) if w.own[i] == 0) == sorted(d.name for i, d in enumerate(g.cdef) if g.own[i] == 0)
                diff += w.cdef != g.cdef
    assert diff > 50


def test_ids_uninformative():
    """Les identifiants sont tirés au hasard : ils ne trahissent pas la carte."""
    s = set()
    for seed in range(30):
        g = Game.new([DECKS['Vex'], DECKS['Kennen']], seed); s.add(g.cdef[0].name)
    assert len(s) > 10


def test_save_resume(tmp=None):
    """Fichier de parties : on s'arrête, on reprend, on obtient exactement les mêmes résultats."""
    import tempfile
    from riftbound import store
    from riftbound.agents import RandomAgent
    f = os.path.join(tempfile.mkdtemp(), 'x.jsonl')
    jobs = [store.job('Vex', 'Fiora', s, s % 2) for s in range(6)]
    store.run(jobs[:3], f, ('random', 'random'), procs=1); store.run(jobs, f, ('random', 'random'), procs=1)
    r = store.load(f); assert len(r) == 6
    open(f, 'a').write('{"coupee": ')                       # arrêt brutal au milieu d'une ligne
    assert len(store.load(f)) == 6
    a = store.replay(r[0]); assert a[0].winner == r[0]['w'] and a[0].pts == r[0]['pts'] and a[1]
