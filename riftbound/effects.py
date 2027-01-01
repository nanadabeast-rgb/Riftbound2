"""Effets de toutes les cartes des huit decks. Une entrée par carte ; le texte officiel est dans data/cards.json."""
from .cards import CARDS, DI
from .engine import S, T, TRIG, ABIL, COND


# ---------------------------------------------------------------- filtres de cibles : f(g, it, objet, cibles)
def en(g, it, o, tg): return o.ctl != it.ctl
def fr(g, it, o, tg): return o.ctl == it.ctl
def bf(g, it, o, tg): return o.loc >= 2
def frbf(g, it, o, tg): return o.ctl == it.ctl and o.loc >= 2
def enhere(g, it, o, tg): return o.ctl != it.ctl and o.loc == g.here(it)
def enaway(g, it, o, tg): return o.ctl != it.ctl and o.loc != g.here(it)
def frother(g, it, o, tg): return o.ctl == it.ctl and o.uid != it.src
def equipf(g, it, o, tg): return o.ctl == it.ctl and o.d.equipment


def dom(n):
    b = 1 << DI[n]
    return lambda g, it, o, tg: o.ctl != it.ctl and o.d.dom & b


def not_first(cond):
    """Deuxième cible : différente de la première, et vérifiant cond."""
    return lambda g, it, o, tg: o.uid not in tg[-2] and cond(g, it, o, tg)


U = S('u'); UB = S('u', bf); UF = S('u', fr); UE = S('u', en); D_ = S('d')


def spell(name, *slots, **kw):
    def dec(f):
        d = CARDS[name]
        d.slots = slots; d.run = f
        for k, v in kw.items():
            setattr(d, k, v)
        return f
    return dec


def trig(key, *slots, may=0, cost=None, modes=None, cond=None):
    def dec(f):
        TRIG[key] = T(f, slots, may, cost, modes)
        if cond:
            COND[key] = cond
        return f
    return dec


def on(name, **ev):
    d = CARDS[name]
    for k, v in ev.items():
        d.tr.setdefault(k, ())
        d.tr[k] += (v,) if isinstance(v, str) else tuple(v)


def one(g, it, k):
    t = g.T(it, k)
    return t[0] if t else None


# ================================================================== SORTS
@spell('Abandon', S('s'))
def _(g, it, b):
    c = one(g, it, b)
    if c:
        g.counter(c, 'hand')
    g.predict(it.ctl)


@spell('Against the Odds', S('u', frbf))
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.pump(o, 2 * len(g.units(o.loc, 1 - it.ctl)))


@spell("An Offer You Can't Refuse", S('g'))
def _(g, it, b):
    o = one(g, it, b)
    if o:
        p = o.ctl; g.kill([o]); g.token(p, 'Gold', p)


@spell('Arise!')
def _(g, it, b):
    n = sum(1 for o in g.objs.values() if o.ctl == it.ctl and o.d.equipment)
    l = [g.token(it.ctl, 'Sand Soldier', None, 0, it) for _ in range(n)]
    l = tuple(o.uid for o in l if o)
    if l:
        g.ev += 1; g.trig('arise2', it.ctl, it.d, 0, -1, l)


@spell('Back Off', U)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.stun(o)
    if it.frm == 'hand':
        g.draw(it.ctl)


@spell('Battle Preparations', U, show=lambda d, tok: d.typ == 'G')
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.pump(o, 2)
    if it.show:
        g.ready_runes(it.ctl, 2)


def sameloc(g, it, o, tg):
    return not tg[-1] or o.loc == g.objs[tg[-1][0]].loc


@spell('Bellows Breath', S('u', sameloc, 0, 3), repeat=(1, 1))
def _(g, it, b):
    # si des cibles ont bougé, on garde le plus grand groupe encore au même lieu (règle 355.11.b)
    os = [g.objs[u] for u in it.tg[b] if u in g.objs]
    os = [o for o in os if o.ctl == it.ctl or not (o.unt or o.d.nochoose)]
    if os:
        ls = [o.loc for o in os]; l = max(ls, key=ls.count)
        for o in os:
            if o.loc == l:
                g.deal(o, 1, it.ctl)


@spell('Blood Rush', U, repeat=(1, 0))
def _(g, it, b):
    o = one(g, it, b)
    if o:
        o.ta += 2; g.say(f'{o.d.name} gagne Assault 2.')


@spell('Brittle Steel', S('g'), flow=(4, 1, 0))
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.kill([o])


@spell('Call to Glory', U)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.pump(o, 3)


@spell('Charm', UE, D_)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.move([o], it.tg[b + 1][0], it.ctl)


@spell('Cleave', U)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        o.ta += 3; g.say(f'{o.d.name} gagne Assault 3.')


@spell('Cull the Weak')
def _(g, it, b):
    l = []
    for p in (g.tp, 1 - g.tp):
        us = [o.uid for o in g.units(ctl=p)]
        if us:
            l.append(g.objs[g.ask(p, 'cull', us, it)])
    g.kill(l)


@spell('Deathgrip', UF, S('u', not_first(fr)))
def _(g, it, b):
    o = one(g, it, b)
    if o:
        t = one(g, it, b + 1); m = g.mt(o); sm = o.smite
        g.kill([o])
        if t and not sm:
            g.pump(t, max(0, m))
    g.draw(it.ctl)


def chosen(g, c, typ):
    """Permanents (types donnés) choisis par un élément de la chaîne."""
    out = []
    for s, t in zip(g.tslots(c), c.tg):
        if s.k in 'ugo':
            out += [g.objs[u] for u in t if u in g.objs and g.objs[u].d.typ in typ]
    return out


def focusf(g, it, o, tg):
    if o.ctl != it.ctl:
        return False
    b = 1 << DI['Fury']
    if o.role and any(x.loc == o.loc and x.ctl != o.ctl and x.role and x.d.dom & b for x in g.units()):
        return True
    return any(c.fin and c.kind == 'card' and c.ctl != it.ctl and c.d.dom & b and o in chosen(g, c, 'U')
               for c in g.chain)


@spell('Decree of Focus', S('u', focusf))
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.pump(o, 4)


@spell('Decree of Insight', S('u', dom('Body')), nodeflect=1)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.pump(o, -5)


@spell('Decree of Rage', S('u', dom('Calm')), nocounter=1)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.deal(o, 4, it.ctl)


def reveal_hand(g, p):
    for i in g.hand[p]:
        g.kn[i] = 3
    g.say(f"{g.nm(p)} révèle sa main : {', '.join(g.cdef[i].name for i in g.hand[p]) or 'vide'}.")


def snatch(g, it, ok):
    """L'adversaire révèle sa main ; le joueur choisit une carte vérifiant ok et la retire de la main."""
    q = 1 - it.ctl
    reveal_hand(g, q)
    l = [i for i in g.uniq(g.hand[q]) if ok(g.cdef[i])]
    if not l:
        return None
    i = g.ask(it.ctl, 'snatch', l, it)
    g.hand[q].remove(i); g.say(f'{g.nm(it.ctl)} choisit {g.cdef[i].name}.')
    return i


@spell('Decree of Strength')
def _(g, it, b):
    i = snatch(g, it, lambda d: d.dom >> DI['Mind'] & 1)
    if i is not None:
        g.recycle([i])


@spell('Decree of Unity', S('o', dom('Chaos')))
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.kill([o])


@spell('Defy', S('s', lambda g, it, c, tg: c.d.E <= 4 and c.d.P <= 1))
def _(g, it, b):
    c = one(g, it, b)
    if c:
        g.counter(c)


@spell('Hard Bargain', S('s'), repeat=(2, 0))
def _(g, it, b):
    c = one(g, it, b)
    if c:
        q = c.ctl
        if g.payable(q, 2, 0, 0, 0) and g.yes(q, 'rancon', c):
            g.pay(q, 2, 0, 0, 0); g.say(f'{g.nm(q)} paie 2 énergies pour garder {c.d.name}.')
        else:
            g.counter(c)


@spell('Discipline', U)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.pump(o, 2)
    g.draw(it.ctl)


@spell('Dredge Up', flow=(2, 0, 0))
def _(g, it, b):
    g.draw(it.ctl)


@spell('En Garde', UF)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.pump(o, 1)
        if g.alone(o):
            g.pump(o, 1)


@spell('Falling Star', U, U)
def _(g, it, b):
    for k in (b, b + 1):
        o = one(g, it, k)
        if o:
            g.deal(o, 3, it.ctl)


@spell('Flash', S('u', frbf, 0, 2))
def _(g, it, b):
    g.move(g.T(it, b), it.ctl, it.ctl)


@spell('Get Excited!', UB)
def _(g, it, b):
    i = g.discard(it.ctl, it); o = one(g, it, b)
    if o and i is not None:
        g.deal(o, g.cdef[i].E, it.ctl)


@spell('Guards!')
def _(g, it, b):
    o = g.token(it.ctl, 'Sand Soldier', None, 0, it)
    if o:
        g.ev += 1; g.trig('guards2', it.ctl, it.d, 0, -1, o.uid)


@spell('Gust', S('u', lambda g, it, o, tg: o.loc >= 2 and g.mt(o) <= 3))
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.bounce(o)


@spell('Hextech Ray', UB)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.deal(o, 3, it.ctl)


@spell('Hidden Blade', UB)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        p = o.ctl; sm = o.smite
        g.kill([o])
        if not sm:
            g.draw(p, 2)


@spell('Hush', S('s', lambda g, it, c, tg: c.d.P >= 2))
def _(g, it, b):
    c = one(g, it, b)
    if c:
        g.counter(c)


@spell('Imperial Decree')
def _(g, it, b):
    g.decree = it.ctl


@spell('Lightning Rush', flow=(2, 0, 1))
def _(g, it, b):
    p = it.ctl; c = g.look(p, 3)
    if not c:
        return
    i = g.ask(p, 'pick', c + [None], it)
    if i is not None:
        g.to_hand(i); g.say(f'{g.nm(p)} prend [{g.cdef[i].name}].')
    for j in c:
        if j != i:
            g.to_trash(j); g.say(f'{g.cdef[j].name} va à la défausse.')


@spell('Moonfall', S('l', lambda g, it, l, tg: g.has(l, it.ctl)),
       S('u', lambda g, it, o, tg: o.ctl != it.ctl and o.loc != tg[-2][0], 0))
def _(g, it, b):
    l = it.tg[b][0]
    if not g.has(l, it.ctl):
        return
    o = one(g, it, b + 1)
    if o:
        g.move([o], l, it.ctl)
    for o in g.units(l, 1 - it.ctl):
        g.pump(o, -2)


@spell('Not So Fast', S('a', lambda g, it, c, tg: c.ctl != it.ctl and
                        any(o.ctl == it.ctl for o in chosen(g, c, 'UG'))))
def _(g, it, b):
    c = one(g, it, b)
    if c:
        g.counter(c)


@spell('Punch First', U)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.pump(o, 5)


@spell('Rampage', UF, UE, optcost=(0, 1))
def _(g, it, b):
    o = one(g, it, b); t = one(g, it, b + 1)
    if o and it.opt:
        g.pump(o, 2)
    if o and t:
        x = max(0, g.mt(o)); y = max(0, g.mt(t))
        g.deal(t, x, it.ctl); g.deal(o, y, t.ctl)


@spell('Rebuke', UB)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.bounce(o)


def repulsef(g, it, c, tg):
    if c.ctl == it.ctl:
        return False
    l = {o.uid for o in chosen(g, c, 'U') if o.ctl == it.ctl}
    return bool(tg[-2]) and l == {tg[-2][0]}


@spell('Repulse', S('u', frbf), S('a', repulsef))
def _(g, it, b):
    c = one(g, it, b + 1)
    if one(g, it, b) and c:
        g.counter(c)


@spell('Retreat', UF)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        p = o.own; g.bounce(o); g.channel(p, 1, 1)


@spell('Ride the Wind', UF, D_)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.move([o], it.tg[b + 1][0], it.ctl); o.ex = 0


@spell('Riposte', UF, S('s'))
def _(g, it, b):
    c = one(g, it, b + 1)
    if c:
        o = one(g, it, b); g.counter(c)
        if o:
            g.pump(o, c.d.E)


@spell('Sabotage')
def _(g, it, b):
    i = snatch(g, it, lambda d: d.typ != 'U')
    if i is not None:
        g.recycle([i])


@spell('Sacrifice')
def _(g, it, b):
    g.draw(it.ctl, 2); g.channel(it.ctl, 1, 1)


@spell('Salvage', S('g', None, 0))
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.kill([o])
    g.draw(it.ctl)


@spell('Sky Splitter', UB)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.deal(o, 5, it.ctl)


@spell('Smite', UB)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        o.smite = 1; g.deal(o, 3, it.ctl)


@spell('Smoke Screen', U)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.pump(o, -4, 1)


@spell('Star-Crossed', UF, UE)
def _(g, it, b):
    for o in (one(g, it, b), one(g, it, b + 1)):
        if o:
            g.bounce(o)


@spell("Emperor's Divide", S('u', lambda g, it, o, tg: frbf(g, it, o, tg) and sameloc(g, it, o, tg), 0, 30))
def _(g, it, b):
    os = [o for o in g.T(it, b) if o.loc >= 2]
    if os:
        g.move(os, it.ctl, it.ctl)


@spell('Life from Stone')
def _(g, it, b):
    g.draw(it.ctl); g.channel(it.ctl, 1, 1)


@spell('Stupefy', U)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.pump(o, -1, 1)
    g.draw(it.ctl)


@spell('Switcheroo', UB, S('u', not_first(lambda g, it, o, tg: o.loc == g.objs[tg[-2][0]].loc
                                          if tg[-2] and tg[-2][0] in g.objs else False)))
def _(g, it, b):
    o = one(g, it, b); t = one(g, it, b + 1)
    if o and t:
        x = g.mt(o) - g.mt(t)
        o.tm -= x; t.tm += x
        g.say(f'Échange : {o.d.name} ({g.mt(o)}), {t.d.name} ({g.mt(t)}).')


@spell('Temporal Breach', U)
def _(g, it, b):
    o = one(g, it, b)
    if o:
        l = o.loc; p = o.own; i = o.id
        g.banish(o)
        if i >= 0:
            g.ban[p].remove(i); g.qplay(p, i, 'ban', 2, l)


@spell('The Harrowing', S('t', lambda g, it, i, tg: g.cdef[i].typ == 'U'))
def _(g, it, b):
    i = one(g, it, b)
    if i is not None:
        g.trash[it.ctl].remove(i); g.qplay(it.ctl, i, 'trash', 1)


@spell('Time Warp')
def _(g, it, b):
    g.extra.append(it.ctl); it.after = 'ban'


@spell('Twilight Shroud', UF, flow=(2, 0, 0))
def _(g, it, b):
    o = one(g, it, b)
    if o:
        g.pump(o, 1); o.unt = 1


@spell('Unchecked Power')
def _(g, it, b):
    g.ev += 1
    for o in g.units(ctl=it.ctl):
        g.exhaust(o)
    for o in g.units():
        if o.loc >= 2:
            g.deal(o, 12, it.ctl)


@spell('Up from the Deep', flow=(3, 0, 0))
def _(g, it, b):
    for _ in range(2):
        g.token(it.ctl, 'Tentacle', None, 0, it)


# ================================================================== RÉFLEXIFS ET DIVERS
@trig('arise2', S('u', lambda g, it, o, tg: o.uid in it.x, 0, 2))
def _(g, it):
    for o in g.T(it, 0):
        o.ex = 0


@trig('guards2', cost=(0, 1, 0))
def _(g, it):
    if it.x in g.objs:
        g.objs[it.x].ex = 0


@trig('decree')
def _(g, it):
    if it.src in g.objs:
        g.kill([g.objs[it.src]])


TRIG['temporary'] = TRIG['deploykill'] = TRIG['decree']


@trig('draw1')
def _(g, it):
    g.draw(it.ctl)


@trig('gold1')
def _(g, it):
    g.token(it.ctl, 'Gold', it.ctl)


def src(g, it):
    return g.objs.get(it.src)


# ================================================================== UNITÉS
@trig('akshan', S('g', en), cond=lambda g, o, x: x and x[0])
def _(g, it):
    e = one(g, it, 0); a = src(g, it)
    if e and a:
        g.detach(e); e.ctl = it.ctl; e.steal = a.uid; e.loc = it.ctl
        g.say(f'{g.nm(it.ctl)} prend le contrôle de {e.d.name}.')
        if e.d.equipment:
            g.attach(e, a)


@trig('ashe')
def _(g, it):
    i = snatch(g, it, lambda d: True)
    if i is not None:
        g.ban[g.own[i]].append(i); g.ashe.append((1 - it.ctl, i, it.ctl))


@trig('ashe2')
def _(g, it):
    p = g.own[it.x]
    if it.x in g.ban[p]:
        g.ban[p].remove(it.x); g.to_hand(it.x)


@trig('heron')
def _(g, it):
    g.disc[it.ctl] += 1; g.say(f'La prochaine carte de {g.nm(it.ctl)} coûte moins cher.')


@trig('azir', S('u', lambda g, it, o, tg: o.ctl == it.ctl and o.d.token and o.loc != g.here(it), 0, 20))
def _(g, it):
    l = g.here(it)
    if l >= 0:
        g.move(g.T(it, 0), l, it.ctl)


@trig('bedevil', S('l'), S('u', lambda g, it, o, tg: o.ctl != it.ctl and o.loc == tg[-2][0], 0))
def _(g, it):
    o = one(g, it, 1)
    if o and len(g.units(it.tg[0][0])) >= 4:
        g.bounce(o)


@trig('tracker', S('u', None, 0, 2))
def _(g, it):
    for o in g.T(it, 0):
        g.deal(o, 1, it.ctl)


@trig('bird')
def _(g, it):
    g.token(it.ctl, 'Bird', it.ctl)


@trig('diana', cost=(1, 0, 0))
def _(g, it):
    p = it.ctl
    g.predict(p, 1, it)
    if g.deck[p]:
        i = g.deck[p].pop(); g.revealed(p, i)
        g.say(f'{g.nm(p)} révèle {g.cdef[i].name}.')
        if g.cdef[i].typ == 'S':
            g.to_hand(i)
        else:
            g.deck[p].append(i)


def elderf(l):
    return lambda g, it, o, tg: o.ctl != it.ctl and (o.loc == l if l >= 2 else o.loc < 2)


@trig('elder', S('u', elderf(0), 0), S('u', elderf(2), 0), S('u', elderf(3), 0), S('u', elderf(4), 0))
def _(g, it):
    for o in [one(g, it, k) for k in range(4)]:
        if o:
            g.deal(o, 1, it.ctl)


@trig('evelynn', S('u', enaway, free=1), may=1, cond=lambda g, o, x: x and x[2] == 'fd' and g.tp == o.ctl)
def _(g, it):
    o = one(g, it, 0); l = g.here(it)
    if o and l >= 0:
        g.move([o], l, it.ctl)


@trig('ezreal')
def _(g, it):
    g.discard(it.ctl, it); g.draw(it.ctl, 2)


@trig('recruithere')
def _(g, it):
    l = g.here(it)
    if l >= 0:
        g.token(it.ctl, 'Recruit', l)


@trig('forerunner')
def _(g, it):
    for _ in range(2):
        g.token(it.ctl, 'Mech', it.ctl)


@trig('mate', S('u', lambda g, it, o, tg: o.uid != it.src))
def _(g, it):
    o = one(g, it, 0)
    if o:
        o.ex = 0; g.say(f'{o.d.name} est redressé.')


@trig('fizz', S('t', lambda g, it, i, tg: g.cdef[i].typ == 'S' and g.cdef[i].E <= 3), may=1)
def _(g, it):
    i = one(g, it, 0)
    if i is not None:
        g.trash[it.ctl].remove(i); g.qplay(it.ctl, i, 'trash', 1, after='rec')


@trig('hwei')
def _(g, it):
    p = it.ctl
    g.draw(p); i = g.discard(p, it)
    if i is None:
        return
    t = g.cdef[i].typ; o = src(g, it)
    if t == 'S':
        g.draw(p)
    elif t == 'G':
        g.ready_runes(p, 2)
    elif o:
        g.pump(o, 3)


@trig('illaoi')
def _(g, it):
    g.token(it.ctl, 'Tentacle')


@trig('janna', S('u', enhere, 0))
def _(g, it):
    l = g.here(it)
    if l < 0:
        return
    for o in g.units(l, it.ctl):
        o.dmg = o.dby = 0
    o = one(g, it, 0)
    if o:
        g.move([o], o.ctl, it.ctl)


@trig('kennen', U, cost=(2, 0, 0))
def _(g, it):
    o = one(g, it, 0)
    if o:
        g.stun(o)


@trig('khazix', cond=lambda g, o, x: len(g.units(o.loc, 1 - o.ctl)) == 1)
def _(g, it):
    o = src(g, it)
    if o:
        g.pump(o, 2)
    g.xp[it.ctl] += 2


@trig('marauder', UB)
def _(g, it):
    o = one(g, it, 0)
    if o:
        g.move([o], o.ctl, it.ctl)


@trig('marai', S('u', enhere), cond=lambda g, o, x: o.loc >= 2)
def _(g, it):
    o = one(g, it, 0)
    if o:
        g.deal(o, 2, it.ctl)


@trig('morde', S('o'), cost='disc')
def _(g, it):
    o = one(g, it, 0)
    if o:
        g.kill([o])


@trig('guidebot', may=1)
def _(g, it):
    o = src(g, it)
    if o:
        o.base = it.x; g.say(f'Piltovan Guidebot devient {g.mt(o)}.')


@trig('rookie', S('u', frother))
def _(g, it):
    o = one(g, it, 0)
    if o:
        g.dobuff(o)


@trig('poppy', cond=lambda g, o, x: g.pts[1 - o.ctl] >= 5)
def _(g, it):
    o = src(g, it)
    if o:
        o.ex = 0
    g.xp[it.ctl] += 3


@trig('pyke', cond=lambda g, o, x: x and x[0])
def _(g, it):
    o = src(g, it)
    if o:
        o.ex = 0; g.pump(o, 2)


def innov_modes(g, it):
    return [0, 1] if g.payable(it.ctl, 0, 1, it.d.dom, 0) else [0]


@trig('innovator', modes=innov_modes, cost=None)
def _(g, it):
    if it.x[1]:
        g.draw(it.ctl)
    else:
        g.token(it.ctl, 'Gold', it.ctl)


def vues(g, p, c, i=None):
    """Récit seulement : cartes regardées puis recyclées (vues par le joueur p seul)."""
    if g.log is not None:
        r = [g.cdef[j].name for j in c if j != i]
        g.say(f"{g.nm(p)} regarde {len(c)} carte(s)" + (' et ne prend rien' if i is None else '') + f" ; recycle : {', '.join(r) or 'rien'}.")


def pick_reveal(g, it, n, ok):
    """Regarde n cartes, peut en révéler une vérifiant ok et la piocher ; recycle le reste."""
    p = it.ctl; c = g.look(p, n)
    l = [i for i in c if ok(g.cdef[i])]
    i = g.ask(p, 'pick', l + [None], it)
    if i is not None:
        g.revealed(p, i); g.to_hand(i); g.say(f'{g.nm(p)} révèle et prend {g.cdef[i].name}.')
    vues(g, p, c, i)
    g.recycle([j for j in c if j != i])


@trig('heraldmove')
def _(g, it):
    pick_reveal(g, it, 3, lambda d: d.typ == 'U')


@trig('heralddie')
def _(g, it):
    p = it.ctl; l = []
    for i in g.uniq(g.hand[p]):
        if g.cdef[i].typ == 'U':
            x = g.mk0(p, i, 'hand', 1); x.eff = 1; x.floc = p
            if g.playable(x):
                l.append(i)
    i = g.ask(p, 'pick', l + [None], it)
    if i is not None:
        g.hand[p].remove(i); g.qplay(p, i, 'hand', 1, p)


@trig('soulgorger', S('t', lambda g, it, i, tg: g.cdef[i].typ == 'U'), may=1)
def _(g, it):
    i = one(g, it, 0)
    if i is not None:
        g.trash[it.ctl].remove(i); g.qplay(it.ctl, i, 'trash', 1)


@trig('goatherd', S('g', lambda g, it, o, tg: o.d.E <= 4), may=1)
def _(g, it):
    o = one(g, it, 0)
    if o:
        g.kill([o])


@trig('empyrean', cond=lambda g, o, x: x and x[1] is not None)
def _(g, it):
    if it.x[1]:
        g.predict(it.ctl, it.x[1], it)
    g.draw(it.ctl, 2)


@trig('watcher')
def _(g, it):
    for o in g.units(ctl=1 - it.ctl):
        g.pump(o, -3, 1)


@trig('tide', S('u', lambda g, it, o, tg: o.ctl == it.ctl and o.loc != g.here(it) and o.uid != it.src, free=1), may=1)
def _(g, it):
    o = one(g, it, 0); m = src(g, it)
    if o and m:
        a, b = o.loc, m.loc
        g.move([m], a, it.ctl); g.move([o], b, it.ctl)


@trig('merchant')
def _(g, it):
    g.discard(it.ctl, it); g.draw(it.ctl)


@trig('captain')
def _(g, it):
    pick_reveal(g, it, 4, lambda d: d.typ in 'UG' and d.E <= 3 and d.P <= 1)


@trig('undertitan')
def _(g, it):
    for o in g.units(ctl=it.ctl):
        if o.uid != it.src:
            g.pump(o, 2)


@trig('vex')
def _(g, it):
    o = g.objs.get(it.x)
    if o:
        g.stun(o); o.nomove = o.ctl


@trig('vi', S('u', enhere))
def _(g, it):
    o = one(g, it, 0)
    if o:
        g.stun(o)


@trig('weapon', S('g', equipf), may=1)
def _(g, it):
    e = one(g, it, 0); o = src(g, it)
    if e and o and e.att != o.uid:
        if e.d.name == "Shepherd's Heirloom":     # coût non réductible par [A]
            if g.xp[it.ctl] < 1:
                return
            g.xp[it.ctl] -= 1
        g.attach(e, o)


COND['gutter'] = lambda g, o, x: x and x[1] is not None


# ================================================================== ÉQUIPEMENTS ET OBJETS
@trig('quick', UF)
def _(g, it):
    o = one(g, it, 0); e = src(g, it)
    if o and e:
        g.attach(e, o)


@trig('eye')
def _(g, it):
    l = g.here(it)
    if l >= 0:
        g.token(it.ctl, 'Recruit', l)


@trig('poster', cost=(1, 0, 0))
def _(g, it):
    g.token(it.ctl, 'Recruit', it.ctl)


@trig('blind', S('u', enaway), may=1)
def _(g, it):
    o = one(g, it, 0); l = g.here(it)
    if o and l >= 0:
        g.move([o], l, it.ctl)


@trig('armory', UF)
def _(g, it):
    o = one(g, it, 0)
    if o:
        g.dobuff(o)


@trig('portal', S('u', lambda g, it, o, tg: o.loc == g.here(it)), cost=(0, 1, 0))
def _(g, it):
    o = one(g, it, 0)
    if o:
        o.ex = 0


@trig('crab')
def _(g, it):
    p = it.ctl; q = 1 - p
    for i in g.hand[q]:
        g.kn[i] = 3
    for l in g.bfl():
        if g.bf[l].fd and g.bf[l].fd[1] == q:
            g.kn[g.bf[l].fd[0]] |= 1 << p
    g.say(f"{g.nm(q)} montre sa main : {', '.join(g.cdef[i].name for i in g.hand[q]) or 'vide'}."); g.xp[p] += 1


def renforcable(g, it, o, tg):
    """Parmi nos cartes, seules Steel Paws, Kharox, Tail-Cloaked Matriarch et Kayle changent quand elles sont renforcées."""
    return o.loc == g.here(it) and (o.d.name in ('Steel Paws', 'Kharox', 'Tail-Cloaked Matriarch') and not o.emp or o.d.name == 'Kayle, Justified' and o.emp < 3)


@trig('tornado', S('o', renforcable), may=1, cond=lambda g, o, x: x and x[2] == 'fd')
def _(g, it):
    o = one(g, it, 0)
    if o:
        o.emp += 1; o.tor = 1; g.say(f"{o.d.name} est renforcé jusqu'à la fin du tour ({g.mt(o)})."); g.ev += 1; g.fire(o, 'emp')


@trig('barbara', S('g', en), cond=lambda g, o, x: sum(g.rdy[o.ctl]) + sum(g.exh[o.ctl]) >= 7)
def _(g, it):
    o = one(g, it, 0)
    if o:
        g.kill([o])                           # aucun équipement de nos listes ne peut être renforcé


@trig('peak', may=1)
def _(g, it):
    g.channel(it.ctl, 1, 1)


@trig('xp1')
def _(g, it):
    g.xp[it.ctl] += 1


@trig('fountain')
def _(g, it):
    g.token(it.ctl, 'Sprite', it.ctl, 1)


@trig('goodstuff')
def _(g, it):
    g.discard(it.ctl, it); g.draw(it.ctl, 3)


@trig('faefolk')
def _(g, it):
    g.channel(it.ctl, 2, 1); g.draw(it.ctl)


@trig('riven')
def _(g, it):
    o = src(g, it)
    if o:
        g.pump(o, 1)


@trig('rakel')
def _(g, it):
    g.predict(it.ctl, 1, it)


@trig('returnself')
def _(g, it):
    o = src(g, it)
    if o:
        g.bounce(o)


# ================================================================== CHAMPS DE BATAILLE
@trig('rose')
def _(g, it):
    g.token(it.ctl, 'Recruit', it.ctl)


@trig('fortified', U)
def _(g, it):
    o = one(g, it, 0)
    if o:
        o.ts += 2; g.say(f'{o.d.name} gagne Shield 2 pour ce combat.')


@trig('fortress')
def _(g, it):
    for o in g.units(it.loc):
        g.deal(o, 1, it.ctl)


@trig('hall', cost=(1, 0, 0))
def _(g, it):
    g.lex[it.ctl] = 0


@trig('minefield')
def _(g, it):
    g.mill(it.ctl, 2)


@trig('hirana', cost='buff')
def _(g, it):
    g.draw(it.ctl)


@trig('ripper', cost=(1, 0, 0))
def _(g, it):
    g.channel(it.ctl, 1, 1)


@trig('monastery', may=1)
def _(g, it):
    g.discard(it.ctl, it); g.channel(it.ctl, 1, 1)


@trig('seat')
def _(g, it):
    g.draw(it.ctl, sum(1 for l in g.bfl() if l != it.loc and g.bf[l].ctl == it.ctl))


@trig('sunken', cost=(1, 0, 0))
def _(g, it):
    g.draw(it.ctl)


@trig('candle')
def _(g, it):
    g.predict(it.ctl, 2, it)


# ================================================================== LÉGENDES
@trig('vexleg', cost='leg')
def _(g, it):
    g.draw(it.ctl)


@trig('fioraleg', cost='leg')
def _(g, it):
    g.channel(it.ctl, 1, 1)


@trig('kennenleg')
def _(g, it):
    g.lemp[it.ctl] = 1


@trig('reksaileg', cost='leg')
def _(g, it):
    p = it.ctl; c = g.look(p, 2)
    for i in c:
        g.revealed(p, i)
    g.say(f"{g.nm(p)} révèle {', '.join(g.cdef[i].name for i in c)}.")
    l = []
    for i in c:
        x = g.mk0(p, i, 'ban'); x.eff = 1
        if g.playable(x):
            l.append(i)
    i = g.ask(p, 'pick', l + [None], it)
    if i is not None:
        g.qplay(p, i, 'ban')
    vues(g, p, c, i)
    g.recycle([j for j in c if j != i])


# ================================================================== CAPACITÉS ACTIVÉES
def abil(key, *slots, cost=None):
    def dec(f):
        ABIL[key] = T(f, slots, 0, cost)
        return f
    return dec


@abil('equip', UF, cost=(0, 1, 0))
def _(g, it):
    o = one(g, it, 0); e = src(g, it)
    if o and e:
        g.attach(e, o)


@abil('empower', cost=(3, 0, 0))
def _(g, it):
    o = src(g, it)
    if o and o.emp < 3:
        o.emp += 1; g.say(f'{o.d.name} est renforcé ({o.emp}/3).')


@abil('empower7', cost=(7, 0, 0))
def _(g, it):
    o = src(g, it)
    if o and not o.emp:
        o.emp = 1; g.say(f'{o.d.name} est renforcé ({g.mt(o)}).')


@abil('riven', U, cost='unite')
def _(g, it):
    o = one(g, it, 0)
    if o:
        o.ex = 0; g.say(f'{o.d.name} est redressé.')


@abil('kharox', cost=(6, 2, 0))
def _(g, it):
    o = src(g, it)
    if o and not o.emp:
        o.emp = 1; g.say('Kharox est renforcé.'); g.ev += 1; g.fire(o, 'emp')


@trig('matriarche', S('t', lambda g, it, i, tg: g.cdef[i].typ == 'U' and g.cdef[i].E <= 3 and g.cdef[i].P <= 1), may=1)
def _(g, it):
    i = one(g, it, 0); p = it.ctl
    if i is not None:
        g.trash[p].remove(i); x = g.qplay(p, i, 'trash', 2); x.floc = p


@trig('burn2')
def _(g, it):
    g.mill(it.ctl, 2)


@trig('fluxkennen', S('t', lambda g, it, i, tg: g.cdef[i].typ == 'S'))
def _(g, it):
    i = one(g, it, 0)
    if i is not None:
        g.fl.append(i); g.say(f'{g.cdef[i].name} gagne Flow ce tour, pour son coût.')


@trig('moine', U, cond=lambda g, o, x: x and x[0])
def _(g, it):
    p = it.ctl; c = g.uniq(g.trash[0] + g.trash[1]); o = one(g, it, 0)
    if c and o:
        i = g.ask(p, 'pick', c + [None], it)
        if i is not None:
            q = g.own[i]; g.trash[q].remove(i); g.ban[q].append(i); o.ta += 2
            g.say(f'{g.cdef[i].name} est banni de la défausse ; {o.d.name} gagne Assault 2.')


@trig('kharox')
def _(g, it):
    p = it.ctl; q = 1 - p; g.mill(q, 3)
    i = g.ask(p, 'pick', [i for i in g.uniq(g.trash[q]) if g.cdef[i].typ == 'U'] + [None], it)
    if i is not None:
        g.trash[q].remove(i); g.qplay(p, i, 'trash', 2)


@abil('matriarche', cost=(2, 1, 0))
def _(g, it):
    o = src(g, it)
    if o and not o.emp:
        o.emp = 1; g.say(f'{o.d.name} est renforcée.'); g.ev += 1; g.fire(o, 'emp')


@abil('azir', cost=(1, 0, 0))
def _(g, it):
    g.token(it.ctl, 'Sand Soldier', it.ctl)


@abil('kennen', U)
def _(g, it):
    o = one(g, it, 0)
    if o:
        o.ta += 2; g.say(f'{o.d.name} gagne Assault 2.')


@abil('forge', S('g', equipf), UF)
def _(g, it):
    e = one(g, it, 0); o = one(g, it, 1)
    if e and o:
        g.attach(e, o)


# ================================================================== RACCORDEMENT CARTES -> DÉCLENCHEURS
on('Akshan, Mischievous', play='akshan')
on('Ashe, Focused', play='ashe')
on('Azir, Sovereign', attack='azir')
on('Bedeviling Stranger', play='bedevil')
on('Bilgewater Tracker', play='tracker')
on('Carrion Dredger', die='bird')
on('Concert Poster', play='poster', conquer='poster')
on('Diana, Lunari', showdown='diana')
on('Elder Dragon', play='elder')
on('Evelynn, Entrancing', play='evelynn')
on('Ezreal, Prodigy', play='ezreal')
on('Faithful Manufactor', play='recruithere')
on('Ferrous Forerunner', die='forerunner')
on('First Mate', play='mate')
on('Fizz, Trickster', play='fizz')
on('Gutter Guardian', play='gutter')
on('Hunting Blind', play='blind')
on('Hunting Dog', die='bird')
on('Hwei, Brooding Painter', move='hwei')
on('Illaoi, Prophet of the Great Kraken', play='illaoi', score='illaoi')
on('Janna, Savior', play='janna')
on("Kai'Sa, Survivor", conquer='draw1')
on('Kennen, Keeper of Balance', play='kennen', attack='kennen')
on("Kha'Zix, Mutating Horror", attack='khazix', defend='khazix')
on('Gust Monk', play='moine')
on('Kennen, Storm of Shuriken', play='burn2', conquer='fluxkennen')
on('Tail-Cloaked Matriarch', emp='matriarche')
on('Kharox', emp='kharox')
on('Lecturing Yordle', play='draw1')
on('Maddened Marauder', play='marauder')
on('Mischievous Marai', play='marai')
on('Mordekaiser, Dominating', play='morde', attack='morde')
on('Pillaged Armory', play='armory', conquer='armory')
on('Pit Rookie', play='rookie')
on('Plundering Poro', conquer='gold1')
on('Poppy, Paragon', play='poppy')
on('Portable Portal', play='portal')
on('Pyke, Dockside Butcher', play='pyke')
on('Reckless Innovator', exhaust='innovator')
on('Rift Herald', move='heraldmove', die='heralddie')
on("Shepherd's Heirloom", play='xp1')
on('Scuttle Crab', play='draw1', die='crab')
on('Tomb-Raider Barbara', play='barbara')
on('Tornado Warrior', play='tornado')
on('Vilemaw', hold='draw1')
on('Soulgorger', play='soulgorger')
on('Sprite Fountain', play='fountain', die='fountain')
on('Stalwart Goatherd', play='goatherd')
on('The Empyrean', play='empyrean')
on('The Good Stuff', play='goodstuff', hold='returnself')
on('Tasty Faefolk', die='faefolk')
on('Thousand-Tailed Watcher', play='watcher')
on('Tideturner', play='tide')
on('Traveling Merchant', move='merchant')
on('Trifarian Captain', play='captain')
on('Undertitan', play='undertitan')
on('Vi, Peacekeeper', attack='vi')
on('Hall of Legends', conquer='hall')
on('Minefield', conquer='minefield')
on('Monastery of Hirana', conquer='hirana')
on('Ruined Monastery', conquer='monastery')
on('Seat of Power', conquer='seat')
on('Sunken Temple', conquer='sunken')
on('The Candlelit Sanctum', conquer='candle')
on('Zaun Warrens', conquer='merchant')

CARDS['Akshan, Mischievous'].optcost = (0, 2)
CARDS['Pyke, Dockside Butcher'].optcost = (0, 1)
CARDS['Gust Monk'].optcost = (1, 0)
CARDS['The Empyrean'].show = lambda d, tok: not tok
CARDS['Gutter Guardian'].show = lambda d, tok: d.hidden
CARDS['Baron Nashor'].nochoose = 1
CARDS['Draven, Showboat'].mf = lambda g, o: g.pts[o.ctl]
CARDS['Steel Paws'].mf = lambda g, o: 7 * (o.emp > 0)
CARDS['Kayle, Justified'].mf = lambda g, o: 2 * o.emp
CARDS['Kennen, Keeper of Balance'].mf = lambda g, o: 2 * any(
    x.loc == o.loc and x.ctl != o.ctl and x.stun for x in g.objs.values())
CARDS['Illaoi, Prophet of the Great Kraken'].mf = lambda g, o: sum(
    1 for x in g.objs.values() if x.ctl == o.ctl and x.d.token and x.d.typ == 'U')
