"""Séries de parties sauvegardées : une ligne JSON par partie finie, reprise automatique après un arrêt."""
import json, os, random
from multiprocessing import Pool
from .engine import Game, DECKS, ROOT
from .agents import make


LV = 2        # version des listes : 1 = séries 1 et 2 ; 2 = nouvelle liste de Vex (30 décembre 2026)
ANCIENS = json.load(open(os.path.join(ROOT, 'data', 'anciens.json'), encoding='utf8'))


def job(a, b, seed, first, bfs=None, decks=None):
    """decks : listes modifiées éventuelles (side, essais de cartes) ; sinon les listes du cahier des charges."""
    return {'a': a, 'b': b, 'seed': seed, 'first': first, 'bfs': bfs, 'decks': decks, 'lv': LV}


def key(j):
    return json.dumps([j['a'], j['b'], j['seed'], j['first'], j['bfs'], j['decks'], j.get('ag'), j.get('bo')] + ([j['lv']] if j.get('lv') and 'Vex' in (j['a'], j['b']) else []), sort_keys=True)


def lists(j):
    # une partie déjà jouée se relit avec les listes de son époque
    v = j.get('lv', 1 if 'ch' in j or 'games' in j else LV); o = {**DECKS, **ANCIENS.get(str(v), {})}
    return [dict(d, name=n) for d, n in zip(j['decks'] or (o[j['a']], o[j['b']]), (j['a'], j['b']))]


def play(j):
    ag = [make(n, j['seed'] * 2 + k) for k, n in enumerate(j['ag'])]
    g = Game.new(lists(j), j['seed'], first=j['first'], bfs=j['bfs'], agents=ag)
    g.keep = any(getattr(a, 'keep', False) for a in ag)
    g.run()
    r = dict(j, w=g.winner, pts=g.pts, turns=g.turn, end=g.endreason, ch=[c[0] for c in g.choices],
             n=[c[1] for c in g.choices])
    if g.keep:
        r['err'] = [getattr(a, 'err', []) for a in ag]
    return r


def swap(deck, plan):
    """Applique un plan de side [[sort, entre], ...] à une liste."""
    m = dict(deck['main'])
    for o, i in plan:
        m[o] -= 1; m[i] = m.get(i, 0) + 1
        if not m[o]:
            del m[o]
    return dict(deck, main=m)


def match(j):
    """Match en deux manches gagnantes : side après la 1re manche, champs de bataille tous différents,
    le perdant de la manche précédente commence (Tournament Rules 403, 406, 407)."""
    a, b, s = j['a'], j['b'], j['seed']; r = random.Random(s); base = lists(j)
    order = [r.sample(d['battlefields'], 3) for d in base]
    plan = [j['side'].get(a, {}).get(b, []), j['side'].get(b, {}).get(a, [])]
    sided = [swap(base[0], plan[0]), swap(base[1], plan[1])]
    w = [0, 0]; first = j['first']; games = []
    for k in range(3):
        g = play(dict(job(a, b, s * 3 + k, first, [order[0][k], order[1][k]], sided if k else base), ag=j['ag']))
        for x in ('a', 'b', 'ag', 'decks'):
            g.pop(x)
        games.append(g)
        if g['w'] >= 0:
            w[g['w']] += 1; first = 1 - g['w']
        if max(w) == 2:
            break
    return dict(j, w=0 if w[0] > w[1] else 1 if w[1] > w[0] else -1, score=w, games=games)


def one(j):
    return match(j) if j.get('bo') == 3 else play(j)


def replay(r):
    """Rejoue une partie sauvegardée à l'identique ; renvoie (partie finie, récit)."""
    log = []
    g = Game.new(lists(r), r['seed'], first=r['first'], bfs=r['bfs'], log=log)
    g.script = list(zip(r['ch'], r['n']))
    g.run()
    return g, log


def load(path):
    out = []
    if os.path.exists(path):
        for l in open(path, encoding='utf8'):
            try:
                out.append(json.loads(l))
            except ValueError:
                pass            # ligne coupée par un arrêt brutal : la partie sera rejouée
    return out


def run(jobs, path, agents, procs=4, progress=None):
    """Joue les parties manquantes et les ajoute au fichier au fur et à mesure."""
    jobs = [dict(j, ag=list(agents)) for j in jobs]
    done = {key(r) for r in load(path)}
    todo = [j for j in jobs if key(j) not in done]
    if os.path.exists(path) and os.path.getsize(path):
        with open(path, 'rb') as f:
            f.seek(-1, 2); cut = f.read(1) != b'\n'
        if cut:
            open(path, 'a').write('\n')
    with open(path, 'a', encoding='utf8') as f:
        def save(r):
            f.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n'); f.flush()
            if progress:
                progress(r)
        if procs == 1:
            for j in todo:
                save(one(j))
        elif todo:
            with Pool(procs) as po:
                for r in po.imap_unordered(one, todo):
                    save(r)
    return len(todo)
