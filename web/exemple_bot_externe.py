"""Modèle pour brancher un bot extérieur (joueur 0) contre le nôtre (joueur 1), avec le code source Python, sans compilation.
 python3 web/exemple_bot_externe.py Draven Fiora 0 41 fort
Ici le bot extérieur joue au hasard : remplacer la fonction choisir()."""
import json, os, random, sys
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(ICI), ICI]
from riftbound.engine import Game
if not hasattr(Game, 'cdfs'):                 # la copie compilée renomme « cdef » en « cdfs », que web/jeu.py utilise
    Game.cdfs = property(lambda g: g.cdef)
import jeu

R = random.Random(1)


def choisir(position):
    """Reçoit la position (voir LISEZMOI.md). Rend le numéro de l'option, et pour un déplacement les unités à déplacer."""
    o = R.choice(position['question']['opts'])
    return o['i'], [R.choice(o['uids'])] if o.get('uids') else None


def partie(moi='Draven', lui='Fiora', premier=0, graine=41, niveau='rapide', choisir=choisir, dire=print):
    J = jeu.Jeu(moi, lui, graine, premier, niveau); e = json.loads(J.suite()); vu = 0
    while True:
        for l in e['journal'][vu:]:
            dire(l)
        vu = len(e['journal'])
        if e['fini']:
            return e
        e = json.loads(J.repondre(*choisir(e)))


if __name__ == '__main__':
    a = sys.argv[1:] + ['Draven', 'Fiora', '0', '41', 'rapide'][len(sys.argv) - 1:]
    e = partie(a[0], a[1], int(a[2]), int(a[3]), a[4]); s = [j['pts'] for j in e['joueurs']]
    print(f"\nScore final : {a[0]} (bot extérieur) {s[0]} - {s[1]} {a[1]} (notre bot), {e['tour']} tours.")
