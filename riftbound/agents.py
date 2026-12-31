"""Joueurs. Un joueur est une fonction (partie, numéro, type de choix, options, contexte) -> indice.
Les joueurs qui réfléchissent reçoivent uniquement partie.view(p) ; voir Seer."""
import random
from .policy import Simple


class RandomAgent:
    """Joue au hasard. Ne consulte rien de la partie."""
    def __init__(self, seed=0):
        self.r = random.Random(seed)

    def __call__(self, g, p, kind, opts, it):
        n = len(opts)
        if kind in ('main', 'react', 'focus') and self.r.random() < (.05 if kind == 'main' else .4):
            return n - 1
        return self.r.randrange(n)


class Seer:
    """Base des joueurs qui réfléchissent : ne transmet à choose() que ce que le joueur a le droit de voir."""
    def __call__(self, g, p, kind, opts, it):
        return self.choose(g.view(p), p, kind, opts, it)

    def choose(self, v, p, kind, opts, it):
        raise NotImplementedError


class SimplePlayer(Seer):
    """Le joueur simple, qui ne reçoit que la vue du joueur."""
    def __init__(self, seed=0):
        self.s = Simple(seed)

    def choose(self, v, p, kind, opts, it):
        return self.s(v, p, kind, opts, it)


KINDS = {'random': RandomAgent, 'simple': SimplePlayer}


def make(name, seed):
    """« simple », « random », ou « mc », suivi éventuellement de réglages : « mc:n=12,h=1 »."""
    k, _, o = name.partition(':')
    if k == 'mc':
        from .search import Search
        return Search(seed, **{a: b if a in ('wf', 'im') else float(b) for a, b in
                               (x.split('=') for x in o.split(',') if x)})
    if k == 'imite':                 # joueur simple corrigé par les poids du fichier donné
        from . import imite
        x = SimplePlayer(seed); x.s.im = imite.load(imite.PATH if o in ('', 'der0') else o); x.s.der = int(o != 'der0'); return x
    return KINDS[k](seed)
