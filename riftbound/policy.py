"""Joueur simple : règles fixes, rapides. Sert aussi à dérouler les simulations du joueur avancé.
N'utilise que des informations visibles par p (jamais la main adverse ni les pioches)."""
import json, os
from . import imite
from .cards import CARDS, HIDDEN

# Seuils du joueur simple. Essayés un par un et au hasard (LECONS.md) : les changer ne rapporte rien de mesurable.
BASE = dict(pt=6, vide=3, risque=0, perte=1.0, gain=1.0, rate=1.5, garde=1.0, sept=5, urgence=6,
            unite=3, uE=.5, uM=.3, reac=1.2, fd=2, mat=3.2, equip=3.5, leg=7, emp=4.5, cache=1.2, caches=.8,
            sE=.7, sP=.8, bf=2, lame=1.5, dev=0, focus=.6, react=.6, contre=2.2, fE=.12, fP=.2, defend=2, base=1,
            mull=4.2, breche=1, pioche=1, reserve=1, main2=1, garder=1.5, table=1, seuil=1.0)


_F = os.path.join(os.path.dirname(__file__), '..', 'data', 'mulligan.json')
MULL = json.load(open(_F)) if os.path.exists(_F) else {}      # deck -> premier (1/0) -> carte -> (effet de la garder, marge)


class Seuils:
    def __init__(self, d=None):
        self.__dict__.update(BASE); self.c = {}
        for k, v in (d or {}).items():             # « j:Carte » : envie de la jouer, « f: » pendant un affrontement, « h: » de la cacher
            if ':' in k:
                self.c[k] = v
            else:
                setattr(self, k, v)


NAIF = Seuils()


def charge(path):
    """Réglages propres à chaque deck : écarts par rapport à BASE, mesurés par simulation (tools/regler.py)."""
    if not os.path.exists(path):
        return {}
    return {d: Seuils({k: v + BASE.get(k, 0) for k, v in x.items()}) for d, x in json.load(open(path)).items()}


PAR = charge(os.path.join(os.path.dirname(__file__), '..', 'data', 'reglages.json'))

# Plans de jeu donnés par le joueur, deck par deck (voir PLANS.md). Un deck absent joue sans plan.
#  tient : envie de poser une unité sur mon champ quand je peux le défendre ; abri : envie de rester à la base sinon
#  res : gêne à dépenser les runes de ma carte de défense ; pose : envie de cacher une carte sur un champ tenu
#  piege : envie de cacher Bedeviling Stranger sur un champ avec 2 unités plutôt que de le poser ; e_... : dans l'évaluation
#  renf : envie d'envoyer une unité en renfort ; heron : envie d'avoir Astral Heron sur un champ
#  assaut, prise : envie d'attaquer un champ occupé, de prendre un champ vide ; j:Carte : envie de jouer cette carte
#  reserve : garder Star-Crossed pour une grosse unité (7 de Might ou plus, ou Rift Herald) ; renvoi : Rebuke ou Star-Crossed sur
#  Rift Herald plutôt que de la tuer ; tuer : envie d'attaquer un champ où se trouve Rift Herald (négatif : l'éviter)
#  prudent : une carte cachée adverse, deck violet (Chaos) : proposer des échanges avec de petites unités, pas avec la plus forte
#  cache : ne pas cacher Stranger sans 2 unités sur place, ni payer une rune qui manquera au tour suivant ; ordre : bouger avant de poser des unités ;
#  cle : ne pas défausser The Empyrean sans carte pour la ramener, ni une grosse unité jouable au prochain tour
#  soldat : un Sand Soldier prend un équipement libre au lieu de voler celui d'un autre ; legende : ne pas jouer Azir si cela empêche équipement + légende ;
#  hall : utiliser la légende avant de prendre Hall of Legends, qui la redresse
#  finir : garder Azir pour les derniers points ; arise : jouer Arise! à partir de 3 équipements, mieux 4 ; tour1 : envie du premier équipement du tour ; casse : prix d'un équipement visé
#  herald : envie de poser Rift Herald ; embuscade : cacher Temporal Breach sous une unité à effet d'arrivée ; warp : garder Time Warp
#  patience : ne pas jouer Stupefy ou Discipline juste pour piocher ; double : préparer la double conquête, Cull the Weak sur l'unité
#  qui a conquis ; faible : prendre un champ vide avec la plus petite unité ; arme : garder Spinning Axe et Long Sword pour les combats
#  tardif : garder Draven, Showboat pour la fin
#  baron : 1 = plan Baron Nashor (le défausser puis le rejouer) ; attend : gêne à dépenser The Harrowing ou Soulgorger sans Baron
SANS = dict(cache=1, ordre=0, cle=1, soldat=0, legende=0, hall=0, reserve=0, tuer=0, renvoi=0, assaut=0, prise=0, prudent=0, arise=0, tient=0, abri=-9, res=0, pose=0, renf=-9, heron=0, piege=0, baron=0, attend=0, garde=0, marche=0,
            finir=0, tour1=0, casse=0, herald=0, embuscade=0, warp=0, patience=0, double=0, faible=0, arme=0, tardif=0,
            e_finir=0, e_equip=0, e_herald=0, e_embuscade=0, e_double=0, e_tenue=0, e_unites=0, e_heron=0, e_piege=0, e_pret=0, e_baron=0, e_jetons=0)
PLAN = {k: {**SANS, **v} for k, v in json.load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'plans.json'))).items()}
for _k in [k for k in PLAN if '/' in k]:              # « Draven/Rek'Sai » : ce qui change contre cet adversaire
    _v = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'plans.json')))[_k]
    PLAN[_k] = {**PLAN[_k.split('/')[0]], **_v}


def le_plan(g, p):
    """Plan de p, avec ses changements contre cet adversaire (le deck adverse est connu de tous)."""
    return PLAN.get(g.names[p] + '/' + g.names[1 - p]) or PLAN.get(g.names[p])


def mull(g, p):
    """Table du mulligan : celle de ce matchup (« Draven/Vex ») si elle est mesurée, sinon celle du deck."""
    return (MULL.get(g.names[p] + '/' + g.names[1 - p]) or MULL.get(g.names[p])) if g.names else None


TOUR1 = [1]          # règle du premier tour au mulligan ; [0] pour mesurer sans elle
RANIME = ('Soulgorger', 'The Harrowing')
GROS = {'Baron Nashor': 20, 'The Empyrean': 12}               # à défausser pour les ramener ensuite
COMBAT = {'pump', 'atk', 'bounce', 'stun', 'weak', 'swap', 'dmg', 'kill', 'counter'}
DEF = {'pump', 'bounce', 'stun', 'weak', 'swap'}


# Ce que fait chaque sort, pour un joueur pressé : (famille, force)
FX = {
    'Abandon': ('counter', 0), 'Against the Odds': ('pump', 3), "An Offer You Can't Refuse": ('gear', 0),
    'Arise!': ('dev', 5), 'Back Off': ('stun', 0), 'Battle Preparations': ('pump', 2), 'Bellows Breath': ('dmg', 1),
    'Blood Rush': ('atk', 2), 'Brittle Steel': ('gear', 0), 'Call to Glory': ('pump', 3), 'Charm': ('shove', 0),
    'Cleave': ('atk', 3), 'Cull the Weak': ('cull', 0), 'Deathgrip': ('grip', 0), 'Decree of Focus': ('pump', 4),
    'Decree of Insight': ('weak', 5), 'Decree of Rage': ('dmg', 4), 'Decree of Strength': ('dev', 2),
    'Decree of Unity': ('kill', 0), 'Defy': ('counter', 0), 'Discipline': ('pump', 2), 'Dredge Up': ('dev', 2),
    'En Garde': ('pump', 1), 'Falling Star': ('dmg', 3), 'Flash': ('save', 0), 'Get Excited!': ('dmg', 3),
    'Guards!': ('dev', 3), 'Gust': ('bounce', 0), 'Hextech Ray': ('dmg', 3), 'Hidden Blade': ('kill', 0),
    'Hard Bargain': ('counter', 0), 'Hush': ('counter', 0), 'Imperial Decree': ('decree', 0), 'Lightning Rush': ('dev', 2.5), 'Moonfall': ('weak', 2),
    "Emperor's Divide": ('save', 0), 'Life from Stone': ('dev', 3), 'Not So Fast': ('counter', 0), 'Punch First': ('pump', 5), 'Rampage': ('fight', 0), 'Rebuke': ('bounce', 0),
    'Repulse': ('counter', 0), 'Retreat': ('save', 0), 'Ride the Wind': ('ride', 0), 'Riposte': ('counter', 0),
    'Sabotage': ('dev', 2), 'Sacrifice': ('sac', 0), 'Salvage': ('gear', 1), 'Sky Splitter': ('dmg', 5),
    'Smite': ('dmg', 3), 'Smoke Screen': ('weak', 4), 'Star-Crossed': ('bounce', 0), 'Stupefy': ('weak', 1),
    'Switcheroo': ('swap', 0), 'Temporal Breach': ('breach', 0), 'The Harrowing': ('raise', 0), 'Time Warp': ('dev', 9),
    'Twilight Shroud': ('pump', 1), 'Unchecked Power': ('sweep', 0), 'Up from the Deep': ('dev', 3)}
BAD = -9.0


def val(g, o):
    """Valeur d'une unité ou d'un objet sur le plateau."""
    d = o.d
    if d.typ == 'U':
        return max(0, g.mt(o)) + .5 + (0 if d.token else .15 * d.E)
    return .5 + d.mb + (.3 * d.E if not d.token else 0)


def power(g, o, r):
    """Might d'une unité si elle attaquait (1) ou défendait (2)."""
    m = max(0, g.mt(o))
    if o.role:
        return m
    return m + (o.d.assault + o.ta if r == 1 else g.shield(o))


def dispo(g, p):
    return g.pen[p] + sum(g.rdy[p])


def soldat(g, p):
    """Énergie qu'il faut ce tour pour créer un Sand Soldier avec la légende d'Azir ; -1 si c'est impossible."""
    if g.lex[p]:
        return -1
    if g.eqp[p]:
        return 1
    return 1 + min((g.cdef[i].E for i in g.hand[p] if g.cdef[i].equipment), default=-2)


def danger(g, p):
    """L'adversaire gagne-t-il au début de son prochain tour s'il garde ses champs ?"""
    q = 1 - p
    return g.pts[q] + sum(1 for l in g.bfl() if g.bf[l].ctl == q) >= 8


def boost(g, p, o, k):
    """Intérêt de donner durablement +k à mon unité o : gagner une attaque, sinon tenir un champ."""
    q = 1 - p; v = .2 * g.mt(o)
    if o.loc >= 2:
        foe = sum(g.mt(x) + x.d.assault for x in g.units(ctl=q) if x.loc < 2); me = sum(g.mt(x) for x in g.units(o.loc, p))
        return v + (3 if me <= foe < me + k else .7)
    if g.tp == p and not o.ex and not g.sd and g.canmove(o):
        have = sum(power(g, x, 1) for x in g.units(ctl=p) if x.loc < 2 and not x.ex and not x.stun)
        for l in g.bfl():
            if not g.bf[l].scored >> p & 1:
                f = g.units(l, q); need = sum(max(1, power(g, x, 2) - x.dmg) for x in f)
                if f and have <= need + 1 and have + k >= need:
                    v += 5 if g.bf[l].ctl == q and danger(g, p) else 3.5
                    break
        else:
            v += .5
    return v


CHAOS = CARDS['Gust'].dom


def attack(g, p, dest, w=NAIF):
    """Meilleur groupe d'attaque vers dest : (note, liste d'unités)."""
    q = 1 - p; b = g.bf[dest]
    mine = []
    for o in g.objs.values():
        if o.ctl == p and o.d.typ == 'U' and not o.ex and o.loc != dest and g.canmove(o):
            if o.loc < 2:
                mine.append(o)
            elif dest in g.dests(o) and (g.bf[o.loc].scored >> p & 1):
                mine.append(o)
    foes = [o for o in g.objs.values() if o.loc == dest and o.ctl == q and o.d.typ == 'U']
    if not mine:
        return BAD, []
    mine.sort(key=lambda o: (o.loc >= 2, -power(g, o, 1)))
    pt = 0 if b.scored >> p & 1 else w.pt
    if pt and g.pts[p] >= 7:
        rest = [l for l in g.bfl() if l != dest and not g.bf[l].scored >> p & 1]
        pt = 60 if not rest else (w.sept if len(rest) == 1 and len(mine) > 1 else 2)
    dg = b.ctl == q and danger(g, p)
    if dg:
        pt += 20
    elif g.pts[q] >= 6 and b.ctl == q:
        pt += w.urgence
    if not foes:
        if b.ctl == p:
            return BAD, []
        # garder de quoi prendre l'autre champ : on envoie une seule unité, la plus forte
        return w.vide + pt, mine[-1:] if g.plan and PLAN.get(g.names[p], SANS)['faible'] else mine[:1]
    need = 0; back = 0; worth = 0
    for o in foes:
        x = power(g, o, 2)
        need += max(1, x - o.dmg); worth += val(g, o)
        if not o.stun:
            back += x
    # se méfier des runes libres adverses
    marge = w.risque * min(3, sum(g.rdy[q])) if g.hand[q] else 0
    pr = 0
    if g.plan and not dg and b.fd and b.fd[1] == q and CHAOS & g.leg[q].dom:
        pr = PLAN.get(g.names[p], SANS)['prudent']
        if pr:
            mine.sort(key=lambda o: (o.loc >= 2, power(g, o, 1)))      # les plus petites d'abord
    s = []; tot = 0; hp = 0
    for o in mine:
        s.append(o); tot += 0 if o.stun else power(g, o, 1); hp += max(1, g.mt(o) - o.dmg)
        if tot >= need + marge and hp > back + marge:
            break
    if pr:                 # Bedeviling Stranger ou Switcheroo : ce que coûterait la perte de la plus forte unité envoyée
        pr *= max(0, max(g.mt(o) for o in s) - 3) / 2 + .5 * (len(s) + len(foes) >= 3)
    lost = 0; r = back
    for o in sorted(s, key=lambda o: g.mt(o)):
        h = max(1, g.mt(o) - o.dmg)
        if r >= h:
            r -= h; lost += val(g, o)
    if tot >= need:
        return (pt if hp > back else 0) + w.gain * worth - w.perte * lost - (w.rate if tot < need + marge else 0) - pr, s
    if dg:                 # sinon c'est perdu : tout envoyer, mais après avoir joué le reste
        return 1, mine
    # attaque perdante : seulement si on tue plus qu'on ne perd
    k = 0; r = tot
    for o in sorted(foes, key=lambda o: g.mt(o)):
        h = max(1, power(g, o, 2) - o.dmg)
        if r >= h:
            r -= h; k += val(g, o)
    return k - lost - w.garde * 1.5 - pr, s


def combat(g, p):
    """(ma force, sa force, mes PV, ses PV) dans le combat en cours."""
    l = g.sd.loc; a = b = ha = hb = 0
    for o in g.objs.values():
        if o.loc == l and o.d.typ == 'U':
            m = max(0, g.mt(o)); h = max(1, m - o.dmg)
            if g.flags & 4 and g.muet(o):
                m = 0
            if o.ctl == p:
                a += 0 if o.stun else m; ha += h
            else:
                b += 0 if o.stun else m; hb += h
    return a, b, ha, hb


def outil(d):
    """Cette carte peut-elle défendre un champ pendant le tour adverse ?"""
    return d.hidden or d.name == 'Janna, Savior' or d.typ == 'S' and (d.reaction or d.action) and FX[d.name][0] in DEF


def tenue(g, p, l, sauf=-1, m=0, E=0):
    """Mon champ l tiendra-t-il pendant le tour adverse ? 2 : ma force suffit ; 1 : j'ai de quoi répondre ; 0 : non.
    sauf : carte qui sera jouée avant ; m : force ajoutée ; E : énergie dépensée."""
    q = 1 - p; me = m; at = 0
    for o in g.objs.values():
        if o.d.typ == 'U':
            if o.ctl == p and o.loc == l:
                me += max(0, g.mt(o)) + o.d.shield
            elif o.ctl == q and o.loc != l:
                at += max(0, g.mt(o)) + o.d.assault
    if me >= at:
        return 2
    if g.bf[l].fd and g.bf[l].fd[1] == p and (g.cdef[g.bf[l].fd[0]].name != 'Bedeviling Stranger'
                                              or len(g.units(l, p)) + (m > 0) >= 2):
        return 1
    r = g.pen[p] + sum(g.rdy[p]) - E
    for i in g.hand[p]:
        if i != sauf and g.cdef[i].E <= r and outil(g.cdef[i]) and not g.cdef[i].hidden:
            return 1
    return 0


def fini(g, p, o):
    """Unité épuisée sur un champ où j'ai déjà marqué ce tour."""
    return o.loc >= 2 and o.ex and g.bf[o.loc].scored >> p & 1


def piegee(g, p, l):
    """Ai-je Temporal Breach caché ici ?"""
    f = g.bf[l].fd
    return bool(f and f[1] == p and g.cdef[f[0]].name == 'Temporal Breach')


def baron(g, p):
    """Où en est le plan Baron Nashor : 3 en jeu, 2 dans ma défausse, 1 dans ma main, 0 ailleurs."""
    if any(o.ctl == p and o.d.name == 'Baron Nashor' for o in g.objs.values()):
        return 3
    if any(g.cdef[i].name in GROS for i in g.trash[p]):
        return 2
    return int(any(g.cdef[i].name in GROS for i in g.hand[p]))


def runes(g, p):
    return sum(g.rdy[p]) + sum(g.exh[p])


def cache_vaine(g, p, i, l):
    """Cacher cette carte ici est-il un gaspillage ? Stranger seule n'a pas d'effet ; la rune recyclée peut manquer au tour suivant."""
    if g.pts[p] >= 6 or danger(g, p):
        return False
    if g.cdef[i].name == 'Bedeviling Stranger' and len(g.units(l, p)) < 2:
        return True
    n = runes(g, p) + 2                          # énergie du prochain tour si je ne recycle rien
    return any(g.cdef[j].E == n and g.cdef[j].typ == 'U' and n >= 5 for j in g.hand[p] if j != i)


def perdu(g, p, l, kind):
    """Vais-je perdre mon champ l si je ne fais rien ? Sort adverse en attente qui enlève mes dernières unités, ou combat où elles meurent toutes."""
    if g.bf[l].ctl != p:
        return False
    die = set()
    for c in g.chain:
        if c.ctl == p or c.kind != 'card':
            continue
        fam, k = FX.get(c.d.name, ('', 0))
        if fam == 'cull':
            us = [u for u in g.units(ctl=p) if u.uid not in die]
            if us:
                die.add(min(us, key=lambda u: val(g, u) - (2 if u.d.tr.get('die') else 0)).uid)
        elif fam in ('kill', 'bounce', 'grip', 'shove', 'dmg'):
            for z in c.tg:
                for u in z:
                    if u in g.objs and g.objs[u].ctl == p and (fam != 'dmg' or g.mt(g.objs[u]) - g.objs[u].dmg <= k):
                        die.add(u)
    a = b = h = n = 0
    for u in g.units(l):
        m = max(0, g.mt(u))
        if u.ctl != p:
            b += 0 if u.stun else m
        elif u.uid not in die:
            n += 1; h += max(1, m - u.dmg)
    if not n:
        return True
    if kind == 'react' and not die:          # le combat n'est pas fini : j'aurai encore la parole
        return False
    return g.sd is not None and g.sd.loc == l and g.has(l, 1 - p) and b >= h


def derniere(g, p, kind, opts):
    """Je m'apprête à passer : carte cachée sur un champ que je vais perdre. Elle serait défaussée pour rien, autant la dévoiler. -1 : aucune."""
    if kind in ('focus', 'react'):
        for i, o in enumerate(opts):
            if o[0] == 'play' and o[2] == 'fd':
                for l in g.bfl():
                    if g.bf[l].fd and g.bf[l].fd[0] == o[1] and g.bf[l].fd[1] == p and perdu(g, p, l, kind):
                        return i
    return -1


def offrande(g, p, i):
    """Cull the Weak adverse au sommet de la pile : gain à dévoiler l'unité cachée i pour qu'elle meure à la place de ma plus petite unité."""
    if not g.chain or g.chain[-1].ctl == p or not g.chain[-1].d or g.chain[-1].d.name != 'Cull the Weak' or g.cdef[i].typ != 'U':
        return 0
    us = g.units(ctl=p)
    if not us:
        return 0
    o = min(us, key=lambda u: val(g, u) - (2 if u.d.tr.get('die') else 0)); d = g.cdef[i]; b = val(g, o) - (2 if o.d.tr.get('die') else 0)
    if o.loc >= 2 and g.bf[o.loc].ctl == p and len(g.units(o.loc, p)) == 1:
        b += 9 if g.pts[p] >= 7 else 3               # seule sur ce champ : si elle meurt, je perds le champ
    return b - (d.M + .5 + .15 * d.E)


def garder_cle(g, p, i):
    """Carte à ne pas défausser : The Empyrean sans moyen de la ramener, ou une grosse unité jouable au prochain tour."""
    d = g.cdef[i]
    if d.name == 'The Empyrean':
        return not any(g.cdef[j].name in RANIME for j in g.hand[p])
    return d.typ == 'U' and d.name not in GROS and 5 <= d.E <= runes(g, p) + 2 and sum(g.cdef[j].name == d.name for j in g.hand[p]) < 2


def jeter(g, p, i, cle=1):
    """Plan Baron : intérêt de mettre cette carte de ma main à la défausse."""
    d = g.cdef[i]; H = [g.cdef[j].name for j in g.hand[p]]; b = baron(g, p)
    if cle and garder_cle(g, p, i):
        return -3
    if d.name in GROS:
        return GROS[d.name]
    if d.name in RANIME:
        return -9 if sum(n in RANIME for n in H) < 2 else -4       # la carte clé : elle ramène le Baron
    if d.flow:
        return 9                              # se rejoue depuis la défausse
    if H.count(d.name) > 1:
        return 6 + .3 * d.E                   # un double (deux Illaoi : un seul suffit)
    return .4 * d.E - (3 if b == 3 and d.hidden else 0)


def juge(g, p, t):
    """Ce que le plan ajoute à l'évaluation d'une position (en logit) : un champ tenu, garni et défendable."""
    s = 0.0
    if t['baron']:
        b = baron(g, p)
        if b == 3:
            s += t['e_baron']
        elif any(g.cdef[i].name in RANIME for i in g.hand[p]):
            s += t['e_pret'] * b / 2          # le Baron est prêt à revenir
        s += t['e_jetons'] * min(5, sum(o.d.token for o in g.units(ctl=p)))
    if t['e_finir'] and g.pts[p] < 7:
        s += t['e_finir'] * (g.champ[p] >= 0) * (1 + (g.pts[p] >= 5))
    if t['e_equip']:
        s += t['e_equip'] * min(4, sum(o.ctl == p and o.d.equipment for o in g.objs.values()))
    if t['e_herald']:
        h = any(o.d.name == 'Rift Herald' for o in g.units(ctl=p)); H = [g.cdef[i] for i in g.hand[p]]
        s += t['e_herald'] * (h + .7 * (h and any(d.typ == 'U' and d.E >= 8 for d in H)) + .4 * (not h and any(d.name == 'Rift Herald' for d in H)))
    if t['e_double']:
        s += t['e_double'] * min(4, sum(o.loc < 2 and not o.ex for o in g.units(ctl=p)))
    for l in g.bfl():
        if g.bf[l].ctl == p:
            n = len(g.units(l, p))
            if t['e_embuscade'] and piegee(g, p, l) and any(AGAIN.get(o.d.name, 0) >= 3 for o in g.units(l, p)):
                s += t['e_embuscade']
            if n:
                s += t['e_tenue'] * tenue(g, p, l) + t['e_unites'] * min(n - 1, 2)
            f = g.bf[l].fd
            if n > 1 and f and f[1] == p and g.cdef[f[0]].name == 'Bedeviling Stranger':
                s += t['e_piege']
            if any(o.d.name == 'Astral Heron' for o in g.units(l, p)):
                s += t['e_heron']
    return s


def outcome(a, b, ha, hb, atk):
    """Note du combat pour moi. Un attaquant qui ne tue pas tout est repoussé."""
    ik = a >= hb; dk = b >= ha
    if not hb:
        return 6
    if not ha:
        return -6
    if ik and not dk:
        return 6
    if dk and not ik:
        return -6
    if ik and dk:
        return -.5 if atk else .5
    return -2 if atk else 3


def bilan(M, F, atk):
    """Résultat d'un combat : (note, unités adverses tuées, unités perdues). M, F : (force, PV) de mes unités, des siennes."""
    a = sum(x[0] for x in M); b = sum(x[0] for x in F); ha = sum(x[1] for x in M); hb = sum(x[1] for x in F); r = []
    for n, L in ((a, F), (b, M)):
        k = 0
        for h in sorted(x[1] for x in L):
            if h > n:
                break
            n -= h; k += 1
        r.append(k)
    return outcome(a, b, ha, hb, atk), r[0], r[1]


def decisif(g, p, d):
    """Ce sort de force (Discipline, Stupefy, Cleave...) change-t-il quelque chose : combat, unité tuée ou unité sauvée ?
    On compte aussi les autres sorts de force de ma main, payables avec lui."""
    fam, k = FX[d.name]
    for c in g.chain:                              # sauver mon unité d'un sort de dégâts
        f, n = FX.get(c.d.name, ('', 0))
        if fam == 'pump' and c.ctl != p and c.kind == 'card' and f == 'dmg':
            for t in c.tg:
                for u in t:
                    o = g.objs.get(u)
                    if o is not None and o.ctl == p and g.mt(o) - o.dmg <= n < g.mt(o) - o.dmg + k:
                        return True
        if fam == 'pump' and c.ctl != p and c.d.name == 'Gust':    # Gust ne renvoie que 3 de Might ou moins
            if any(u in g.objs and g.objs[u].ctl == p and g.mt(g.objs[u]) <= 3 < g.mt(g.objs[u]) + k for t in c.tg for u in t):
                return True
    if fam == 'weak' and any(o.ctl != p and g.mt(o) - o.dmg <= k and not (o.unt or o.d.nochoose) for o in g.units(ctl=1 - p) if o.dmg):
        return True                                # achever une unité blessée
    if fam == 'weak':                              # avec un sort de dégâts de ma main, tuer une unité qui lui aurait survécu
        for i in g.hand[p]:
            c = g.cdef[i]; f, n = FX.get(c.name, ('', 0))
            if c.name == 'Gust' and c.E + d.E <= dispo(g, p) and any(o.loc >= 2 and 3 < g.mt(o) <= 3 + k and not (o.unt or o.d.nochoose) for o in g.units(ctl=1 - p)):
                return True                        # puis Gust la renvoie en main
            if f == 'dmg' and c.E + d.E <= dispo(g, p) and any(n < g.mt(o) - o.dmg <= n + k for o in g.units(ctl=1 - p)):
                return True
    if g.sd is None or not g.sd.combat:
        return False
    l = g.sd.loc; atk = g.sd.atk == p; e = dispo(g, p) - d.E; plus = [k]
    for i in g.hand[p]:                            # deux sorts ensemble peuvent suffire
        c = g.cdef[i]; f = FX.get(c.name, ('', 0))
        if c is not d and c.typ == 'S' and f[0] == fam and c.E <= e:
            e -= c.E; plus.append(plus[-1] + f[1])

    def u(o, z=0):
        m = max(0, g.mt(o) + z); return (0 if o.stun else m, max(1, m - o.dmg) if fam == 'pump' or not z or z < 0 else max(1, m - z - o.dmg))
    A = g.units(l, p); B = g.units(l, 1 - p); now = bilan([u(o) for o in A], [u(o) for o in B], atk)
    for z in plus:
        for x in B if fam == 'weak' else A:
            if fam == 'weak':
                r = bilan([u(o) for o in A], [u(o, -z if o is x else 0) for o in B], atk)
            else:
                r = bilan([u(o, z if o is x else 0) for o in A], [u(o) for o in B], atk)
            if r[0] > now[0] or r[1] > now[1] or r[2] < now[2]:
                return True
    return False


def condamne(g, p):
    """Mes unités vont-elles toutes mourir dans ce combat sans tuer tous les adversaires ?"""
    if not g.soi or g.sd is None or not g.sd.combat:
        return False
    a, b, ha, hb = combat(g, p)
    return ha > 0 and hb > 0 and a < hb and b >= ha


def lame(g, p, o):
    """Hidden Blade quand mes unités sont condamnées : piocher 2 en tuant la mienne, ou donner 2 cartes pour tuer une unité majeure.
    Seule compte la force durable : un bonus de ce tour ne vaut rien au tour suivant."""
    if o.ctl == p:
        return SOI if o.loc == g.sd.loc else -9
    v = val(g, o) - o.tm
    if o.loc == g.sd.loc:
        a, b, ha, hb = combat(g, p); m = max(0, g.mt(o)); atk = g.sd.atk == p
        if outcome(a, b - (0 if o.stun else m), ha, hb - max(1, m - o.dmg), atk) >= 3:
            v += 6                       # le combat est gagné ou le champ est gardé
    return v


SOI = 4.5


def tval(g, p, it, fam, k, o):
    """Intérêt de viser l'objet o avec un effet de famille fam et de force k."""
    foe = o.ctl != p; v = val(g, o); at = 1.5 if o.loc >= 2 else 0
    if fam in ('kill', 'bounce'):
        if it is not None and it.d.name == 'Hidden Blade' and it.kind == 'card' and condamne(g, p):
            return lame(g, p, o)
        if fam == 'bounce':
            v = v * .75 - (1 if o.d.token is False else 0) + (1.5 if o.d.token else 0)
        else:
            v -= 1.5 if it is not None and it.d.name == 'Hidden Blade' else 0
        if not foe and o.d.typ == 'U':
            doomed = any(c.fin and c.ctl != p and any(o.uid in t for t in c.tg) for c in g.chain)
            return 3 - .2 * v if doomed else -v
        return v + at if foe else -v
    if fam == 'breach':
        return breach(g, p, o) if g.par.breche else v * .75 + (1.5 if o.d.token else -1) + at if foe else -v
    if fam == 'dmg':
        if not foe:
            return -v
        h = max(1, g.mt(o) - o.dmg)
        if g.nelder[p]:
            h = 1
        return v + at if h <= k else (.4 * k if g.sd and g.sd.combat and o.loc == g.sd.loc else .1 * k)
    if fam == 'weak':
        if not foe:
            return -k
        return min(k, max(0, g.mt(o))) * (1 if o.role else .1) + (v if o.dmg and g.mt(o) - k <= o.dmg else 0)
    if fam == 'stun':
        return (g.mt(o) + (2 if o.role else 0)) * (1 if foe else -1) if not o.stun else 0
    if fam in ('pump', 'atk'):
        return -k if foe else k * (1 if o.role and not (fam == 'atk' and o.role == 2) else .15) + .05 * g.mt(o)
    if fam == 'gear':
        return v if foe else -v
    if fam == 'save':
        return -v if foe else .1 * v
    if fam == 'shove':
        return g.mt(o) if foe else -1
    return v if foe else -v


def flip(g, p, d):
    """Gain apporté par un sort ou une unité jouée maintenant dans le combat en cours."""
    sd = g.sd; atk = sd.atk == p
    a, b, ha, hb = combat(g, p); now = outcome(a, b, ha, hb, atk)
    if not hb and not sd.combat:
        now = 6 if atk else -6
    best = now
    foes = [o for o in g.objs.values() if o.loc == sd.loc and o.ctl != p and o.d.typ == 'U'
            and not (o.unt or o.d.nochoose)]
    if d.typ == 'U':
        m = d.M + (d.assault if atk else d.shield); r = outcome(a + m, b, ha + m, hb, atk)
        if d.name == 'Tornado Warrior' and any(o.d.name in ('Steel Paws', 'Kharox') and not o.emp for o in g.units(sd.loc, p)):
            r = outcome(a + m + 7, b, ha + m + 7, hb, atk)      # Steel Paws passe à 7
        if g.plan and d.name == 'Tideturner':         # échange de place avec ma plus forte unité d'ailleurs
            x = max([0] + [g.mt(o) for o in g.units(ctl=p) if o.loc != sd.loc])
            r = max(r, outcome(a + x, b, ha + x, hb, atk))
        if g.plan and foes and (d.name == 'Janna, Savior' or d.name == 'Bedeviling Stranger'
                                and len(g.units(sd.loc)) >= 3):
            for o in foes:                      # l'unité adverse visée quitte le combat
                x = max(0, g.mt(o))
                r = max(r, outcome(a + m, b - (0 if o.stun else x), ha + m, hb - max(1, x - o.dmg), atk) + .5)
        return r - now
    if d.typ == 'G':
        return outcome(a + d.mb, b, ha + d.mb, hb, atk) - now if ha else 0
    fam, k = FX[d.name]
    if fam == 'breach' and g.plan:
        for o in foes:                          # rejouée, elle perd ses bonus et ses équipements
            m = max(0, g.mt(o)); x = max(0, o.d.M); z = m - x
            if o.d.token:
                best = max(best, outcome(a, b - (0 if o.stun else m), ha, hb - max(1, m - o.dmg), atk) + .5)
            elif z > 0:
                best = max(best, outcome(a, b - (0 if o.stun else z), ha, max(1, hb - z), atk) + .3 * z)
        for o in g.units(sd.loc, p):
            if o.d.name == 'Thousand-Tailed Watcher':
                z = sum(min(3, max(0, g.mt(x) - 1)) for x in foes); r = outcome(a, b - z, ha, max(1, hb - z), atk)
            else:
                r = now
            best = max(best, r + .4 * AGAIN.get(o.d.name, -2))
        return best - now
    if fam == 'pump' or (fam == 'atk' and atk):
        if not ha:
            return 0
        best = outcome(a + k, b, ha + k, hb, atk)
    elif fam in ('kill', 'bounce', 'dmg', 'weak', 'stun', 'decree'):
        for o in foes:
            m = max(0, g.mt(o)); h = max(1, m - o.dmg)
            if fam == 'dmg':
                if h > k:
                    r = outcome(a, b, ha, hb - k, atk)
                else:
                    r = outcome(a, b - (0 if o.stun else m), ha, hb - h, atk) + .5
            elif fam == 'weak':
                r = outcome(a, b - (0 if o.stun else min(k, m)), ha, max(1, hb - k), atk)
            elif fam == 'stun':
                r = outcome(a, b - (0 if o.stun else m), ha, hb, atk)
            elif d.name == 'Gust' and m > 3:
                continue
            else:
                r = outcome(a, b - (0 if o.stun else m), ha, hb - h, atk) + .5
            best = max(best, r)
        if d.name == 'Hidden Blade' and condamne(g, p):
            best = max(best, now + 2.5)         # au pire, tuer mon unité perdue et piocher 2
        if fam == 'decree' and a >= len(foes):
            best = max(best, 5)
    elif fam == 'swap' and foes and ha:
        x = max(g.mt(o) for o in foes); y = min(g.mt(o) for o in g.units(sd.loc, p))
        best = outcome(a + x - y, b - x + y, ha + x - y, max(1, hb - x + y), atk)
    elif fam in ('ride', 'grip') and atk and ha:
        best = now + .1
    return best - now


# effets d'arrivée qui valent la peine d'être rejoués avec Temporal Breach
AGAIN = {'The Empyrean': 5.5, 'Soulgorger': 4, 'Thousand-Tailed Watcher': 3, 'Lecturing Yordle': 2.2, 'Trifarian Captain': 2.2,
         'Maddened Marauder': 2, 'Bilgewater Tracker': 1.5, 'Ezreal, Prodigy': 2.5, 'Mordekaiser, Dominating': 5, 'Fizz, Trickster': 1}


def breach(g, p, o):
    """Bannir puis rejouer : bon sur mes effets d'arrivée, sur un jeton adverse ou une unité très équipée."""
    if o.ctl == p:
        if g.plan and any(c.fin and c.ctl != p and any(o.uid in t for t in c.tg) for c in g.chain):
            return 6 + AGAIN.get(o.d.name, 0) + .3 * val(g, o)       # le sort adverse part dans le vide
        return AGAIN.get(o.d.name, -.5) - (o.buff + sum(g.objs[u].d.mb for u in o.eq)) * .7
    if o.d.token:
        return val(g, o) + (1 if o.loc >= 2 else 0)
    return .8 * (o.buff + sum(g.objs[u].d.mb for u in o.eq)) - AGAIN.get(o.d.name, 0) + (.8 if not o.ex else 0)


def play_score(g, p, a, w=NAIF):
    """Note d'une carte jouable pendant ma phase principale."""
    d = g.cdef[a[1]]; frm = a[2]; q = 1 - p
    if d.typ == 'U':
        s = w.unite + w.uE * d.E + w.uM * d.M
        if d.reaction or d.ambush:
            s -= w.reac
        if frm == 'fd':
            s -= w.fd
        return s
    if d.typ == 'G':
        if w.reserve and g.leg[p].name == 'Emperor of the Sands' and d.equipment and (
                g.lex[p] or g.pen[p] + sum(g.rdy[p]) < d.E + 1) and not any(
                g.cdef[i].name == 'Arise!' for i in g.hand[p]):
            return -.1                    # Azir : un équipement par tour, avec l'énergie pour la légende
        return w.mat + .3 * d.E if g.has_unit(p) or d.deploy else 1.5
    fam, k = FX[d.name]; free = frm == 'fd'
    if free and w.garder and fam in ('kill', 'stun', 'breach', 'swap') and not (g.pts[p] >= 6 or danger(g, p)):
        cost = w.garder                   # une carte cachée vaut plus pendant le tour adverse
    else:
        cost = 0 if free else d.E * w.sE + d.P * w.sP
    if fam == 'dev':
        if d.name == 'Arise!':
            k = 2.2 * sum(1 for o in g.objs.values() if o.ctl == p and o.d.equipment)
            return k - 3
        return w.dev + (k + .5 if frm != 'trash' else k - .5)
    if fam == 'raise':
        m = max([0] + [g.cdef[i].E + g.cdef[i].M for i in g.trash[p] if g.cdef[i].typ == 'U'])
        return m * .8 - 5
    if fam == 'sweep':
        s = 0
        for o in g.units():
            if o.loc >= 2:
                s += val(g, o) * (1 if o.ctl == q else -1)
        return s - 5
    if fam == 'cull':
        x = [val(g, o) for o in g.units(ctl=q)]; y = [val(g, o) for o in g.units(ctl=p)]
        return (min(x) - (min(y) if y else 0) - .5) if x else BAD
    if fam in ('kill', 'bounce', 'dmg', 'gear'):
        best = 0
        for o in g.objs.values():
            if o.ctl == q and not o.unt and not o.d.nochoose:
                if fam == 'gear' and o.d.typ != 'G' or fam != 'gear' and o.d.typ != 'U':
                    continue
                if o.loc < 2 and d.name in ('Hextech Ray', 'Hidden Blade', 'Gust', 'Rebuke', 'Smite', 'Sky Splitter',
                                            'Get Excited!'):
                    continue
                if d.name == 'Gust' and g.mt(o) > 3:
                    continue
                if fam == 'dmg' and max(1, g.mt(o) - o.dmg) > k and not g.nelder[p]:
                    continue
                v = val(g, o) * (.8 if fam == 'bounce' else 1) + (w.bf if o.loc >= 2 else 0) - .8 * g.defl(o)
                best = max(best, v)
        return best - cost - (w.lame if d.name == 'Hidden Blade' else 0) + (1.5 if k == 1 and fam == 'gear' else 0)
    if fam == 'breach':
        if not w.breche:
            return max([0] + [val(g, o) * .8 + (2 if o.loc >= 2 else 0) for o in g.units(ctl=q) if not o.unt]) - cost
        l = g.bf and next((b for b in g.bfl() if g.bf[b].fd and g.bf[b].fd[0] == a[1]), -1) if frm == 'fd' else -1
        return max([BAD] + [breach(g, p, o) - (.8 * g.defl(o) if o.ctl == q else 0) for o in g.units() if not (o.ctl == q and o.unt)
                            and (l < 0 or o.loc == l)]) - cost
    if fam == 'fight':
        x = max([0] + [g.mt(o) for o in g.units(ctl=p)]); y = [val(g, o) for o in g.units(ctl=q) if g.mt(o) <= x]
        return max(y) - cost if y else BAD
    if fam == 'ride':
        for l in g.bfl():
            if not g.bf[l].scored >> p & 1 and not g.has(l, q) and g.bf[l].ctl != p:
                return 5 if any(o.ex for o in g.units(ctl=p)) else BAD
        return BAD
    if fam == 'sac':
        return BAD
    if w.pioche and not g.plan and d.name in ('Discipline', 'Stupefy') and frm != 'fd' and g.units() and (
            g.pen[p] + sum(g.rdy[p]) >= w.pioche + d.E):
        return .3                         # rien de mieux à faire : le jouer pour piocher
    return BAD        # tours de combat, contres : gardés pour les affrontements


class Simple:
    """Joueur à règles fixes. eps : part de hasard (pour varier les simulations)."""
    fast = 1

    def __init__(self, seed=0, eps=0.0, w=None):
        self.w = w or NAIF; self.fix = w is not None
        self.x = seed * 2654435761 + 12345 & 0xFFFFFFFF or 1
        self.eps = eps

    def rnd(self):
        x = self.x; x ^= x << 13 & 0xFFFFFFFF; x ^= x >> 17; x ^= x << 5 & 0xFFFFFFFF; self.x = x
        return x / 4294967296

    def __call__(self, g, p, kind, opts, it):
        if not self.fix:
            self.w = PAR.get(g.names[p] + '/' + g.names[1 - p]) or PAR.get(g.names[p], NAIF); self.fix = True
        if not self.su:
            self.su = 1; self.pl = le_plan(g, p) if self.plan and g.names else None
            if self.pl and self.plan == 1:
                self.pl = SANS
            z = {k[2:]: v for k, v in self.w.c.items() if k[:2] == 'p:'} if self.pl else None
            if z:
                self.pl = {k: v + z.get(k, 0) for k, v in self.pl.items()}
        g.par = self.w; g.soi = self.soi; g.plan = self.pl is not None
        f = getattr(self, 'c_' + kind, None)
        if f is None:
            return self.other(g, p, kind, opts, it)
        r = f(g, p, opts, it)
        if self.pl and self.der and (kind == 'focus' or kind == 'react') and opts[r][0] == 'pass':
            x = derniere(g, p, kind, opts)
            return x if x >= 0 else r
        return 0 if r is None else r

    def best(self, sc):
        """Indice de la meilleure note ; un peu de bruit pour les simulations."""
        e = self.eps
        if e:
            sc = [s + (self.rnd() - .5) * 6 * e if s > BAD + 1 else s for s in sc]
        self.sc = sc                # notes de la dernière décision, lues par la recherche
        return max(range(len(sc)), key=sc.__getitem__)

    plan = 2              # 0 : ancien joueur, sans plan de jeu ; 1 : seulement les gestes de défense ; 2 : plan complet
    pl = None
    su = 0

    def combo(self, g, p, a):
        """Astral Heron sur un champ : ma première carte du tour rend la suivante presque gratuite. Gain de cette suivante."""
        if g.np[p] or not any(o.ctl == p and o.loc >= 2 and o.d.name == 'Astral Heron' for o in g.objs.values()):
            return 0
        d = g.cdef[a[1]]; r = g.pen[p] + sum(g.rdy[p]) - (0 if a[2] == 'fd' else d.E); b = 0
        for i in g.hand[p]:
            e = g.cdef[i]
            if i != a[1] and e.E - 2 <= r and (e.reaction or e.action) and FX.get(e.name, ('',))[0] in DEF:
                b = max(b, flip(g, p, e))
        return b

    def bonus(self, g, p, a):
        """Ce que le plan de jeu ajoute à la note d'un coup de la phase principale."""
        k = a[0]; t = self.pl
        if k == 'hide' and t['cache'] and cache_vaine(g, p, a[1], a[2]):
            return -9
        if k == 'hide' and t['baron'] and not (t['embuscade'] and g.cdef[a[1]].name == 'Temporal Breach'):
            if baron(g, p) < 3:
                return 0
            la = any(o.d.name == 'Baron Nashor' for o in g.units(a[2], p)); n = g.cdef[a[1]].name
            # Tideturner : ailleurs que chez le Baron, pour l'y amener ; Stranger : là où j'ai 2 unités
            return t['garde'] if n == 'Tideturner' and not la or n == 'Bedeviling Stranger' and len(g.units(a[2], p)) >= 2 else 0
        if k == 'hide':
            if g.cdef[a[1]].name == 'Bedeviling Stranger':       # il lui faut 2 unités : avec lui et l'attaquant, cela fait 4
                return t['pose'] + (t['piege'] if len(g.units(a[2], p)) >= 2 else 0)
            if t['embuscade'] and g.cdef[a[1]].name == 'Temporal Breach':
                return t['pose'] + (t['embuscade'] if any(AGAIN.get(o.d.name, 0) >= 2 for o in g.units(a[2], p)) else 0)
            return t['pose']
        if k != 'play':
            return 0
        d = g.cdef[a[1]]; L = [l for l in g.bfl() if g.bf[l].ctl == p]; s = 0
        if t['baron'] and d.name in RANIME and not any(g.cdef[i].name in GROS for i in g.trash[p]):
            s -= t['attend']                    # attendre que Baron Nashor soit dans la défausse
        if t['baron'] and a[2] != 'fd' and baron(g, p) == 3 and d.name in ('Tideturner', 'Bedeviling Stranger'):
            s -= t['garde']                     # mieux vaut les cacher pour protéger le Baron
        n = d.name; fin = g.pts[p] >= 6 or danger(g, p)
        s += t.get('j:' + n, 0)
        if t['arise'] and n == 'Arise!':          # un Sand Soldier par équipement : attendre d'en avoir 3, mieux 4
            k = sum(o.ctl == p and o.d.equipment for o in g.objs.values())
            s += -t['arise'] if k < 3 and not fin else t['arise'] * (.5 if k == 3 else 1) if k >= 3 else 0
        if t['finir'] and n == 'Azir, Sovereign':
            s += .5 * t['finir'] if fin else -t['finir']
        if t['legende'] and n == 'Azir, Sovereign' and not fin and 0 <= soldat(g, p) <= dispo(g, p) < d.E + soldat(g, p):
            s -= t['legende']                   # d'abord un équipement et un Sand Soldier
        if t['tour1'] and d.equipment and not g.eqp[p]:
            s += t['tour1']
        if n == 'Rift Herald':
            s += t['herald']
        if n == 'Star-Crossed' and t['reserve'] and not any(g.mt(o) >= 7 or o.d.name == 'Rift Herald' for o in g.units(ctl=1 - p)):
            s -= t['reserve']
        if t['renvoi'] and n in ('Star-Crossed', 'Rebuke') and any(o.d.name == 'Rift Herald' and (o.loc >= 2 or n != 'Rebuke') for o in g.units(ctl=1 - p)):
            s += t['renvoi']
        if n == 'Temporal Breach' and t['embuscade'] and not fin:
            s -= t['embuscade']
        if n == 'Time Warp':
            s += t['warp'] if g.pts[p] >= 5 else -t['warp']
        if n in ('Stupefy', 'Discipline'):
            s -= t['patience']
        if n == 'Cull the Weak' and t['double'] and any(fini(g, p, o) for o in g.units(ctl=p)):
            s += t['double']
        if n in ('Spinning Axe', 'Long Sword'):
            s -= t['arme']
        if n == 'Draven, Showboat':
            s += t['tardif'] if g.pts[p] >= 4 else -t['tardif']
        if d.name == 'Astral Heron' and L:
            s += t['heron']
        if d.name == 'Bedeviling Stranger' and a[2] != 'fd':
            s -= t['piege']                     # il vaut bien plus caché que posé comme simple unité
        if L and a[2] != 'fd':
            r = g.pen[p] + sum(g.rdy[p]); n = [g.cdef[i].E for i in g.hand[p] if i != a[1] and outil(g.cdef[i]) and not g.cdef[i].hidden]
            if n and r >= min(n) > r - d.E and any(tenue(g, p, l) < 2 for l in L):
                s -= t['res']                   # garder de quoi défendre pendant le tour adverse
        return s

    # -- phase principale
    def score(self, g, p, a):
        s = self.score0(g, p, a)
        return s + self.bonus(g, p, a) if self.pl and s > BAD else s

    def score0(self, g, p, a):
        k = a[0]
        if k == 'end':
            return 0
        if k == 'play':
            r = play_score(g, p, a, self.w)
            return r + self.w.c.get('j:' + g.cdef[a[1]].name, 0) if self.w.c and r > BAD else r
        if k == 'move':
            if a[1] < 2:
                return BAD
            if self.pl and g.bf[a[1]].ctl == p and not g.has(a[1], 1 - p):
                o = self.renfort(g, p, a[1])
                return self.pl['renf'] if o else BAD
            if self.pl and self.pl['marche'] and baron(g, p) == 1:
                x = attack(g, p, a[1], self.w)       # un Traveling Merchant qui bouge défausse le Baron
                return x[0] + (self.pl['marche'] if any(o.d.name == 'Traveling Merchant' for o in x[1]) else 0)
            x = attack(g, p, a[1], self.w)[0]
            if self.pl and x > BAD:
                x += self.pl['assaut' if g.has(a[1], 1 - p) else 'prise']
                if self.pl['hall'] and g.bf[a[1]].d.name == 'Hall of Legends' and 0 <= soldat(g, p) <= dispo(g, p):
                    x -= self.pl['hall']
                if self.pl['tuer'] and any(o.d.name == 'Rift Herald' for o in g.units(a[1], 1 - p)):
                    x += self.pl['tuer']
            return x
        if k == 'equip':
            e = g.objs[a[1]]
            r = self.w.equip + e.d.mb - (1.5 if e.d.mb == 0 else 0)
            if g.leg[p].name == 'Emperor of the Sands' and not g.lex[p]:
                r -= 3
            return r
        if k == 'leg':
            return self.w.leg if a[1] == 'azir' else 2 if a[1] == 'forge' else .5 if any(
                o.ctl == p and not o.ex and o.d.typ == 'U' for o in g.objs.values()) else BAD
        if k == 'emp':
            return self.redresse(g, p) if g.objs[a[1]].d.name == 'Riven, Deserter' else self.w.emp if g.objs[a[1]].d.name != 'Tail-Cloaked Matriarch' \
                else max([BAD] + [g.cdef[i].M for i in g.trash[p] if g.cdef[i].typ == 'U' and g.cdef[i].E <= 3 and g.cdef[i].P <= 1])
        if k == 'hide':
            d = g.cdef[a[1]]
            if a[1] == g.champ[p]:
                return -1
            return self.w.cache + self.w.c.get('h:' + d.name, 0) + (self.w.caches if d.typ == 'S' else 0) if sum(g.rdy[p]) + sum(g.exh[p]) > 2 else -1
        return 0

    def redresse(self, g, p):
        """Riven : épuiser une petite unité prête (Innovator d'abord, qui rapporte) pour redresser ma plus grosse unité épuisée."""
        P = [o for o in g.units(ctl=p) if not o.ex]; F = [g.mt(o) for o in g.units(ctl=p) if o.ex]
        inno = any(o.d.name == 'Reckless Innovator' for o in P)
        if F and P and max(F) > min(g.mt(o) for o in P):
            return .4 * (max(F) - min(g.mt(o) for o in P)) + inno
        return .8 if inno else BAD

    def c_coutequip(self, g, p, opts, it):
        """Blade of the Exile : 0 payer une rune, 1 épuiser une unité (petite, ou Innovator)."""
        return int(any(o.d.name == 'Reckless Innovator' or g.mt(o) <= 2 for o in g.units(ctl=p) if not o.ex))

    der = 1               # 0 : ancien joueur, qui laissait perdre ses cartes cachées avec leur champ (pour mesurer)
    im = None             # poids appris sur les parties du joueur avancé (imite.py)
    soi = 1               # 0 : ancien joueur, qui ne tuait pas sa propre unité condamnée au combat
    sc = None
    halt = -1             # simulations : tour pendant lequel on s'arrête après le coup étudié

    def c_main(self, g, p, opts, it):
        if g.turn == self.halt:
            return len(opts) - 1
        sc = [self.score(g, p, a) for a in opts]
        if self.pl and self.pl['ordre']:             # bouger d'abord : l'énergie reste libre pour les sorts du combat
            m = [i for i, a in enumerate(opts) if a[0] == 'move' and a[1] >= 2 and sc[i] > 0]
            if m:
                h = max(sc[i] for i in m)
                for i, a in enumerate(opts):
                    if a[0] == 'play' and sc[i] >= h and g.cdef[a[1]].typ == 'U' and not self.aide(g, p, a):
                        sc[i] = h - .01
        return self.best(imite.corrige(g, p, 'main', opts, sc, self.im) if self.im else sc)

    def aide(self, g, p, a):
        """Cette unité doit-elle être posée avant de bouger ? Non si elle prend l'énergie d'un sort de combat de ma main."""
        d = g.cdef[a[1]]; e = dispo(g, p)
        if a[2] == 'fd' or d.deploy or d.ambush or 'play' in d.tr or d.accel and e >= d.E + 1:
            return True
        # sans sort de combat dont cette unité prendrait l'énergie, l'ordre ne change rien
        return not any(c.typ == 'S' and (c.reaction or c.action) and FX.get(c.name, ('',))[0] in COMBAT and c.E <= e < c.E + d.E
                       for c in (g.cdef[i] for i in g.hand[p]))

    def renfort(self, g, p, l):
        """Unité de ma base à envoyer sur mon champ : seulement si cela le rend défendable."""
        t = tenue(g, p, l)
        if t == 2:
            return None
        M = [o for o in g.units(ctl=p) if o.loc < 2 and not o.ex and g.canmove(o)]
        M.sort(key=lambda o: -g.mt(o) - (9 if o.d.name == 'Astral Heron' else 0))
        for o in M:
            if t or tenue(g, p, l, m=max(0, g.mt(o)) + o.d.shield) == 2:
                return o
        return None

    def c_mover(self, g, p, opts, it):
        _, dest, os = it
        if self.pl and dest >= 2 and g.bf[dest].ctl == p and not g.has(dest, 1 - p):
            o = None if os else self.renfort(g, p, dest)
            return opts.index(o.uid) if o and o.uid in opts else len(opts) - 1
        if dest < 2:
            return 0 if not os else len(opts) - 1
        s = {o.uid for o in attack(g, p, dest, self.w)[1]}
        for i, u in enumerate(opts):
            if u in s:
                return i
        return len(opts) - 1

    # -- affrontement
    def c_focus(self, g, p, opts, it):
        sc = []
        for a in opts:
            if a[0] == 'pass':
                sc.append(self.w.focus)
            elif a[0] == 'play':
                d = g.cdef[a[1]]
                sc.append(flip(g, p, d) - (0 if a[2] == 'fd' else self.w.fE * d.E + self.w.fP * d.P) + self.w.c.get('f:' + d.name, 0))
                if self.pl:
                    sc[-1] = max(sc[-1], .8 * self.combo(g, p, a))
            else:
                x, y, hx, hy = combat(g, p)
                sc.append(outcome(x + 2, y, hx + 2, hy, 1) - outcome(x, y, hx, hy, 1) if g.sd.atk == p and hx else BAD)
        return self.best(imite.corrige(g, p, 'focus', opts, sc, self.im) if self.im else sc)

    def c_react(self, g, p, opts, it):
        c = g.chain[-1]; n = len(opts) - 1
        if c.ctl == p:
            return n
        sc = []; offre = 0
        hurt = [g.objs[u] for t in c.tg for u in t if u in g.objs and g.objs[u].ctl == p and g.objs[u].d.typ == 'U']
        threat = (sum(val(g, o) for o in hurt) if c.kind == 'card' or c.key in ('morde',) else 0) + (
            c.d.E * .5 if c.kind == 'card' else 0)
        fam0 = FX.get(c.d.name, ('', 0)) if c.kind == 'card' else ('', 0)
        if self.pl and self.pl['casse'] and c.kind == 'card':
            threat += self.pl['casse'] * sum(g.objs[u].d.typ == 'G' and g.objs[u].ctl == p for t in c.tg for u in t if u in g.objs)
        for a in opts:
            if a[0] == 'pass':
                sc.append(self.w.react); continue
            if a[0] != 'play':
                sc.append(BAD); continue
            d = g.cdef[a[1]]; fam, k = FX.get(d.name, ('', 0))
            if d.typ != 'S':
                x = offrande(g, p, a[1]) if a[2] == 'fd' and self.pl and self.der else 0
                sc.append(BAD if a[2] != 'fd' else x if x > 1 else -1); offre = max(offre, x)
            elif fam == 'breach' and self.pl:
                l = next((l for l in g.bfl() if g.bf[l].fd and g.bf[l].fd[0] == a[1]), -1) if a[2] == 'fd' else -1
                o = next((o for o in hurt if o.loc == l), None)
                sc.append(.6 * val(g, o) + AGAIN.get(o.d.name, 0) if o and not o.d.token and fam0[0] in ('kill', 'dmg', 'bounce', 'weak', 'swap', 'stun') else BAD)
            elif fam == 'counter':
                sc.append(threat - self.w.contre if c.kind == 'card' else threat - 4)
            elif fam == 'pump' and fam0[0] == 'dmg' and hurt and not hurt[0].d.token:
                o = hurt[0]; h = g.mt(o) - o.dmg
                sc.append(val(g, o) - 1.5 if h <= fam0[1] < h + k else BAD)
            elif fam == 'pump' and d.name == 'Punch First':
                sc.append(BAD)
            elif d.name in ('Hidden Blade', 'Retreat', 'Sacrifice') and hurt and fam0[0] in ('kill', 'dmg', 'bounce'):
                sc.append(2.5)
            else:
                sc.append(BAD)
        if offre > 1:                     # une carte cachée meurt à la place d'une unité utile
            return self.best(sc)
        return self.best(imite.corrige(g, p, 'react', opts, sc, self.im) if self.im else sc)

    # -- choix secondaires
    def c_target(self, g, p, opts, it):
        n = it.d.name if it.kind == 'card' else it.key
        k = len(it.tg) - 1
        s = g.tslots(it)[k]
        if s.k in 'sa':
            f = [i for i, u in enumerate(opts) if any(c.uid == u and c.ctl != p for c in g.chain)]
            return f[-1] if f else 0
        if s.k == 't':
            return max(range(len(opts)), key=lambda i: -1 if opts[i] is None else g.cdef[opts[i]].E + g.cdef[opts[i]].M)
        if s.k == 'l' and self.pl and n == 'bedevil':
            return max(range(len(opts)), key=lambda i: (len(g.units(opts[i])) >= 4) * (1 + sum(g.mt(o) for o in g.units(opts[i], 1 - p))
                                                                                    + (9 if g.sd and g.sd.loc == opts[i] else 0)))
        if s.k == 'l':
            return max(range(len(opts)), key=lambda i: len(g.units(opts[i], 1 - p)))
        if s.k == 'd':
            u = g.objs[it.tg[k - 1][0]]
            return self.best([self.dest(g, p, u, l) for l in opts])
        fam, v = FX.get(n, TF.get(n, ('kill', 0)))
        if n == 'Get Excited!':
            v = max([0] + [g.cdef[i].E for i in g.hand[p]])
        if n == 'tide' and self.pl and g.sd and g.sd.loc == g.here(it):
            a, b, ha, hb = combat(g, p); atk = g.sd.atk == p; m = g.mt(g.objs[it.src]) if it.src in g.objs else 2
            now = outcome(a, b, ha, hb, atk)
            return self.best([0 if u is None else outcome(a + g.mt(g.objs[u]) - m, b, ha + g.mt(g.objs[u]) - m, hb, atk) - now
                              - .05 * val(g, g.objs[u]) for u in opts])
        cur = it.tg[k]; sc = []
        for u in opts:
            if u is None:
                sc.append(0); continue
            o = g.objs[u]
            if n in OWN2 and k % 2 == 0 and n != 'Switcheroo':        # première cible alliée
                sc.append((-val(g, o) if n in ('Star-Crossed', 'Deathgrip') else g.mt(o)) + (2 if o.role else 0))
            elif n == 'Deathgrip':
                sc.append(val(g, o))
            elif n == 'Switcheroo':
                if k == 0:
                    sc.append(g.mt(o) if o.ctl != p else 0)
                else:
                    f = g.objs[it.tg[0][0]]
                    sc.append(-g.mt(o) if o.ctl == p and f.ctl != p else g.mt(o) if o.ctl != p and f.ctl == p else -9)
            elif n == 'Falling Star' and k == 1 and it.tg[0]:
                f = it.tg[0][0]; h = g.mt(o) - o.dmg
                sc.append((val(g, o) + 2 if 3 < h <= 6 else -1) if u == f else tval(g, p, it, fam, v, o))
            elif n == 'Falling Star':
                h = g.mt(o) - o.dmg
                sc.append(val(g, o) * .9 if o.ctl != p and 3 < h <= 6 else tval(g, p, it, fam, v, o))
            elif fam == 'own':
                if n in ('mate', 'portal', 'arise2', 'riven'):
                    sc.append((g.mt(o) * .2 + (1 if o.ex else 0)) * (1 if o.ctl == p else -1))
                elif o.d.typ == 'U':
                    m = g.objs[it.src].d.mb if n in ('equip', 'quick') and it.src in g.objs else 2
                    sc.append(boost(g, p, o, max(1, m)) * (1 if o.ctl == p else -1))
                elif n == 'weapon' and self.pl and self.pl['soldat']:
                    sc.append(o.d.mb + 1.2 * (o.d.name == 'Eye of the Herald') - 3 * (o.att is not None and o.att != 0) + .1)
                else:
                    sc.append(o.d.mb if o.ctl == p else -1)
            else:
                sc.append(tval(g, p, it, fam, v, o))
            if self.pl and self.pl['arme'] and n in ('quick', 'equip') and o.ctl == p and o.d.typ == 'U' and o.d.M + o.buff < 4:
                sc[-1] -= self.pl['arme']         # Spinning Axe se perd avec son porteur : une unité solide
        return self.best(sc)

    def dest(self, g, p, u, l):
        """Où déplacer une unité (à moi ou à l'adversaire) par un effet."""
        if u.ctl == p:
            if l < 2:
                return 0
            f = [o for o in g.units(l, 1 - p)]
            if g.bf[l].scored >> p & 1:
                return -1
            if not f:
                return 6 if g.bf[l].ctl != p else 0
            return 5 if g.mt(u) + u.d.assault >= sum(g.mt(o) for o in f) and len(f) == 1 else -4
        if l < 2:
            return 1
        me = sum(g.mt(o) for o in g.units(l, p))
        return 4 if me >= g.mt(u) else -3

    def c_loc(self, g, p, opts, it):
        d = it.d; sc = []
        for l in opts:
            if l < 2:
                sc.append(self.w.base)
                continue
            f = sum(g.mt(o) for o in g.units(l, 1 - p)); m = sum(g.mt(o) for o in g.units(l, p))
            if d.typ == 'G':
                sc.append(2 + (1 if g.bf[l].ctl == p else 0) + (.5 if m else 0))
            elif g.sd and l == g.sd.loc:
                sc.append(5)
            elif g.bf[l].ctl == p:
                enemy = sum(g.mt(o) for o in g.units(ctl=1 - p) if o.loc < 2)
                if self.pl and self.pl['abri'] > -9:        # deck qui tient ses champs ; les autres gardent la règle générale
                    sc.append(self.w.defend + self.pl['tient'] if tenue(g, p, l, it.id, d.M + d.shield) else self.w.base - self.pl['abri'])
                    continue
                sc.append(self.w.defend if m < enemy + 2 else .9)
            else:
                sc.append(3 if not f else 0)
        return self.best(sc)

    def c_tokloc(self, g, p, opts, it):
        e = sum(g.mt(o) for o in g.units(ctl=1 - p) if o.loc < 2)
        return self.best([1 if l < 2 else 2 if sum(g.mt(o) for o in g.units(l, p)) < e + 2 else .8 for l in opts])

    def premier(self, g, p, i):
        """La carte i donne-t-elle une unité dès mon premier tour (2 runes si je commence, 3 sinon) ?"""
        d = g.cdef[i]; r = 2 if g.first == p else 3
        if g.leg[p].name == 'Emperor of the Sands' and d.equipment:
            return d.E + 1 <= r                    # équipement + légende : un Sand Soldier
        return d.E <= r and not d.P and (d.typ == 'U' or d.name in ('Up from the Deep', 'Guards!'))

    def c_mulligan(self, g, p, opts, back):
        if TOUR1[0]:                               # sans unité au premier tour : changer 2 cartes ; sinon garder celle qu'on a
            T = mull(g, p)
            T = T[str(int(g.first == p))] if T else {}
            une = [i for i in g.hand[p] if i not in back and self.premier(g, p, i)]
            if not une:
                k = [j for j, i in enumerate(opts) if i is not None]
                return max(k, key=lambda j: -T.get(g.cdef[opts[j]].name, (0, 9))[0]) if k else len(opts) - 1
            if len(une) == 1 and une[0] in opts:
                q = [i for i in opts if i != une[0]]; return opts.index(q[self.mull1(g, p, q, back)])
        return self.mull1(g, p, opts, back)

    def mull1(self, g, p, opts, back):
        sc = []
        T = mull(g, p) if self.w.table else None
        if T:                                      # table mesurée par simulation (tools/mulligan.py)
            T = T[str(int(g.first == p))]
            sc = [0.0 if i is None else -self.w.seuil - T.get(g.cdef[i].name, (0, 9))[0] for i in opts]
            return max(range(len(sc)), key=sc.__getitem__)
        if self.w.main2:
            return self.mull2(g, p, opts, back)
        for i in opts:
            if i is None:
                sc.append(self.w.mull)
            else:
                d = g.cdef[i]; sc.append(d.E + (1 if FX.get(d.name, ('',))[0] in ('counter',) else 0))
        return max(range(len(sc)), key=sc.__getitem__)

    def mull2(self, g, p, opts, back):
        early = [i for i in g.hand[p] if i not in back and g.cdef[i].typ != 'S' and g.cdef[i].E <= 3]
        sc = []
        for i in opts:
            if i is None:
                sc.append(4.2 if early else 1.6)
            else:
                d = g.cdef[i]
                sc.append(d.E if d.typ != 'S' else 5 if not early and FX[d.name][0] not in ('dmg', 'kill') else d.E + 1)
        return max(range(len(sc)), key=sc.__getitem__)

    def c_discard(self, g, p, opts, it):
        n = sum(g.rdy[p]) + sum(g.exh[p])
        ray = self.keepcost(g, p)
        if self.pl and self.pl['baron']:
            return max(range(len(opts)), key=lambda i: jeter(g, p, opts[i], self.pl['cle']))

        def s(i):
            d = g.cdef[i]
            if ray == 'graveyard' and (d.flow or d.typ == 'U' and d.E >= 6):
                return 9 + d.E
            return (d.E - n if d.E > n + 1 else 0) - .05 * d.E
        if it is not None and getattr(it, 'd', None) is not None and it.d.name == 'Get Excited!':
            return max(range(len(opts)), key=lambda i: g.cdef[opts[i]].E)
        return max(range(len(opts)), key=lambda i: s(opts[i]))

    def keepcost(self, g, p):
        return 'graveyard' if g.leg[p].name in ('Heart of the Tempest', 'Scorn of the Moon') else ''

    def c_predict(self, g, p, opts, it):
        d = g.cdef[it[1]]; n = sum(g.rdy[p]) + sum(g.exh[p])
        return int(d.E > n + 3 or (d.E <= 1 and d.typ == 'G' and n > 6))

    def c_order(self, g, p, opts, it):
        n = sum(g.rdy[p]) + sum(g.exh[p])
        return max(range(len(opts)), key=lambda i: g.cdef[opts[i]].E if g.cdef[opts[i]].E <= n + 1 else -1)

    def c_pick(self, g, p, opts, it):
        if self.pl and self.pl['herald'] and it.key in ('heralddie', 'heraldmove'):
            H = [g.cdef[i] for i in g.hand[p]]; big = sum(d.typ == 'U' and d.E >= 8 for d in H)
            # à sa mort, Rift Herald pose une unité sans payer son énergie : la plus grosse
            return max(range(len(opts)), key=lambda i: -1 if opts[i] is None else g.cdef[opts[i]].E + g.cdef[opts[i]].M
                       if it.key == 'heralddie' or not big else g.cdef[opts[i]].M + (4 if g.cdef[opts[i]].E <= 5 else 0))
        if self.pl and self.pl['baron']:
            H = [g.cdef[i].name for i in g.hand[p]]; b = baron(g, p); r = sum(g.rdy[p]) + sum(g.exh[p])

            def note(i):
                if i is None:
                    return -1
                d = g.cdef[i]
                if d.name == 'Baron Nashor':     # à la défausse avec Lightning Rush, sauf si je peux le payer
                    return 30 if r >= 9 and b < 3 else -.5
                if d.name in RANIME:
                    return 20 if b < 3 and not any(n in RANIME for n in H) else 3
                return -.2 if d.flow and it.d.name == 'Lightning Rush' else d.E if d.E <= r + 1 else .5
            return max(range(len(opts)), key=lambda i: note(opts[i]))
        n = sum(g.rdy[p]) + sum(g.exh[p])
        return max(range(len(opts)), key=lambda i: -1 if opts[i] is None else
                   g.cdef[opts[i]].E if g.cdef[opts[i]].E <= n + 1 else .5)

    def c_snatch(self, g, p, opts, it):
        return max(range(len(opts)), key=lambda i: g.cdef[opts[i]].E)

    def c_cull(self, g, p, opts, it):
        if self.pl and self.pl['double']:        # celle qui a conquis a déjà fait son travail
            return min(range(len(opts)), key=lambda i: val(g, g.objs[opts[i]]) - (2 if g.objs[opts[i]].d.tr.get('die') else 0)
                       - (self.pl['double'] if fini(g, p, g.objs[opts[i]]) else 0))
        return min(range(len(opts)), key=lambda i: val(g, g.objs[opts[i]]) - (2 if g.objs[opts[i]].d.tr.get('die') else 0))

    def c_sacrifice(self, g, p, opts, it):
        if self.pl:
            for i, u in enumerate(opts):         # d'abord l'unité que l'adversaire vise déjà
                if any(c.fin and c.ctl != p and any(u in t for t in c.tg) for c in g.chain):
                    return i
        return self.c_cull(g, p, opts, it)

    def c_fatigue(self, g, p, opts, it):
        """Unité à épuiser (Life from Stone) : une qui n'attaquera pas, sur un champ de préférence."""
        return min(range(len(opts)), key=lambda i: (g.objs[opts[i]].d.name != 'Reckless Innovator', g.objs[opts[i]].loc < 2, g.mt(g.objs[opts[i]])))

    def c_assign(self, g, p, opts, n):
        def s(u):
            o = g.objs[u]; h = g.lethal(o, p)
            return val(g, o) if h <= n else -h
        return max(range(len(opts)), key=lambda i: s(opts[i]))

    def c_may(self, g, p, opts, it):
        k = it.key
        if k in ('hall',):
            if self.pl and self.pl['hall']:                     # payer 1 seulement si la légende peut resservir
                return int(bool(g.lex[p] and dispo(g, p) >= 2 and (g.eqp[p] or any(g.cdef[i].equipment for i in g.hand[p]))))
            return 1 if g.lex[p] else 0
        if k == 'guidebot':
            o = g.objs.get(it.src); return int(o is not None and it.x > (o.d.M if o.base < 0 else o.base))
        if k == 'guards2':
            o = g.objs.get(it.x)
            return int(o is not None and any(not g.bf[l].scored >> p & 1 and not g.has(l, 1 - p) and l != o.loc and
                                             g.bf[l].ctl != p for l in g.bfl()))
        if k == 'morde':
            return int(any(o.ctl != p and not (o.unt or o.d.nochoose) for o in g.units()))
        if k == 'kennen':
            return int(any(o.ctl != p and g.mt(o) >= 2 for o in g.units()))
        if k == 'tide':
            m = g.objs.get(it.src)
            if m is None:
                return 0
            if self.pl and g.sd and g.sd.loc == m.loc:      # amener une unité forte, même depuis un autre de mes champs
                a, b, ha, hb = combat(g, p); atk = g.sd.atk == p; z = g.mt(m); y = outcome(a, b, ha, hb, atk)
                return int(any(o.loc != m.loc and outcome(a + g.mt(o) - z, b, ha + g.mt(o) - z, hb, atk) > y for o in g.units(ctl=p)))
            if m.loc >= 2:
                return int(any(o.loc < 2 and g.mt(o) > g.mt(m) for o in g.units(ctl=p)))
            return 0
        if k == 'goatherd':
            return int(any(o.ctl != p and o.d.typ == 'G' and o.d.E <= 4 for o in g.objs.values()))
        if k == 'weapon':
            return int(any(o.ctl == p and o.d.equipment and not o.att for o in g.objs.values()))
        if k in ('evelynn', 'blind'):
            m = g.objs.get(it.src)
            if m is None:
                return 0
            me = sum(g.mt(o) for o in g.units(m.loc, p))
            return int(any(o.loc != m.loc and g.mt(o) <= me and not o.unt and not o.d.nochoose
                           for o in g.units(ctl=1 - p)))
        if k == 'monastery':
            return int(sum(g.rdy[p]) + sum(g.exh[p]) < 8)
        return 1

    def c_accel(self, g, p, opts, it):
        # utile seulement si l'unité peut encore attaquer ce tour-ci
        if g.tp != p or g.sd or g.ph != 5:
            return 0
        m = it.d.M if not isinstance(it, tuple) else 2
        if self.pl and self.pl['arme']:          # une arme à prix payable, à poser pendant le combat (énergie : unité, Accelerate, arme)
            r = g.pen[p] + sum(g.rdy[p]) - it.d.E - 1 if not isinstance(it, tuple) else 0
            m += max([0] + [g.cdef[i].mb for i in g.hand[p] if g.cdef[i].name in ('Spinning Axe', 'Long Sword') and g.cdef[i].E <= r])
        return int(any(not g.bf[l].scored >> p & 1 and g.bf[l].ctl != p and
                       sum(g.mt(o) for o in g.units(l, 1 - p)) < m
                       for l in g.bfl()))

    def other(self, g, p, kind, opts, it):
        if kind in ('opt', 'repeat'):
            return 1 if it.d.name != 'Pyke, Dockside Butcher' else self.c_accel(g, p, opts, it)
        if kind == 'rancon':                       # Hard Bargain : payer 2 pour garder mon sort
            return 1
        if kind == 'spendbuff':
            return 0
        if kind == 'mode':
            return 0
        if kind == 'source':
            return 0
        if kind == 'showoff':
            return max(range(len(opts)), key=lambda i: -1 if opts[i] is None else opts[i][0])
        if kind == 'showdown':
            return 0
        if kind == 'trigorder':
            return 0
        return 0


OWN2 = ('Star-Crossed', 'Rampage', 'Riposte', 'Repulse', 'Ride the Wind', 'Deathgrip', 'Retreat')
# capacités : famille d'effet pour le choix des cibles
TF = {'kennen': ('stun', 0), 'vi': ('stun', 0), 'tracker': ('dmg', 1), 'marai': ('dmg', 2), 'elder': ('dmg', 99),
      'bedevil': ('bounce', 0), 'marauder': ('shove', 0), 'janna': ('shove', 0), 'evelynn': ('shove', 0),
      'blind': ('shove', 0), 'morde': ('kill', 0), 'akshan': ('gear', 0), 'goatherd': ('gear', 0),
      'azir': ('own', 0), 'mate': ('own', 0), 'rookie': ('own', 0), 'armory': ('own', 0), 'portal': ('own', 0),
      'quick': ('own', 0), 'equip': ('own', 0), 'weapon': ('own', 0), 'forge': ('own', 0), 'arise2': ('own', 0), 'riven': ('own', 0), 'moine': ('own', 0),
      'fortified': ('own', 2), 'tide': ('own', 0), 'tornado': ('own', 0), 'barbara': ('gear', 0)}
