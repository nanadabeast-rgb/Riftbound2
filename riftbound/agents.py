"""Joueurs. Un joueur est une fonction (partie, numéro, type de choix, options, contexte) -> indice.
Les joueurs qui réfléchissent reçoivent uniquement partie.view(p) ; voir Seer."""
import random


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


KINDS = {'random': RandomAgent}


def make(name, seed):
    return KINDS[name](seed)
