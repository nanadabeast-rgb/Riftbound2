"""Séries de parties sauvegardées : une ligne JSON par partie finie, reprise automatique après un arrêt."""
import json, os
from multiprocessing import Pool
from .engine import Game, DECKS
from .agents import make


def job(a, b, seed, first, bfs=None, decks=None):
    """decks : listes modifiées éventuelles (side, essais de cartes) ; sinon les listes du cahier des charges."""
    return {'a': a, 'b': b, 'seed': seed, 'first': first, 'bfs': bfs, 'decks': decks}


def key(j):
    return json.dumps([j['a'], j['b'], j['seed'], j['first'], j['bfs'], j['decks'], j.get('ag')], sort_keys=True)


def lists(j):
    return [dict(d, name=n) for d, n in zip(j['decks'] or (DECKS[j['a']], DECKS[j['b']]), (j['a'], j['b']))]


def play(j):
    ag = [make(n, j['seed'] * 2 + k) for k, n in enumerate(j['ag'])]
    g = Game.new(lists(j), j['seed'], first=j['first'], bfs=j['bfs'], agents=ag)
    g.keep = any(getattr(a, 'keep', False) for a in ag)
    g.run()
    return dict(j, w=g.winner, pts=g.pts, turns=g.turn, end=g.endreason, ch=[c[0] for c in g.choices],
                n=[c[1] for c in g.choices])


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
                save(play(j))
        elif todo:
            with Pool(procs) as po:
                for r in po.imap_unordered(play, todo):
                    save(r)
    return len(todo)
