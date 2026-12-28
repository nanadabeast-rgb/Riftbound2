"""Joueur avancé : recherche Monte Carlo à information cachée.

À chaque décision importante :
 1. on tire des mondes possibles : main et carte cachée adverses, ordre des pioches et des runes sont
    redistribués au hasard parmi les cartes que le joueur n'a pas vues (Game.determinize) ;
 2. dans chaque monde, on essaie chaque option, puis le joueur simple joue la suite pour les deux camps
    jusqu'au début de mon prochain tour ;
 3. on note la position (value) et on garde l'option la meilleure en moyenne.
Toutes les options sont comparées dans les mêmes mondes. Les moins bonnes sont éliminées en route."""
from .engine import Illegal
from .policy import Simple
from . import value as V

# décisions laissées au joueur simple : sans enjeu ou presque
SKIP = {'trigorder', 'showdown', 'spendbuff', 'mode'}


class Search:
    keep = True

    def __init__(self, seed=0, n=8, h=1, eps=.25, tie=.004, m=24, cap=9, rep=3, prior=1.0, wf=None, own=1, x=0.0):
        self.seed = seed * 7919 + 17
        self.n = int(n); self.h = int(h); self.eps = eps; self.tie = tie; self.m = int(m)
        self.cap = int(cap); self.rep = int(rep); self.prior = prior
        self.pol = Simple(seed)
        self.W = V.load(wf) if wf else V.W       # wf=0 : poids écrits à la main
        self.x = x                # part de coups au hasard, seulement pour créer des parties d'apprentissage
        self.own = own; self.cnt = 0
        self.info = None          # détail de la dernière réflexion, pour relire les parties

    def __call__(self, g, p, kind, opts, it):
        if kind in SKIP or g.safe is None or (kind == 'source' and len(opts) == 2):
            return self.pol(g.view(p), p, kind, opts, it)
        base = self.pol(g.view(p), p, kind, opts, it)
        self.cnt += 1
        if self.x and self.pol.rnd() < self.x:
            return int(self.pol.rnd() * len(opts))
        since = [(-1, 0) if q != p and k == 'mulligan' else (i, n) for i, n, q, k in g.since]
        return self.think(g.safe, g.kn, p, kind, opts, base, since)

    def think(self, safe, kn, p, kind, opts, base, since):
        N = len(opts); t0 = safe.turn
        live = list(range(N)); S = [0.0] * N; C = 0; Q = [0.0] * N
        mull = kind == 'mulligan'
        rounds = [self.m] * 3 if mull else [self.n] * self.rep
        h = 4 if mull else self.h
        w = self.W.get(safe.names[p]) if self.own else None
        w = w or self.W['tous']
        k = 0; bad = 0
        for r, cnt in enumerate(rounds):
            done = 0
            while done < cnt and bad < 6 * cnt:
                k += 1
                sd = self.seed + self.cnt * 1009 + k * 131071
                wd = safe.clone(); wd.determinize(p, sd, kn)
                wd.choices = None; wd.log = None; wd.keep = False
                vals = []
                try:
                    for i in live:
                        c = wd.clone() if i != live[-1] else wd
                        x = Simple(sd, self.eps); y = Simple(sd + 1, self.eps)
                        c.agents = [x, y]
                        c.script = since + [(i, N)]
                        vals.append(self.roll(c, p, t0, h, w))
                except Illegal as e:
                    if str(e) != 'replay':
                        raise
                    bad += 1
                    continue
                done += 1; C += 1
                b = vals[live.index(base)] if base in live else 0
                for i, v in zip(live, vals):
                    S[i] += v; Q[i] += (v - b) ** 2
            if not C:
                self.info = None
                return base
            if len(live) <= 2 or r == len(rounds) - 1:
                break
            live.sort(key=lambda i: -S[i])
            live = live[:max(2, (len(live) + 1) // 2)] if len(live) > 3 else live[:2]
            if base not in live:
                live.append(base)
        best = max(live, key=lambda i: S[i])
        self.info = (C, {i: S[i] / C for i in live}, base)
        if best != base:
            # changer d'avis seulement si le gain dépasse le bruit
            d = (S[best] - S[base]) / C; se = (max(0, Q[best] / C - d * d) / C) ** .5
            if d < self.tie + self.prior * se * .5:
                return base
        return best

    def roll(self, c, p, t0, h, w):
        t1 = t0 + (h * 2 if (c.tp == p or t0 == 0) else h * 2 - 1)
        while not c.over:
            if c.turn >= t1 and c.ph == 5 and c.tp == p and not c.chain and not c.newtr and not c.sd:
                break
            c.step()
        return V.value(c, p, w)
