"""Évaluation d'une position, prise au début de la phase principale du joueur p : chance de gagner estimée.
Les poids sont appris sur des parties jouées par le programme (tools/learn.py) et rangés dans data/poids.json."""
import json, math, os
from .cards import CARDS
from .policy import FX

NAMES = ['pts', 'pts_adv', 'p5', 'p6', 'p7', 'a5', 'a6', 'a7', 'champs', 'champs_adv', 'tient2', 'tient2_adv',
         'force_champ', 'force_champ_adv', 'force_base', 'force_base_adv', 'unites', 'unites_adv',
         'plus_forte', 'plus_forte_adv', 'materiel', 'materiel_adv', 'main', 'main_adv', 'main1', 'main1_adv',
         'runes', 'runes_adv', 'runes8', 'runes8_adv', 'cachee', 'cachee_adv', 'champion', 'champion_adv',
         'defausse', 'defausse_adv', 'xp', 'xp_adv', 'un', 'cartes_jouables', 'reponses',
         'main_surplus', 'main_surplus_adv', 'a_depenser', 'solide', 'solide_adv', 'prenable', 'prenable_adv',
         'cout_unites', 'cout_unites_adv', 'gros_defausse', 'pts_fin', 'pts_fin_adv', 'pretes_adv', 'domine']


def feats(g, p):
    q = 1 - p; a, b = g.pts[p], g.pts[q]
    ch = [0, 0]; mb = [0, 0]; ms = [0, 0]; nu = [0, 0]; mx = [0, 0]; ge = [0, 0]; fd = [0, 0]
    cu = [0, 0]; at = [0, 0]; loc = {}
    for l in g.bfl():
        x = g.bf[l]
        if x.ctl >= 0:
            ch[x.ctl] += 1
        if x.fd:
            fd[x.fd[1]] += 1
    for o in g.objs.values():
        c = o.ctl
        if o.d.typ == 'U':
            m = max(0, g.mt(o)); nu[c] += 1; cu[c] += o.d.E
            if o.loc >= 2:
                mb[c] += m; loc[c, o.loc] = loc.get((c, o.loc), 0) + m + o.d.shield
            else:
                ms[c] += m; at[c] += m + o.d.assault
            if m > mx[c]:
                mx[c] = m
        elif not o.att:
            ge[c] += 1
    r = [sum(g.rdy[0]) + sum(g.exh[0]), sum(g.rdy[1]) + sum(g.exh[1])]
    h = [len(g.hand[0]), len(g.hand[1])]
    fl = [0, 0]
    for z in (0, 1):
        for i in g.trash[z]:
            if g.cdef[i].flow:
                fl[z] += 1
    ok = rep = tot = 0
    for i in g.hand[p]:
        d = g.cdef[i]; tot += d.E
        if d.E <= r[p]:
            ok += 1
        if d.typ == 'S' and (d.reaction or d.action):
            rep += 1
    so = [0, 0]; pr = [0, 0]           # champs que l'autre ne peut pas reprendre avec sa base ; champs prenables
    for l in g.bfl():
        x = g.bf[l].ctl
        for z in (0, 1):
            y = loc.get((1 - z, l), 0)
            if x == z:
                so[z] += loc.get((z, l), 0) >= at[1 - z]
            elif at[z] > y:
                pr[z] += 1
    gd = max([0] + [g.cdef[i].E for i in g.trash[p] if g.cdef[i].typ == 'U'])
    return [a, b, a >= 5, a >= 6, a >= 7, b >= 5, b >= 6, b >= 7, ch[p], ch[q], ch[p] > 1, ch[q] > 1,
            mb[p], mb[q], ms[p], ms[q], nu[p], nu[q], mx[p], mx[q], ge[p], ge[q], h[p], h[q], h[p] > 0, h[q] > 0,
            r[p], r[q], r[p] >= 8, r[q] >= 8, fd[p], fd[q], g.champ[p] >= 0, g.champ[q] >= 0,
            min(fl[p], 5), min(fl[q], 5), min(g.xp[p], 10), min(g.xp[q], 10), 1, ok, rep,
            max(0, h[p] - 3), max(0, h[q] - 3), min(tot, r[p]), so[p], so[q], pr[p], pr[q], cu[p], cu[q], gd,
            a * r[p] / 10, b * r[p] / 10, sum(g.rdy[q]), mb[p] + ms[p] > mb[q] + ms[q]]


W0 = dict(pts=.45, pts_adv=-.45, p6=.2, p7=.5, a6=-.2, a7=-.8, champs=.25, champs_adv=-.5, force_champ=.05,
          force_champ_adv=-.06, force_base=.07, force_base_adv=-.05, unites=.08, unites_adv=-.08, main=.16,
          main_adv=-.14, runes=.12, runes_adv=-.12, cachee=.15, cachee_adv=-.15, champion=.1, champion_adv=-.1,
          materiel=.1, materiel_adv=-.1, un=.2)
PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'poids.json')
ARBRES = os.path.join(os.path.dirname(__file__), '..', 'data', 'arbres.json')      # wf=1 : modèle appris sur les parties du joueur avancé


def cards(g, p):
    """Cartes précises : m = dans ma main, t = dans ma défausse, p = sur mon plateau, a = sur le plateau adverse."""
    c = {}; cd = g.cdef
    for i in g.hand[p]:
        k = 'm:' + cd[i].name; c[k] = c.get(k, 0) + 1
    for i in g.trash[p]:
        if cd[i].flow or cd[i].E >= 7:
            k = 't:' + cd[i].name; c[k] = c.get(k, 0) + 1
    for o in g.objs.values():
        k = ('p:' if o.ctl == p else 'a:') + o.d.name; c[k] = c.get(k, 0) + 1
    if g.champ[p] < 0:
        c['champion sorti'] = 1
    for l in g.bfl():
        f = g.bf[l].fd
        if f:                      # quelle carte j'ai cachée, et si j'ai 2 unités à cet endroit (Bedeviling Stranger)
            n = 0
            for o in g.objs.values():
                if o.loc == l and o.d.typ == 'U' and o.ctl == f[1]:
                    n += 1
            if f[1] == p:
                k = 'f:' + cd[f[0]].name; c[k] = c.get(k, 0) + 1
                if n > 1:
                    c['2' + k] = 1; c['f2'] = 1
            elif n > 1:
                c['g2'] = 1
        c['l:' + g.bf[l].d.name] = 1 if g.bf[l].ctl == p else -1 if g.bf[l].ctl >= 0 else 0
    c['contre:' + g.leg[1 - p].name] = 1
    return c


class Poids:
    """Poids d'un deck : une liste pour les mesures générales, un dictionnaire pour les cartes."""
    def __init__(self, d):
        n = set(NAMES); self.g = [d.get(k, 0.0) for k in NAMES]; self.c = {k: v for k, v in d.items() if k not in n and v}


class Arbres:
    """Modèle à arbres de décision, commun à tous les decks (tools/arbres.py). Chaque noeud : mesure testée, seuil, suite."""
    c = None

    def __init__(self, d):
        self.ix = {k: i for i, k in enumerate(d['noms'])}; self.n = len(d['noms'])
        self.f = d['f']; self.t = d['t']; self.l = d['g']; self.r = d['d']; self.v = d['v']; self.s = d['racines']

    def somme(self, g, p):
        x = feats(g, p); x += [0] * (self.n - len(x)); ix = self.ix
        for k, n in cards(g, p).items():
            i = ix.get(k)
            if i is not None:
                x[i] = n
        i = ix.get('moi:' + g.names[p]) if g.names else None
        if i is not None:
            x[i] = 1
        return descendre(x, self.f, self.t, self.l, self.r, self.v, self.s)


def descendre(x, f, t, l, r, v, s):
    z = 0.0
    for i in s:
        j = f[i]
        while j >= 0:
            i = l[i] if x[j] <= t[i] else r[i]
            j = f[i]
        z += v[i]
    return z


def load(path=PATH):
    if path != '0' and os.path.exists(path):
        d = json.load(open(path))
        if 'arbres' in d:
            return {'tous': Arbres(d['arbres'])}
        return {k: Poids(v) for k, v in d.items()}
    return {'tous': Poids(W0)}


W = load()


def value(g, p, w=None):
    if g.over:
        return 1.0 if g.winner == p else 0.0 if g.winner == 1 - p else .5
    w = w or W['tous']
    if type(w) is Arbres:
        s = w.somme(g, p)
        return .02 + .96 / (1 + math.exp(-s)) if -30 < s < 30 else (.98 if s > 0 else .02)
    s = 0.0
    for x, y in zip(feats(g, p), w.g):
        s += x * y
    if w.c:
        c = w.c
        for k, n in cards(g, p).items():
            if k in c:
                s += c[k] * n
    return .02 + .96 / (1 + math.exp(-s)) if -30 < s < 30 else (.98 if s > 0 else .02)
