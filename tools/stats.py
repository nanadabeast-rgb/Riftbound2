"""Extrait d'une partie sauvegardée tout ce qui sert au rapport, en la rejouant."""
import re, sys, json, gzip, os
from multiprocessing import Pool
from riftbound import store
from riftbound.engine import Game
from riftbound.cards import CARDS
from riftbound.value import value, W


def side(g, p):
    return {'deck': g.nm(p), 'adv': g.nm(1 - p), 'debut': int(g.first == p)}


def game(r):
    """Deux fiches (une par joueur)."""
    log = []; names = (r['a'], r['b'])
    g = Game.new(store.lists(r), r['seed'], first=r['first'], bfs=r['bfs'], log=log)
    g.script = list(zip(r['ch'], r['n'])); cd = g.cdef
    F = [side(g, p) for p in (0, 1)]
    h0 = [g.hand[p][:] for p in (0, 1)]; g.step()
    # après le mulligan ; le premier joueur n'a pas encore pioché
    for p in (0, 1):
        n = len(h0[p]); kept = [i for i in h0[p] if i in g.hand[p]]
        F[p].update(main0=[cd[i].name for i in h0[p]], garde=[cd[i].name for i in kept],
                    rend=[cd[i].name for i in h0[p] if i not in kept], main1=[cd[i].name for i in g.hand[p][:n]],
                    joue={}, vues=set(g.hand[p]), libre=0, perdues=0, gagnees=0, defperdue=0, conq=0, tenu=0, gache=0,
                    cachees=0, pose=0, pic=0.0, chute=[0.0, 0, 0], runes_fin=[], points=[])
    F[0]['champ'], F[1]['champ'] = g.bf[2].d.name, g.bf[3].d.name
    last = [.5, .5]; k = len(log); t = g.turn; atk = None; rl = [0, 0]
    while 1:
        over = g.over
        if g.ph == 5 and not over:
            rl[g.tp] = sum(g.rdy[g.tp])
        n0 = len(log)
        if not over:
            tt, tp = g.turn, g.tp; own = [g.bf[l].ctl for l in (2, 3)]
            g.step()
            if g.turn != tt or g.over:
                F[tp]['runes_fin'].append(rl[tp])
                for p in (0, 1):
                    F[p]['points'].append(g.pts[p])
        for l in log[n0:]:
            for p in (0, 1):
                me = names[p] if names[0] != names[1] else None
                if me is None or not l.startswith(me + ' '):
                    continue
                x = l[len(me) + 1:]
                m = re.match(r'joue (.+?)(?: \((?:champion|carte cachée|depuis [^)]*)\))?(?: sur | → | \+| \[|$)', x)
                if m:
                    c = m[1]; F[p]['joue'].setdefault(c, tt)
                elif x.startswith('conquiert'):
                    F[p]['conq'] += 1
                elif x.startswith('tient'):
                    F[p]['tenu'] += 1
                elif x.startswith('gagne le combat'):
                    F[p]['gagnees'] += 1
                    if atk == p:
                        F[1 - p]['defperdue'] += 1
                    elif atk == 1 - p:
                        F[1 - p]['perdues'] += 1
                    atk = None
                elif x.startswith('prend le contrôle') and atk is None and p == g.tp:
                    F[1 - p]['libre'] += 1
                elif x.startswith('cache une carte'):
                    F[p]['cachees'] += 1
            m = re.match(r'-- Combat à .* : (.+) attaque', l)
            if m:
                atk = names.index(m[1]) if names[0] != names[1] else None
            if l.startswith('La carte cachée') and 'perdue' in l:
                F[1 - g.tp]['gache'] += 1
        for p in (0, 1):
            F[p]['vues'].update(g.hand[p]); F[p]['vues'].update(i for i in g.trash[p] if g.own[i] == p)
        if over:
            break
        if g.turn > t and g.ph == 5 and not g.chain and not g.newtr and not g.sd and not g.over:
            t = g.turn; p = g.tp; v = value(g, p, W.get(names[p])); F[p]['pic'] = max(F[p]['pic'], v)
            d = last[p] - v; last[p] = v
            if d > F[p]['chute'][0]:
                F[p]['chute'] = [round(d, 3), t, 0]
    own = [set(), set()]
    for p in (0, 1):
        f = F[p]; f['vues'] = sorted(cd[i].name for i in f['vues'] if g.own[i] == p and i != g.champ[p])
        f['win'] = int(g.winner == p); f['tours'] = g.turn; f['mull'] = len(f['rend'])
        # main de départ (après mulligan) avec au moins une unité ou un équipement à 3 énergies ou moins
        f['depart'] = int(any(CARDS[c].typ != 'S' and CARDS[c].E <= 3 for c in f['main1'])); f['pic'] = round(f['pic'], 3); f['seed'] = r['seed']
        f['ecart'] = g.pts[p] - g.pts[1 - p]
    return F


def games(path):
    """Toutes les manches d'un fichier de parties ou de matchs."""
    out = []
    for r in store.load(path):
        if 'games' in r:
            sd = [store.swap(d, r['side'].get(x, {}).get(y, [])) for d, x, y in
                  zip(store.lists(dict(r, decks=None)), (r['a'], r['b']), (r['b'], r['a']))]
            for k, x in enumerate(r['games']):
                out.append(dict(x, a=r['a'], b=r['b'], decks=sd if k else None, manche=k))
        else:
            out.append(r)
    return out


def extract(path):
    with Pool(4) as po:
        return [f for F in po.imap(game, games(path), 16) for f in F]


if __name__ == '__main__':
    F = extract(sys.argv[1]); print(len(F)); print(json.dumps(F[0], ensure_ascii=False)); print(json.dumps(F[1], ensure_ascii=False))
