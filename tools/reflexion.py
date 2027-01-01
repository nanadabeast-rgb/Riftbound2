"""Partie à réflexion maximale : aux décisions importantes, chaque bon coup est joué jusqu'à la fin de la partie, plusieurs fois,
par deux joueurs avancés, et le coup qui gagne le plus est gardé. La main adverse et les pioches sont retirées au hasard à chaque essai :
aucun joueur ne profite de ce qu'il ne doit pas savoir.
 python -m tools.reflexion SORTIE DECK1 DECK2 graine [essais] [premier joueur] [PARTIE tour : reprendre cette partie à ce tour]"""
import json, sys, time
from multiprocessing import get_context
from riftbound import store
from riftbound.engine import Game
from riftbound.agents import make
from riftbound.search import nom

FORT = 'mc:n=16,rep=2,deep=4,plus=6,plan=2,fin=800,util=2,im=1,wf=1'
SUITE = 'mc:n=6,rep=1,deep=4,plan=2,fin=100,util=2,im=1,wf=1'
ETAT = None


def essai(a):
    """Joue le coup i dans le monde s, puis toute la suite. 1 si le joueur gagne ; None si ce monde est impossible."""
    i, s = a; safe, kn, since, n, p = ETAT
    c = safe.clone(); c.determinize(p, s * 7919 + 13, kn); c.choices = None; c.log = None; c.keep = True
    c.script = since + [(i, n)]; c.agents = [make(SUITE, s * 2 + 1), make(SUITE, s * 2 + 2)]
    try:
        c.run()
    except Exception as e:
        if 'replay' in str(e):
            return i, s, None
        raise
    return i, s, int(c.winner == p)


class Reflechi:
    keep = True

    def __init__(self, seed, N=16, marge=.06, large=4):
        self.a = make(FORT, seed); self.N = N; self.marge = marge; self.large = large; self.notes = []; self.cnt = seed * 1000

    def __call__(self, g, p, kind, opts, it):
        global ETAT
        r = self.a(g, p, kind, opts, it); I = self.a.info
        if kind not in ('main', 'focus', 'react') or len(opts) < 2 or g.safe is None or not I or r not in I[1]:
            return r
        S = I[1]; K = sorted((i for i in S if S[i] >= S[r] - self.marge and not self.a.interdit(g, p, kind, opts[i], it)), key=lambda i: -S[i])[:self.large]
        if r not in K:
            K.append(r)
        if len(K) < 2 or not .03 < max(S[i] for i in K) < .97:
            return r
        ETAT = (g.safe.clone(), g.kn[:], [(-1, 0) if q != p and k == 'mulligan' else (i, m) for i, m, q, k in g.since], len(opts), p)
        V = {i: {} for i in K}; L = K; self.cnt += 1; b = self.cnt * 1000
        with get_context('fork').Pool(4) as po:
            for a, z in ((0, self.N), (self.N, 4 * self.N)):        # d'abord tous les bons coups, puis les deux meilleurs et le coup prévu
                for i, s, v in po.imap_unordered(essai, [(i, b + s) for s in range(a, z) for i in L]):
                    if v is not None:
                        V[i][s] = v
                m = {i: sum(V[i].values()) / max(1, len(V[i])) for i in L}; o = sorted(L, key=lambda i: -m[i])
                if m[o[0]] in (0, 1) and m[o[0]] == m[o[1]] and r in o[:2]:
                    break
                L = list(dict.fromkeys(o[:2] + [r]))
        # avis final : l'estimation de départ (sûre à 5 points près) et les parties finies, chacune selon sa précision
        x = r; best = 0.0
        for i in L:
            w = [s for s in V[r] if s in V[i]]
            if i != r and w:
                d = [V[i][s] - V[r][s] for s in w]; e = sum(d) / len(d); v = max(.02 ** 2, sum((y - e) ** 2 for y in d) / len(d) ** 2)
                f = ((S[i] - S[r]) / .05 ** 2 + e / v) / (1 / .05 ** 2 + 1 / v)
                if f > best + .002:
                    x = i; best = f
        self.notes.append([g.turn, p, kind, {nom(g, p, opts[i]) + f'#{i}': [sum(V[i].values()), len(V[i])] for i in K}, nom(g, p, opts[r]) + f'#{r}', nom(g, p, opts[x]) + f'#{x}'])
        return x


def debut(v, tour):
    """Nombre de choix faits avant ce tour, dans une partie sauvegardée."""
    it = iter(v['ch']); z = [0]

    def ag(g, p, k, o, x):
        z[0] += g.turn < tour
        return next(it)
    Game.new(store.lists(v), v['seed'], first=v['first'], bfs=None, agents=[ag, ag]).run()
    return z[0]


def main(out, a, b, seed, N=16, first=0, rep=None, tour=0):
    t = time.time(); j = store.job(a, b, seed, first); R = [Reflechi(1, N), Reflechi(2, N)]; j['ag'] = ['reflexion'] * 2
    g = Game.new(store.lists(j), seed, first=first, bfs=None, agents=R); g.keep = True; n = 0; old = []
    if rep:
        v = json.load(open(rep)); k = debut(v, tour); g.script = list(zip(v['ch'], v['n']))[:k]; old = [z for z in v['notes'] if z[0] < tour]
    while not g.over:
        g.step()
        if g.turn > n:
            n = g.turn; print('tour', n, g.pts, round(time.time() - t), 's', flush=True)
    r = dict(j, w=g.winner, pts=g.pts, turns=g.turn, end=g.endreason, ch=[c[0] for c in g.choices], n=[c[1] for c in g.choices], notes=sorted(old + R[0].notes + R[1].notes, key=lambda z: z[0]))
    open(out, 'w').write(json.dumps(r, ensure_ascii=False)); print(g.pts, len(r['notes']), 'décisions approfondies', sum(z[4] != z[5] for z in r['notes']), 'changées')


if __name__ == '__main__':
    main(*sys.argv[1:4], int(sys.argv[4]), *(int(x) for x in sys.argv[5:7]), *sys.argv[7:8], *(int(x) for x in sys.argv[8:9]))
