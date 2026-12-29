"""Joueur avancé : recherche Monte Carlo à information cachée.

À chaque décision importante :
 1. on tire des mondes possibles : main et carte cachée adverses, ordre des pioches et des runes sont
    redistribués au hasard parmi les cartes que le joueur n'a pas vues (Game.determinize) ;
 2. dans chaque monde, on essaie chaque option, puis le joueur simple joue la suite pour les deux camps
    jusqu'au début de mon prochain tour ;
 3. on note la position (value) et on garde l'option la meilleure en moyenne.
Toutes les options sont comparées dans les mêmes mondes. Les moins bonnes sont éliminées en route."""
from .engine import Illegal
from .policy import Simple, FX
from . import value as V

# décisions laissées au joueur simple : sans enjeu ou presque
SKIP = {'trigorder', 'showdown', 'spendbuff', 'mode'}


def nom(g, p, a):
    """Coup en abrégé : « jouer:Carte », « attaquer », « prendre » (champ libre), « finir », « passer »..."""
    k = a[0]
    if k in ('play', 'hide'):
        fd = k == 'play' and len(a) > 2 and a[2] == 'fd'
        return ('cacher:' if k == 'hide' else 'dévoiler:' if fd else 'jouer:') + g.cdef[a[1]].name
    if k == 'move':
        return 'reculer' if a[1] < 2 else 'attaquer' if g.has(a[1], 1 - p) else 'prendre' if g.bf[a[1]].ctl != p else 'renforcer'
    if k == 'equip':
        return 'équiper:' + g.objs[a[1]].d.name
    return {'end': 'finir', 'pass': 'passer', 'leg': 'légende', 'emp': 'empower'}.get(k, k)


class Search:
    keep = True

    def __init__(self, seed=0, n=8, h=1, eps=.25, tie=.004, m=24, cap=9, rep=3, prior=2.0, wf=None, own=1, x=0.0, b=0.0, two=1, mt=1, util=0):
        self.seed = seed * 7919 + 17
        self.n = int(n); self.h = int(h); self.eps = eps; self.tie = tie; self.m = int(m)
        self.cap = int(cap); self.rep = int(rep); self.prior = prior
        self.pol = Simple(seed)
        self.W = V.load(wf) if wf else V.W       # wf=0 : poids écrits à la main
        self.util = int(util)     # 1 : pas de sort de force dans un affrontement sans adversaire ; 2 : ni pendant sa phase principale
        self.two = two; self.mt = mt      # mt=1 : mulligan donné par la table, sans simulation
        self.b = b                # part de l'évaluation prise dès le début du tour adverse
        self.x = x                # part de coups au hasard, seulement pour créer des parties d'apprentissage
        self.own = own; self.cnt = 0
        self.err = []             # erreurs évitées, pour le rapport
        self.info = None          # détail de la dernière réflexion, pour relire les parties

    def __call__(self, g, p, kind, opts, it):
        if kind in SKIP or g.safe is None or (kind == 'source' and len(opts) == 2) or (self.mt and kind == 'mulligan'):
            return self.pol(g.view(p), p, kind, opts, it)
        if self.util and kind in ('focus', 'react', 'main'):
            k = [i for i, o in enumerate(opts) if not self.vain(g, p, kind, o)]
            if len(k) < len(opts):
                return self.trie(g, p, kind, opts, it, k)
        base = self.pol(g.view(p), p, kind, opts, it)
        self.cnt += 1
        if self.x and self.pol.rnd() < self.x:
            return int(self.pol.rnd() * len(opts))
        since = [(-1, 0) if q != p and k == 'mulligan' else (i, n) for i, n, q, k in g.since]
        r = self.think(g.safe, g.kn, p, kind, opts, base, since)
        if r != base and self.info and kind in ('main', 'focus', 'react'):
            # erreur évitée : ce que le joueur simple aurait fait, ce qui est joué, gain estimé (en points de victoire)
            S = self.info[1]; d = round(100 * (S[r] - S[base]), 1)
            if d >= 2:
                self.err.append([g.turn, kind, nom(g, p, opts[base]), nom(g, p, opts[r]), d])
        return r

    def vain(self, g, p, kind, o):
        """Sort de force joué depuis la main alors que rien ne menace : il servirait mieux plus tard."""
        if o[0] != 'play' or FX.get(g.cdef[o[1]].name, ('',))[0] not in ('pump', 'atk'):
            return False
        if kind == 'main':
            return self.util > 1
        if any(c.ctl != p for c in g.chain):
            return False
        return g.sd is None or not g.has(g.sd.loc, 1 - p)

    def trie(self, g, p, kind, opts, it, k):
        """Réfléchit seulement parmi les options k."""
        if len(k) == 1:
            return k[0]
        q = [opts[i] for i in k]; b = self.pol(g.view(p), p, kind, q, it); self.cnt += 1
        return k[self.think(g.safe, g.kn, p, kind, q, b, [(i, n) for i, n, _, _ in g.since], (k, len(opts)))]

    def think(self, safe, kn, p, kind, opts, base, since, sub=None):
        N = len(opts); t0 = safe.turn
        two = self.two and kind == 'main'      # chaque coup est suivi de deux façons : continuer le tour, ou s'arrêter là
        T = [0.0] * N; R = [0.0] * N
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
                        v = []
                        for m in ((0, 1) if two and i < N - 1 else (0,)):
                            c = wd.clone()
                            x = Simple(sd, self.eps); y = Simple(sd + 1, self.eps)
                            c.agents = [x, y]
                            if m:
                                c.agents[p].halt = t0
                            c.script = since + [(sub[0][i], sub[1]) if sub else (i, N)]
                            v.append(self.roll(c, p, t0, h, w))
                        vals.append(v)
                except Illegal as e:
                    if str(e) != 'replay':
                        raise
                    bad += 1
                    continue
                done += 1; C += 1
                for i, v in zip(live, vals):
                    T[i] += v[0]; R[i] += v[-1]
                pick = [v[T[i] < R[i]] if len(v) > 1 else v[0] for i, v in zip(live, vals)]
                b = pick[live.index(base)]
                for i, v in zip(live, pick):
                    S[i] = max(T[i], R[i]); Q[i] += (v - b) ** 2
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
        b = self.b; q = 1 - p; mid = None
        w2 = (self.W.get(c.names[q]) if self.own else None) or self.W['tous']
        while not c.over:
            if b and mid is None and c.tp == q and c.turn == t1 - 1 and t1 > t0 + 1 and c.ph == 5 and not c.chain \
                    and not c.newtr and not c.sd:
                mid = 1 - V.value(c, q, w2)
                if b >= 1:
                    return mid
            if c.turn >= t1 and c.ph == 5 and c.tp == p and not c.chain and not c.newtr and not c.sd:
                break
            c.step()
        v = V.value(c, p, w)
        return v if mid is None else b * mid + (1 - b) * v
