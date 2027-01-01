"""Joueur avancé : recherche Monte Carlo à information cachée.

À chaque décision importante :
 1. on tire des mondes possibles : main et carte cachée adverses, ordre des pioches et des runes sont
    redistribués au hasard parmi les cartes que le joueur n'a pas vues (Game.determinize) ;
 2. dans chaque monde, on essaie chaque option, puis le joueur simple joue la suite pour les deux camps
    jusqu'au début de mon prochain tour ;
 3. on note la position (value) et on garde l'option la meilleure en moyenne.
Toutes les options sont comparées dans les mêmes mondes. Les moins bonnes sont éliminées en route."""
import math
from .engine import Illegal
from .policy import Simple, FX, BAD, val, PLAN, RANIME, juge, decisif, danger, cache_vaine, garder_cle, offrande, derniere, perdu
from . import value as V, imite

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


def cle(g, a):
    """Nom d'un coup, le même dans tous les mondes imaginés."""
    k = a[0]
    return (k, g.cdef[a[1]].name, a[2]) if k in ('play', 'hide') else (k, g.objs[a[1]].d.name) if k in ('equip', 'emp') else a


class Suite:
    """Suite d'un coup étudié, pour les deux joueurs. Au début, chacun suit les règles simples ; au fil des mondes, il essaie
    d'autres coups et retient ceux qui marchent le mieux en moyenne. Le choix dépend seulement des coups déjà vus,
    jamais des cartes cachées du monde en cours. L'adversaire répond avec les cartes tirées selon sa liste."""
    fast = 1

    def __init__(self, pol, tree, path, seen, deep, c, wide):
        self.pol = pol; self.tree = tree; self.path = path; self.seen = seen; self.deep = deep; self.c = c; self.wide = wide

    def __call__(self, g, p, kind, opts, it):
        self.pol.sc = None
        b = self.pol(g, p, kind, opts, it)
        if len(self.path) >= self.deep or kind not in ('main', 'focus', 'react'):
            return b
        sc = self.pol.sc
        if sc is None or len(sc) != len(opts):
            return b
        key = (p,) + tuple(self.path); node = self.tree.get(key)
        if node is None:
            node = self.tree[key] = {}
        lab = [cle(g, a) for a in opts]; n = 0; old = []; new = []
        for i, l in enumerate(lab):
            x = node.get(l)
            if x is None:
                if sc[i] > BAD + 1:
                    new.append(i)
            else:
                old.append((i, x)); n += x[0]
        if lab[b] not in node:
            r = b
        elif new and len(old) < 1 + self.wide * n ** .5:
            z = len(opts) - 1                 # « s'arrêter là » est essayé en premier, puis l'ordre des règles simples
            r = z if z in new else max(new, key=lambda i: sc[i])
        else:
            u = self.c * math.log(n + 1) ** .5
            r = max(old, key=lambda t: t[1][1] / t[1][0] + u / t[1][0] ** .5)[0]
        x = node.setdefault(lab[r], [0, 0.0])
        self.path.append((p, lab[r])); self.seen.append((p, x))
        return r


class Passe:
    """Ne joue plus aucune carte : sert à voir ce qui arrive si tout le monde passe."""
    fast = 1

    def __init__(self, pol):
        self.pol = pol

    def __call__(self, g, p, kind, opts, it):
        return len(opts) - 1 if kind in ('main', 'focus', 'react') else self.pol(g, p, kind, opts, it)


class Fin:
    """Cherche une suite de coups qui gagne pendant ce tour. Essaie, monde après monde, des suites entières et retient
    celles qui marchent, y compris les cibles et les coûts en option. Le choix dépend seulement des coups déjà vus."""
    fast = 1

    def __init__(self, pol, tree, path, seen, sur):
        self.pol = pol; self.tree = tree; self.path = path; self.seen = seen; self.sur = sur

    def __call__(self, g, p, kind, opts, it):
        b = self.pol(g, p, kind, opts, it); N = len(opts)
        if N < 2:
            return b
        lab = [cle(g, a) if type(a) is tuple else (kind, a) for a in opts]
        key = tuple(self.path); node = self.tree.get(key)
        if self.sur:                              # vérification : la meilleure suite trouvée, sans rien essayer d'autre
            r = b
            if node:
                k = [i for i in range(N) if lab[i] in node]
                if k:
                    r = max(k, key=lambda i: node[lab[i]][0])
        else:
            if node is None:
                node = self.tree[key] = {}
            new = [i for i in range(N) if lab[i] not in node]; n = sum(x[0] for x in node.values())
            if new and (len(new) == N or len(node) < 1 + n ** .6):
                r = b if b in new else new[int(self.pol.rnd() * len(new))]
            else:
                u = .5 * math.log(n + 1) ** .5
                r = max((i for i in range(N) if lab[i] in node), key=lambda i: node[lab[i]][1] / node[lab[i]][0] + u / node[lab[i]][0] ** .5)
            self.seen.append(node.setdefault(lab[r], [0, 0.0]))
        self.path.append(lab[r])
        return r


class Search:
    keep = True

    def __init__(self, seed=0, n=8, h=1, eps=.25, tie=.004, m=24, cap=9, rep=3, prior=2.0, wf=None, own=1, x=0.0, b=0.0, two=1, mt=1, util=0, deep=0, c=.12, wide=.25, opp=1, plus=0, soi=1, cible=1, plan=2, fin=0, loin=0, abri=.1, im=None, imb=1, dev=0):
        self.dev = int(dev)       # avant de finir le tour avec une unité encore jouable : nombre de parties entières pour comparer
        self.im = imite.load(imite.PATH if im == '1' else im) if im else None      # suites imaginées jouées avec ce qui a été appris des parties fortes
        self.pol_im = imb
        self.abri = abri         # avant de finir le tour, cacher Stranger pour protéger un champ si cela coûte moins que cette valeur (0 : règle coupée)
        self.loin = int(loin)     # avant de jouer, comparer les coups jusqu'à la fin de la partie : nombre de mondes par coup
        self.fin = int(fin)       # à 6 points ou plus, nombre de suites essayées pour gagner pendant ce tour
        self.seed = seed * 7919 + 17
        self.n = int(n); self.h = int(h); self.eps = eps; self.tie = tie; self.m = int(m)
        self.cap = int(cap); self.rep = int(rep); self.prior = prior
        self.pol = Simple(seed); self.soi = self.pol.soi = int(soi); self.plan = int(plan); self.pol.plan = min(self.plan, 2); self.pol.im = self.im if imb else None  # 3 : le plan compte aussi dans l'évaluation
        self.cible = int(cible)   # entre deux unités adverses qui mourraient, ne pas gaspiller le sort sur la petite
        self.W = V.load(V.ARBRES if wf == '1' else wf) if wf else V.W       # wf=0 : poids écrits à la main
        self.util = int(util)     # 1 : pas de sort de force dans un affrontement sans adversaire ; 2 : seulement s'il change le résultat (combat, unité tuée ou sauvée), jamais sur l'adversaire ; 3 : et les leçons des 100 parties (essai, non retenu : 52 victoires au lieu de 53)
        self.plus = int(plus)     # séries en plus quand les deux meilleurs coups sont presque à égalité
        self.opp = opp            # opp=0 : seul mon plan est étudié, l'adversaire suit les règles simples
        self.deep = int(deep); self.c = c; self.wide = wide      # deep : nombre de coups prévus après celui étudié
        self.two = two and not deep; self.mt = mt      # mt=1 : mulligan donné par la table, sans simulation
        self.b = b                # part de l'évaluation prise dès le début du tour adverse
        self.x = x                # part de coups au hasard, seulement pour créer des parties d'apprentissage
        self.own = own; self.cnt = 0
        self.err = []             # erreurs évitées, pour le rapport
        self.info = None          # détail de la dernière réflexion, pour relire les parties

    def __call__(self, g, p, kind, opts, it):
        r = self.choix(g, p, kind, opts, it)
        if self.util > 1 and (kind == 'focus' or kind == 'react') and opts[r][0] == 'pass':
            x = derniere(g, p, kind, opts)
            return x if x >= 0 else self.sauver(g, p, kind, opts, r)
        if self.util > 1 and kind == 'main' and opts[r][0] == 'move' and opts[r][1] < 2:
            # je quitte mon champ avec ma seule unité au front : dévoiler d'abord la carte qui y est cachée
            u = [o for o in g.units(ctl=p) if o.loc >= 2]
            if len(u) == 1 and g.bf[u[0].loc].fd and g.bf[u[0].loc].fd[1] == p:
                for i, o in enumerate(opts):
                    if o[0] == 'play' and o[2] == 'fd' and o[1] == g.bf[u[0].loc].fd[0]:
                        return i
        return r

    def sauver(self, g, p, kind, opts, r):
        """Je m'apprête à passer : si, sans autre action, le champ de ma carte cachée est perdu, la dévoiler (elle serait défaussée pour rien)."""
        F = [(i, l) for i, o in enumerate(opts) if o[0] == 'play' and o[2] == 'fd' for l in g.bfl() if g.bf[l].fd and g.bf[l].fd[0] == o[1]]
        if not F or g.safe is None:
            return r
        self.cnt += 1; since = [(-1, 0) if q != p and k == 'mulligan' else (i, n) for i, n, q, k in g.since]
        c = g.safe.clone(); c.determinize(p, self.seed + self.cnt * 997, g.kn); c.choices = None; c.log = None; c.keep = False
        x = Passe(Simple(1)); y = Passe(Simple(2)); c.agents = [x, y]; c.script = since + [(r, len(opts))]; t = c.turn
        try:
            c.step()
            while not c.over and c.turn == t and (c.chain or c.newtr or kind == 'focus' and c.sd):
                c.step()
        except Illegal as e:
            if str(e) != 'replay':
                raise
            return r
        for i, l in F:
            if c.bf[l].ctl != p and not c.bf[l].fd:
                return i
        return r

    def choix(self, g, p, kind, opts, it):
        if kind in SKIP or g.safe is None or (kind == 'source' and len(opts) == 2) or (self.mt and kind == 'mulligan'):
            return self.pol(g.view(p), p, kind, opts, it)
        if self.fin and g.tp == p and g.pts[p] >= 6 and len(opts) > 1:
            f = self.gagner(g, p, kind, opts)
            if f and f[1] >= .25 and (f[1] >= .9 or not self.interdit(g, p, kind, opts[f[0]], it)):
                self.info = None
                r = f[0] if f[1] >= .9 else self.normal(g, p, kind, opts, it)
                if r != f[0] and (self.info is None or r not in self.info[1] or f[1] > self.info[1][r] + .03):
                    r = f[0]
                if r == f[0]:
                    self.info = (40, {r: f[1]}, r)
                return r
        r = self.normal(g, p, kind, opts, it)
        # à 6 points ou plus, la suite jouée vite rate trop de tours gagnants pour servir de juge
        if self.dev and kind == 'main' and opts[r][0] == 'end' and g.pts[p] < 6:
            # leçon de la partie Vex - Rek'Sai de l'utilisateur, tour 4 : ne pas s'arrêter quand on peut encore se développer
            L = [i for i, o in enumerate(opts) if o[0] == 'play' and g.cdef[o[1]].typ == 'U' or o[0] == 'hide']
            if any(opts[i][0] == 'play' for i in L):
                return self.verifie(g, p, kind, opts, it, r, self.dev, L)
        return self.verifie(g, p, kind, opts, it, r, self.loin) if self.loin and g.pts[p] < 6 and len(opts) > 1 and kind not in SKIP else r

    def verifie(self, g, p, kind, opts, it, r, N, L=None):
        """Compare le coup choisi aux autres en jouant la partie jusqu'au bout dans des mondes tirés au hasard. Un autre coup doit
        gagner nettement plus souvent, sur des mondes neufs, pour le remplacer."""
        n = len(opts); L = [i for i in range(n) if i == r or (L is None or i in L) and not self.interdit(g, p, kind, opts[i], it)]
        if self.plan > 1 and kind == 'discard' and self.util > 1:
            L = [i for i in L if i == r or not garder_cle(g, p, opts[i]) and g.cdef[opts[i]].name not in RANIME]
        if len(L) < 2:
            return r
        bruit = self.eps if N == self.loin else 0.0
        since = [(-1, 0) if q != p and k == 'mulligan' else (i, m) for i, m, q, k in g.since]; self.cnt += 1

        def joue(i, sd):
            c = g.safe.clone(); c.determinize(p, sd, g.kn); c.choices = None; c.log = None; c.keep = False
            x = Simple(sd, bruit); y = Simple(sd + 1, bruit); x.soi = y.soi = self.soi; x.plan = y.plan = min(self.plan, 2); x.im = y.im = self.im
            c.agents = [x, y]; c.script = since + [(i, n)]; c.run()
            return int(c.winner == p)

        def serie(L, a, b):
            V = {i: [] for i in L}
            for k in range(a, b):
                try:
                    v = [joue(i, self.seed + self.cnt * 1021 + k * 131071) for i in L]
                except Illegal as e:
                    if str(e) != 'replay':
                        raise
                    continue
                for i, x in zip(L, v):
                    V[i].append(x)
            return V
        V = serie(L, 0, N)
        if not V[r]:
            return r
        b = max((i for i in L if i != r), key=lambda i: sum(V[i])); m = len(V[r])
        if sum(V[b]) - sum(V[r]) < .04 * m:
            return r
        V = serie([r, b], N, 5 * N); m = len(V[r]); d = [x - y for x, y in zip(V[b], V[r])]
        if m < 2 * N:
            return r
        a = sum(d) / m; e = (sum((x - a) ** 2 for x in d)) ** .5 / m
        if a > .03 and a > 1.6 * e:
            if kind in ('main', 'focus', 'react'):
                self.err.append([g.turn, 'loin', nom(g, p, opts[r]), nom(g, p, opts[b]), round(100 * a, 1)])
            return b
        return r

    def interdit(self, g, p, kind, o, it):
        """Coup que les consignes excluent : sort sans effet, ou sort de force sur le mauvais camp."""
        if self.util < 2:
            return False
        if kind == 'target' and it.kind == 'card' and o in g.objs and it.d.typ == 'S' and FX.get(it.d.name, ('',))[0] == 'dmg':
            return g.objs[o].ctl == p
        if kind == 'target' and it.kind == 'card' and FX.get(it.d.name, ('',))[0] == 'counter' and any(c.uid == o and c.ctl == p for c in g.chain):
            return True
        if kind == 'target' and it.kind == 'card' and o in g.objs and it.d.name in ('Discipline', 'Stupefy', 'Smoke Screen'):
            return (g.objs[o].ctl == p) != (it.d.name == 'Discipline')
        return kind in ('main', 'focus', 'react') and self.vain(g, p, kind, o)

    def gagner(self, g, p, kind, opts):
        """(coup, chance de gagner pendant ce tour), ou None. Les cartes cachées sont tirées au hasard à chaque essai."""
        safe = g.safe; t0 = safe.turn; tree = {}; since = [(-1, 0) if q != p and k == 'mulligan' else (i, n) for i, n, q, k in g.since]
        self.cnt += 1; ok = 0; w = 0; m = 0; N = len(opts); root = [[0, 0.0] for _ in opts]; l = 0
        for k in range(self.fin + 40):
            sur = k >= self.fin
            if k == self.fin and not ok:
                return None
            sd = self.seed + self.cnt * 1013 + k * 131071
            c = safe.clone(); c.determinize(p, sd, g.kn); c.choices = None; c.log = None; c.keep = False
            x = Simple(sd, 0 if sur else 1.0); y = Simple(sd + 1, self.eps); x.soi = y.soi = self.soi; x.plan = y.plan = min(self.plan, 2); x.im = y.im = self.im
            if sur:
                l = max(range(N), key=lambda i: root[i][0])
            elif k < N:
                l = k
            else:
                u = .5 * math.log(k + 1) ** .5; l = max(range(N), key=lambda i: root[i][1] / (root[i][0] or 1) + u / (root[i][0] or 1) ** .5)
            path = [l]; seen = [root[l]]; f = Fin(x, tree, path, seen, sur); c.agents = [f, y] if p == 0 else [y, f]; c.script = since + [(l, N)]
            try:
                e = 0.0                     # champs pris ce tour : guide la recherche vers la double conquête
                while not c.over and c.turn == t0:
                    e = .15 * sum(b.scored >> p & 1 for b in c.bf[2:]); c.step()
            except Illegal as e:
                if str(e) != 'replay':
                    raise
                continue
            v = int(c.over and c.winner == p)
            if sur:
                m += 1; w += v
            else:
                ok += v
                for z in seen:
                    z[0] += 1; z[1] += v or e
        return (l, w / m) if m else None

    def normal(self, g, p, kind, opts, it):
        if self.util and kind in ('focus', 'react', 'main'):
            k = [i for i, o in enumerate(opts) if not self.vain(g, p, kind, o)]
            if len(k) < len(opts):
                return self.trie(g, p, kind, opts, it, k)
        if self.plan > 1 and kind == 'discard' and PLAN.get(g.names[p], {}).get('baron'):
            k = [i for i, o in enumerate(opts) if g.cdef[o].name not in RANIME]      # ne jamais jeter ce qui ramène le Baron
            k = [i for i in k if self.util < 2 or not garder_cle(g, p, opts[i])] or k
            if g.names and k and len(k) < len(opts):
                return self.trie(g, p, kind, opts, it, k)
        if self.util > 1 and kind == 'target' and it.kind == 'card' and (
                FX.get(it.d.name, ('',))[0] in ('pump', 'atk') or it.d.name in ('Stupefy', 'Smoke Screen')):
            moi = FX[it.d.name][0] != 'weak'       # renforcer : mes unités ; affaiblir : celles de l'adversaire
            k = [i for i, u in enumerate(opts) if u is None or u not in g.objs or (g.objs[u].ctl == p) == moi]
            if k and len(k) < len(opts):
                return self.trie(g, p, kind, opts, it, k)
        if self.util > 1 and kind == 'target' and it.kind == 'card' and it.d.typ == 'S' and FX.get(it.d.name, ('',))[0] == 'dmg':
            k = [i for i, u in enumerate(opts) if u is None or u not in g.objs or g.objs[u].ctl != p]      # jamais mes unités s'il y a mieux
            if k and len(k) < len(opts):
                return self.trie(g, p, kind, opts, it, k)
        if self.cible and kind == 'target' and it.kind == 'card' and it.d.typ == 'S':
            k = self.proies(g, p, opts, it)
            if len(k) < len(opts):
                return self.trie(g, p, kind, opts, it, k)
        base = self.pol(g.view(p), p, kind, opts, it)
        self.cnt += 1
        if self.x and self.pol.rnd() < self.x:
            return int(self.pol.rnd() * len(opts))
        since = [(-1, 0) if q != p and k == 'mulligan' else (i, n) for i, n, q, k in g.since]
        r = self.think(g.safe, g.kn, p, kind, opts, base, since)
        if self.util > 1 and kind == 'main' and self.info and opts[r][0] == 'play' and g.cdef[opts[r][1]].typ == 'U' and not self.pol.aide(g, p, opts[r]):
            S = self.info[1]          # presque aussi bien : bouger d'abord et garder l'énergie pour les sorts du combat
            m = [i for i in S if opts[i][0] == 'move' and opts[i][1] >= 2 and S[i] >= S[r] - .03]
            if m:
                r = max(m, key=lambda i: S[i])
        if self.util > 1 and kind == 'main' and self.info and opts[r][0] == 'end' and self.abri:
            r = self.proteger(g, p, opts, r)
        if self.util > 2 and self.info and kind in ('main', 'focus', 'react'):
            r = self.lecons(g, p, kind, opts, r)
        if r != base and self.info and kind in ('main', 'focus', 'react'):
            # erreur évitée : ce que le joueur simple aurait fait, ce qui est joué, gain estimé (en points de victoire)
            S = self.info[1]; d = round(100 * (S[r] - S[base]), 1)
            if d >= 2:
                self.err.append([g.turn, kind, nom(g, p, opts[base]), nom(g, p, opts[r]), d])
        return r

    def proteger(self, g, p, opts, r):
        """Avant de finir le tour : Bedeviling Stranger cachée là où j'ai 2 unités. Avec elle et l'attaquant cela fait 4, l'attaquant repart en main."""
        S = self.info[1]
        k = [i for i, o in enumerate(opts) if o[0] == 'hide' and i in S and g.cdef[o[1]].name == 'Bedeviling Stranger'
             and len(g.units(o[2], p)) >= 2 and S[i] >= S[r] - self.abri]
        return max(k, key=lambda i: S[i]) if k else r

    def lecons(self, g, p, kind, opts, r):
        """Leçons des 100 parties de Draven : à valeur presque égale, garder Showboat pour la fin et laisser les cartes cachées en place."""
        S = self.info[1]; o = opts[r]
        if o[0] != 'play' or r not in S or g.pts[p] >= 6:
            return r
        if kind == 'main' and g.cdef[o[1]].name == 'Draven, Showboat' and g.pts[p] < 5 and not danger(g, p):
            m = .05
        elif kind != 'main' and o[2] == 'fd' and g.cdef[o[1]].typ == 'U' and opts[-1][0] == 'pass':
            m = .03
        else:
            return r
        k = [i for i in S if i != r and S[i] >= S[r] - m and (kind == 'main' or opts[i][0] == 'pass')]
        return max(k, key=lambda i: S[i]) if k else r

    def vain(self, g, p, kind, o):
        """Sort de force joué depuis la main alors que rien ne menace : il servirait mieux plus tard."""
        if self.util > 1 and kind == 'main' and o[0] == 'hide':
            return cache_vaine(g, p, o[1], o[2])
        if self.util > 1 and kind == 'main' and o[0] == 'move' and o[1] < 2:
            # reculer ma seule unité d'un champ où ma carte est cachée : le champ et la carte seraient perdus pour rien
            u = [x for x in g.units(ctl=p) if x.loc >= 2 and not x.ex]
            return bool(u) and all(len(g.units(x.loc, p)) == 1 and g.bf[x.loc].fd and g.bf[x.loc].fd[1] == p for x in u)
        if kind == 'react' and o[0] == 'play' and o[2] == 'fd' and offrande(g, p, o[1]) > 0:
            return False
        if kind in ('focus', 'react') and o[0] == 'play' and o[2] == 'fd' and any(
                g.bf[l].fd and g.bf[l].fd[0] == o[1] and perdu(g, p, l, kind) for l in g.bfl()):
            return False                                 # champ perdu : la carte cachée serait défaussée pour rien
        if self.util > 1 and kind in ('focus', 'react') and o[0] == 'play' and o[2] == 'fd' and g.cdef[o[1]].name == 'Bedeviling Stranger':
            l = next((l for l in g.bfl() if g.bf[l].fd and g.bf[l].fd[0] == o[1]), -1)     # rien à faire fuir ici : garder le bluff
            return l >= 0 and not g.has(l, 1 - p)
        if self.plan > 1 and kind == 'focus' and o[0] == 'play' and o[2] == 'fd' and g.cdef[o[1]].name == 'Bedeviling Stranger':
            l = next((l for l in g.bfl() if g.bf[l].fd and g.bf[l].fd[0] == o[1]), -1)     # dévoilé loin du combat, sans effet
            return l >= 0 and g.sd is not None and g.sd.loc != l and not g.has(l, 1 - p)
        fam = FX.get(g.cdef[o[1]].name, ('',))[0] if o[0] == 'play' else ''
        if self.util > 1 and fam == 'counter' and g.cdef[o[1]].typ == 'S':
            return not any(c.ctl != p and c.kind == 'card' and c.d.typ == 'S' for c in g.chain)       # ne jamais contrer son propre sort
        if self.util > 1 and fam == 'dmg' and g.cdef[o[1]].typ == 'S':
            # dégâts sans cible adverse : ils ne toucheraient que mes propres unités
            return not any(x.ctl != p and (x.loc >= 2 or g.cdef[o[1]].name not in ('Hextech Ray', 'Get Excited!', 'Sky Splitter', 'Smite')) for x in g.units())
        if self.util > 1 and fam and (fam in ('pump', 'atk') or g.cdef[o[1]].name in ('Stupefy', 'Smoke Screen')) and g.leg[p].name != 'Grand Duelist':
            return not decisif(g, p, g.cdef[o[1]])      # Fiora aime renforcer ses unités hors combat : règle plus souple
        if fam not in ('pump', 'atk'):
            return False
        if kind == 'main':
            return False
        if any(c.ctl != p for c in g.chain):
            return False
        return g.sd is None or not g.has(g.sd.loc, 1 - p)

    def proies(self, g, p, opts, it):
        """Sort qui tue une unité, hors combat : écarte les petites cibles quand une bien plus importante mourrait aussi."""
        fam, k = FX.get(it.d.name, ('', 0)); n = range(len(opts))
        if g.sd is not None and g.sd.combat:
            return list(n)                          # en combat, une petite unité peut décider du champ
        if fam == 'fight':
            if not it.tg[0]:
                return list(n)
            k = g.mt(g.objs[it.tg[0][0]]) + (2 if it.opt else 0)
        elif fam == 'kill':
            k = 99
        elif fam != 'dmg' or it.d.name in ('Falling Star', 'Bellows Breath'):
            return list(n)
        elif it.d.name == 'Get Excited!':
            k = max([0] + [g.cdef[i].E for i in g.hand[p]])
        V = {}
        for i in n:
            o = g.objs.get(opts[i]) if opts[i] is not None else None
            if o is not None and o.ctl != p and o.d.typ == 'U' and g.mt(o) - o.dmg <= k:
                V[i] = val(g, o) - o.tm
        if len(V) < 2:
            return list(n)
        m = max(V.values())
        return [i for i in n if i not in V or V[i] >= m - 3]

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
        mull = kind == 'mulligan'; deep = 0 if mull else self.deep; trees = [{} for _ in opts]
        rounds = [self.m] * 3 if mull else [self.n] * (self.rep + self.plus); fin = 3 if mull else self.rep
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
                            x = Simple(sd, self.eps); y = Simple(sd + 1, self.eps); x.soi = y.soi = self.soi; x.plan = y.plan = min(self.plan, 2); x.im = y.im = self.im
                            c.agents = [x, y]
                            if m:
                                c.agents[p].halt = t0
                            if deep:
                                path = []; seen = []
                                c.agents = [Suite(z, trees[i], path, seen, deep, self.c, self.wide) if self.opp or z is (x, y)[p] else z
                                            for z in (x, y)]
                            c.script = since + [(sub[0][i], sub[1]) if sub else (i, N)]
                            v.append(self.roll(c, p, t0, h, w))
                            if deep:
                                for q, z in seen:
                                    z[0] += 1; z[1] += v[-1] if q == p else 1 - v[-1]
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
            if r == len(rounds) - 1 or (len(live) <= 2 and r < fin and not self.plus):
                break
            if self.plus and (r >= fin - 1 or len(live) <= 2):
                # hésitation : les deux meilleurs (et le coup des règles simples) repartent pour une série
                live.sort(key=lambda i: -S[i]); a, b = live[0], live[1]
                se = (max(0, Q[a] / C + Q[b] / C - (S[a] - S[base]) ** 2 / C ** 2 - (S[b] - S[base]) ** 2 / C ** 2) / C) ** .5
                if (S[a] - S[b]) / C > 1.5 * se or (S[a] - S[b]) / C > .08:
                    break
                live = live[:2] + ([base] if base not in live[:2] else [])
                continue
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
        t = PLAN.get(c.names[p]) if self.plan > 2 else None
        if t and 0 < v < 1:
            v = 1 / (1 + (1 - v) / v * math.exp(-juge(c, p, t)))
        return v if mid is None else b * mid + (1 - b) * v
