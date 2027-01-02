"""Une partie complète bot contre bot, sans affichage.
 python3 -m tools.partie Draven Fiora --premier 0 --graine 41 --niveaux fort,rapide [--champs "Forge of the Fluft,Risen Altar"] [--json]
Le joueur 0 est le premier deck cité, le joueur 1 le second. --premier : 0, 1 ou -1 (tiré avec la graine)."""
import json
from riftbound import store
from riftbound.agents import make
from riftbound.cards import CARDS, DECKS
from riftbound.engine import Game

# les mêmes réglages que dans la page (web/jeu.py)
NIVEAUX = {'fort': 'mc:n=12,rep=2,deep=4,plus=4,plan=2,fin=600,util=2,im=1,wf=1,dev=4',
           'normal': 'mc:n=5,rep=1,deep=4,plan=2,fin=150,util=2,im=1,wf=1',
           'rapide': 'imite', 'hasard': 'random'}


def jouer(deck0, deck1, premier=-1, graine=1, niveau0='fort', niveau1='fort', champs=None, dire=None, agents=None):
    """Joue la partie. dire(texte) reçoit chaque ligne du récit au fur et à mesure. agents : deux joueurs à soi, à la place des niveaux.
    Rend un dictionnaire : gagnant (0, 1, ou -1), points, tours, raison, et ch / n, les choix qui permettent de relire la partie."""
    for d in (deck0, deck1):
        if d not in DECKS:
            raise ValueError(f'Deck inconnu : {d}. Decks possibles : ' + ', '.join(DECKS))
    for n in (niveau0, niveau1):
        if n not in NIVEAUX and not agents:
            raise ValueError(f'Niveau inconnu : {n}. Niveaux possibles : ' + ', '.join(NIVEAUX))
    for p, c in enumerate(champs or []):
        if c not in DECKS[(deck0, deck1)[p]]['battlefields']:
            raise ValueError(f'{c} n’est pas un champ de bataille de ' + (deck0, deck1)[p])
    first = premier if premier in (0, 1) else None
    j = store.job(deck0, deck1, graine, first, list(champs) if champs else None)
    ag = agents or [make(NIVEAUX[n], graine * 2 + k) for k, n in enumerate((niveau0, niveau1))]
    log = []; g = Game.new(store.lists(j), graine, first=first, bfs=j['bfs'], agents=ag, log=log); g.keep = True
    if deck0 == deck1:
        g.names = [deck0 + ' (joueur 0)', deck1 + ' (joueur 1)']
    vu = 0
    while not g.over:
        g.step()
        while dire and vu < len(log):
            dire(log[vu]); vu += 1
    return dict(j, first=g.first, niveaux=[niveau0, niveau1], gagnant=g.winner, points=list(g.pts), tours=g.turn, raison=g.endreason,
                ch=[c[0] for c in g.choices], n=[c[1] for c in g.choices])


def resume(r):
    n = (r['a'], r['b']); w = r['gagnant']
    return f"Score final : {n[0]} (joueur 0) {r['points'][0]} - {r['points'][1]} {n[1]} (joueur 1), {r['tours']} tours. " + \
        (f'Gagnant : {n[w]} (joueur {w}).' if w >= 0 else 'Pas de gagnant.')


def jouer_json(txt, dire=None):
    """Même chose avec des textes JSON, pour Node.js."""
    r = jouer(**json.loads(txt), dire=dire); return json.dumps(dict(r, resume=resume(r)))


if __name__ == '__main__':
    import argparse, sys, time
    a = argparse.ArgumentParser(description='Une partie bot contre bot, sans affichage.')
    a.add_argument('deck0'); a.add_argument('deck1')
    a.add_argument('--premier', type=int, default=-1, choices=(-1, 0, 1)); a.add_argument('--graine', type=int, default=1)
    a.add_argument('--niveaux', default='fort,fort', help='niveau du joueur 0, niveau du joueur 1')
    a.add_argument('--champs', help='champ du joueur 0, champ du joueur 1')
    a.add_argument('--json', action='store_true', help='afficher seulement le résultat, en JSON')
    o = a.parse_args(); n = o.niveaux.split(','); t = time.time()
    try:
        r = jouer(o.deck0, o.deck1, o.premier, o.graine, n[0], n[-1], [c.strip() for c in o.champs.split(',')] if o.champs else None,
                  None if o.json else lambda s: print(s, flush=True))
    except ValueError as e:
        sys.exit(str(e))
    print(json.dumps(r, ensure_ascii=False) if o.json else f'\n{resume(r)} ({time.time() - t:.0f} s)')
