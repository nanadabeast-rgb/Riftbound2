"""Calcule toutes les statistiques du rapport -> data/stats.json
 python -m tools.analyse SORTIE bo1.jsonl bo3.jsonl|- mulligan.jsonl"""
import sys, json, math, itertools
from collections import Counter, defaultdict
from riftbound import store
from riftbound.engine import DECKS
from tools import stats

N = sorted(DECKS)
pc = lambda w, n: [round(100 * w / n, 1), round(98 / n ** .5, 1), n] if n else None


def norm(x):
    """Une erreur évitée -> phrase."""
    t, kind, b, r, d = x
    B, _, c = b.partition(':'); R, _, e = r.partition(':')
    if kind == 'main':
        if b == 'finir':
            return {'jouer': f'finir son tour sans jouer {e}', 'attaquer': 'finir son tour sans attaquer un champ adverse prenable',
                    'prendre': 'finir son tour sans prendre un champ libre', 'cacher': f'finir son tour sans cacher {e}',
                    'dévoiler': f'garder {e} cachée trop longtemps', 'reculer': 'laisser une unité mourir sur un champ au lieu de la faire reculer',
                    'équiper': f"ne pas équiper {e}"}.get(R, 'finir son tour trop tôt')
        if B == 'jouer':
            if r == 'finir':
                return f'jouer {c} trop vite au lieu de garder la carte ou les runes'
            if R in ('attaquer', 'prendre'):
                return f'jouer {c} avant de se déplacer (se déplacer d\'abord)'
            if R == 'jouer' and e != c:
                return f'jouer {c} alors que {e} était meilleur'
            if R == 'cacher' and e == c:
                return f'jouer {c} depuis la main au lieu de la cacher'
            if R == 'cacher':
                return f'jouer {c} au lieu de cacher {e}'
            if R == 'reculer':
                return f'jouer {c} avant de replier ses unités menacées'
            return f'mal choisir le moment ou la cible de {c}' if R == 'jouer' else f'jouer {c} trop tôt dans le tour'
        if b == 'attaquer':
            return {'finir': 'lancer une attaque perdante au lieu d\'attendre', 'jouer': f'attaquer avant d\'avoir joué {e}',
                    'cacher': f'attaquer avant d\'avoir caché {e}', 'prendre': 'attaquer au lieu de prendre le champ libre',
                    'attaquer': 'attaquer le mauvais champ'}.get(R, 'attaquer trop tôt dans le tour')
        if b == 'prendre':
            return {'finir': 'prendre un champ libre qu\'on ne peut pas tenir', 'jouer': f'prendre un champ avant d\'avoir joué {e}',
                    'attaquer': 'prendre un champ libre au lieu d\'attaquer'}.get(R, 'prendre un champ trop tôt dans le tour')
        if B == 'cacher':
            return f'cacher {c} au mauvais moment' if R != 'jouer' else f'cacher {c} au lieu de jouer {e}'
        if B == 'dévoiler':
            return f'dévoiler {c} trop tôt (la garder pour le tour adverse)'
        if b == 'empower':
            return 'renforcer Kayle avant d\'avoir attaqué ou joué ses cartes'
        if B == 'équiper':
            return f'mal placer {c}'
        if b == 'renforcer':
            return 'envoyer des renforts sur un champ déjà tenu'
        return None
    if b == 'passer':
        return (f'oublier {e} dans un combat qu\'elle fait gagner' if kind == 'focus' else f'ne pas répondre avec {e} au sort adverse') if e else None
    if B in ('jouer', 'dévoiler'):
        return f'gaspiller {c} dans un combat qu\'elle ne change pas' if r == 'passer' else f'utiliser {c} au lieu de {e}' if e and e != c else f'mal cibler {c}'
    return None


def mull(path):
    """Mulligan par matchup : effet de garder chaque carte, et paires de cartes gardées."""
    import numpy as np
    base = json.load(open('data/mulligan.json')); D = defaultdict(list)
    for l in open(path):
        for d, o, deb, h, w in json.loads(l)[1]:
            D[d, o].append((deb, h, w))
    out = {}
    for d in N:
        cs = sorted(DECKS[d]['main']); ix = {c: i for i, c in enumerate(cs)}; n = len(cs); P = defaultdict(lambda: [0.0, 0]); Q = {}
        for o in N:
            if o == d:
                continue
            R = D[d, o]; X = np.zeros((len(R), 2 + 2 * n)); Y = np.array([x[2] for x in R], float); w0 = np.zeros(2 + 2 * n)
            off = np.zeros(len(R))
            for i, (deb, h, w) in enumerate(R):
                X[i, deb] = 1
                for c, k in h:
                    X[i, 2 + ix[c]] += 1; X[i, 2 + n + ix[c]] += k; off[i] += k * base[d][str(deb)][c][0] / 100
            A = np.linalg.inv(X.T @ X + np.diag([1e-3] * 2 + [100.0] * n + [600.0] * n)); w = A @ (X.T @ (Y - off))
            v = {s: {c: round(base[d][s][c][0] + 100 * float(w[2 + n + i]), 1) for c, i in ix.items()} for s in '10'}
            m = Y.mean(); q = defaultdict(lambda: [0.0, 0])
            for deb, h, y in R:
                k = sorted(c for c, z in h if z)
                for pr in set(itertools.combinations(k, 2)):
                    q[pr][0] += y - m; q[pr][1] += 1; P[pr][0] += y - m; P[pr][1] += 1
            Q[o] = q; out.setdefault(d, {})[o] = {'v': v}
        for o in Q:
            L = []
            for pr, (s, k) in P.items():
                if k >= 80:
                    g = s / (k + 60); a, b = Q[o].get(pr, (0, 0)); L.append((round(100 * (a + 250 * g) / (b + 250), 1), pr))
            L.sort(reverse=True); out[d][o]['best'] = L[:3]; out[d][o]['worst'] = L[::-1][:3]
    return out


def main(out, bo1, bo3, ms):
    F = stats.extract(bo1); G = store.load(bo1); S = {'decks': {}, 'match': {}, 'n1': len(G)}
    B = [r for r in store.load(bo3)] if bo3 != '-' else []; S['n3'] = len(B)
    by = defaultdict(list); adv = defaultdict(list)
    for f in F:
        by[f['deck']].append(f); adv[f['deck'], f['adv']].append(f)
    V = json.load(open('data/valeurs.json')); M = mull(ms); err = defaultdict(list)
    for r in G:
        for p, e in enumerate(r.get('err', [])):
            err[(r['a'], r['b'])[p], (r['b'], r['a'])[p]].append(e)

    def errors(L, k):
        c = defaultdict(lambda: [0, 0.0]); n = len(L)
        for e in L:
            seen = set()
            for x in e:
                s = norm(x)
                if s:
                    c[s][1] += min(x[4], 40); seen.add(s)
            for s in seen:
                c[s][0] += 1
        t = sorted(c.items(), key=lambda q: -q[1][1])
        return [[s, round(100 * a / n), round(b / a, 1)] for s, (a, b) in t if a >= max(3, .02 * n)][:k]

    def cards(L):
        """Écart de victoire quand la carte est jouée avant la fin du 8e tour, par rapport aux parties où elle est vue sans être jouée ou pas vue."""
        r = {}; cs = {c for f in L for c in f['joue']}
        for c in cs:
            a = [f['win'] for f in L if f['joue'].get(c, 99) <= 8]; b = [f['win'] for f in L if f['joue'].get(c, 99) > 8]
            if len(a) >= 20 and len(b) >= 20:
                r[c] = [round(100 * (sum(a) / len(a) - sum(b) / len(b)), 1), len(a), round(196 * (.25 / len(a) + .25 / len(b)) ** .5, 1)]
        return r
    T3 = defaultdict(lambda: [0, 0]); g3 = defaultdict(lambda: [0, 0]); long3 = []
    for r in B:
        if r['w'] < 0:
            continue
        long3.append(len(r['games']))
        for x, y, w in ((r['a'], r['b'], 0), (r['b'], r['a'], 1)):
            for q in ((x, y), x):
                T3[q][0] += r['w'] == w; T3[q][1] += 1
            for i, g in enumerate(r['games']):
                g3[x, i > 0][0] += g['w'] == w; g3[x, i > 0][1] += 1
    S['long3'] = round(100 * sum(n == 3 for n in long3) / max(1, len(long3)))
    for d in N:
        L = by[d]; n = len(L); w = sum(f['win'] for f in L); z = {}
        z['bo1'] = pc(w, n); z['bo3'] = pc(*T3[d]); z['g1'] = pc(*g3[d, False]); z['g23'] = pc(*g3[d, True])
        for k, v in (('premier', 1), ('second', 0)):
            q = [f['win'] for f in L if f['debut'] == v]; z[k] = pc(sum(q), len(q))
        a = [f['win'] for f in L if f['depart']]; b = [f['win'] for f in L if not f['depart']]
        z['vide'] = [round(100 * len(b) / n, 1), pc(sum(a), len(a)), pc(sum(b), len(b))]
        z['tours'] = round(sum(f['tours'] for f in L) / n, 1); W = [f['tours'] for f in L if f['win']]
        z['tours_v'] = round(sum(W) / len(W), 1); z['rapide'] = round(100 * sum(t <= 10 for t in W) / len(W))
        z['tours_d'] = round(sum(f['tours'] for f in L if not f['win']) / max(1, n - w), 1)
        z['mull'] = round(sum(f['mull'] for f in L) / n, 2)
        for k in ('conq', 'tenu', 'cachees', 'gagnees', 'perdues', 'defperdue', 'libre'):
            z[k] = round(sum(f[k] for f in L) / n, 2)
        z['runes'] = round(sum(sum(f['runes_fin']) / max(1, len(f['runes_fin'])) for f in L) / n, 1)
        z['ecrase'] = round(100 * sum(not f['win'] and f['ecart'] <= -5 for f in L) / n)
        z['serre'] = round(100 * sum(abs(f['ecart']) <= 1 for f in L) / n)
        m = {o: pc(sum(f['win'] for f in adv[d, o]), len(adv[d, o])) for o in N if o != d}; z['vs'] = m
        x = [v[0] for v in m.values() if v]; z['min'] = min(x); z['max'] = max(x); mu = sum(x) / len(x)
        z['ecart'] = round((sum((q - mu) ** 2 for q in x) / len(x)) ** .5, 1)
        z['valeurs'] = V[d]['tous']; z['jouees'] = cards(L); z['erreurs'] = errors([e for o in N if o != d for e in err[d, o]], 8)
        z['mulligan'] = json.load(open('data/mulligan.json'))[d]
        # comportements qui séparent victoires et défaites, à nombre de tours égal
        z['compo'] = {}
        for k in ('libre', 'defperdue', 'perdues', 'cachees', 'tenu'):
            r = sorted((f[k] / f['tours'], f['win']) for f in L); t = n // 3
            z['compo'][k] = [round(100 * sum(q[1] for q in r[:t]) / t), round(100 * sum(q[1] for q in r[-t:]) / t)]
        S['decks'][d] = z
    A = [f['win'] for f in F if f['debut']]; S['premier'] = pc(sum(A), len(A)); S['tours'] = round(sum(f['tours'] for f in F) / len(F), 1)
    for x in (3, 4, 5, 6):
        q = []
        for i in range(0, len(F), 2):
            f, h = F[i], F[i + 1]
            for a, b in zip(f['points'], h['points']):
                if max(a, b) >= x and a != b:
                    q.append((f if a > b else h)['win']); break
        S.setdefault('tete', {})[x] = pc(sum(q), len(q))
    for a in N:
        for b in N:
            if a != b:
                L = adv[a, b]; vb = V[a][b]; pl = cards(L); cs = DECKS[a]['main']
                key = sorted(cs, key=lambda c: -(vb.get(c, [0])[0] * 1.0 + (pl[c][0] * pl[c][1] / (pl[c][1] + 200) * .15 if c in pl else 0)))
                q = {k: pc(sum(f['win'] for f in L if f['debut'] == v), sum(f['debut'] == v for f in L)) for k, v in (('premier', 1), ('second', 0))}
                S['match'][f'{a}|{b}'] = dict(q, bo1=pc(sum(f['win'] for f in L), len(L)), bo3=pc(*T3[a, b]), tours=round(sum(f['tours'] for f in L) / len(L), 1),
                                             cles=[[c, vb[c][0]] for c in key[:4]], faibles=[[c, vb[c][0]] for c in key[::-1][:2]], mull=M[a][b]['v'], best=M[a][b]['best'],
                                             worst=M[a][b]['worst'], erreurs=errors(err[a, b], 4))
    json.dump(S, open(out, 'w'), ensure_ascii=False)


if __name__ == '__main__':
    main(*sys.argv[1:5])
