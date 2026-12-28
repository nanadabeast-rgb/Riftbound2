"""Évaluation d'une position, prise au début de la phase principale du joueur p : chance de gagner estimée.
Les poids sont appris sur des parties jouées par le programme (tools/learn.py) et rangés dans data/poids.json."""
import json, math, os
from .cards import CARDS
from .policy import FX

NAMES = ['pts', 'pts_adv', 'p5', 'p6', 'p7', 'a5', 'a6', 'a7', 'champs', 'champs_adv', 'tient2', 'tient2_adv',
         'force_champ', 'force_champ_adv', 'force_base', 'force_base_adv', 'unites', 'unites_adv',
         'plus_forte', 'plus_forte_adv', 'materiel', 'materiel_adv', 'main', 'main_adv', 'main1', 'main1_adv',
         'runes', 'runes_adv', 'runes8', 'runes8_adv', 'cachee', 'cachee_adv', 'champion', 'champion_adv',
         'defausse', 'defausse_adv', 'xp', 'xp_adv', 'un', 'cartes_jouables', 'reponses']


def feats(g, p):
    q = 1 - p; a, b = g.pts[p], g.pts[q]
    ch = [0, 0]; mb = [0, 0]; ms = [0, 0]; nu = [0, 0]; mx = [0, 0]; ge = [0, 0]; fd = [0, 0]
    for l in g.bfl():
        x = g.bf[l]
        if x.ctl >= 0:
            ch[x.ctl] += 1
        if x.fd:
            fd[x.fd[1]] += 1
    for o in g.objs.values():
        c = o.ctl
        if o.d.typ == 'U':
            m = max(0, g.mt(o)); nu[c] += 1
            if o.loc >= 2:
                mb[c] += m
            else:
                ms[c] += m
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
    ok = rep = 0
    for i in g.hand[p]:
        d = g.cdef[i]
        if d.E <= r[p]:
            ok += 1
        if d.typ == 'S' and (d.reaction or d.action):
            rep += 1
    return [a, b, a >= 5, a >= 6, a >= 7, b >= 5, b >= 6, b >= 7, ch[p], ch[q], ch[p] > 1, ch[q] > 1,
            mb[p], mb[q], ms[p], ms[q], nu[p], nu[q], mx[p], mx[q], ge[p], ge[q], h[p], h[q], h[p] > 0, h[q] > 0,
            r[p], r[q], r[p] >= 8, r[q] >= 8, fd[p], fd[q], g.champ[p] >= 0, g.champ[q] >= 0,
            min(fl[p], 5), min(fl[q], 5), min(g.xp[p], 10), min(g.xp[q], 10), 1, ok, rep]


W0 = dict(pts=.45, pts_adv=-.45, p6=.2, p7=.5, a6=-.2, a7=-.8, champs=.25, champs_adv=-.5, force_champ=.05,
          force_champ_adv=-.06, force_base=.07, force_base_adv=-.05, unites=.08, unites_adv=-.08, main=.16,
          main_adv=-.14, runes=.12, runes_adv=-.12, cachee=.15, cachee_adv=-.15, champion=.1, champion_adv=-.1,
          materiel=.1, materiel_adv=-.1, un=.2)
PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'poids.json')


def load(path=PATH):
    if path != '0' and os.path.exists(path):
        d = json.load(open(path))
        return {k: [v.get(n, 0.0) for n in NAMES] for k, v in d.items()}
    return {'tous': [W0.get(n, 0.0) for n in NAMES]}


W = load()


def value(g, p, w=None):
    if g.over:
        return 1.0 if g.winner == p else 0.0 if g.winner == 1 - p else .5
    w = w or W['tous']
    s = 0.0
    for x, y in zip(feats(g, p), w):
        s += x * y
    return .02 + .96 / (1 + math.exp(-s)) if -30 < s < 30 else (.98 if s > 0 else .02)
