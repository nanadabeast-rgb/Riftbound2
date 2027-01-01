"""Moteur de règles Riftbound 1 contre 1 (Core Rules du 9 octobre 2026).

Le moteur ne décide jamais à la place d'un joueur : tout choix passe par ask().
L'état est entièrement contenu dans Game (clonable) ; aucune décision n'est cachée
dans la pile Python au début d'un step(), ce qui permet la sauvegarde et la recherche.
Lieux : 0 = base du joueur 0, 1 = base du joueur 1, 2 et 3 = champs de bataille, 4 = Baron Pit.
"""
import operator
from .cards import ROOT, CARDS, TOK, PIT, DECKS, DI, DOMS, FR, HIDDEN

VICTORY = 8
MAXTURN = 120


class Illegal(Exception):
    pass


class S:
    """Un emplacement de cible. k : u unité, g équipement/objet, o l'un ou l'autre, l champ de bataille,
    d destination de déplacement (de l'unité choisie juste avant), s sort sur la chaîne, a sort ou capacité,
    t carte de la défausse. f(g, it, objet, cibles déjà choisies)."""
    __slots__ = ('k', 'f', 'mn', 'mx', 'free')

    def __init__(s, k, f=None, mn=1, mx=1, free=0):
        s.k = k; s.f = f; s.mn = mn; s.mx = mx; s.free = free


class T:
    """Capacité déclenchée. cost : (E, puissance du domaine, puissance libre) ou 'leg' (épuiser la légende),
    'buff' (dépenser un buff), 'disc' (défausser 1)."""
    __slots__ = ('run', 'slots', 'may', 'cost', 'modes')

    def __init__(s, run, slots=(), may=0, cost=None, modes=None):
        s.run = run; s.slots = slots; s.may = may or cost is not None; s.cost = cost; s.modes = modes


ACTIVE = {'Steel Paws': 'empower7', 'Kharox': 'kharox', 'Riven, Deserter': 'riven',
          'Tail-Cloaked Matriarch': 'matriarche'}       # capacité activée de chaque unité

RENFORT = {'Kharox': (6, 2), 'Tail-Cloaked Matriarch': (2, 1)}      # coût d'Empower : énergie, puissance du domaine


class Obj:
    """Un permanent sur le plateau."""
    __slots__ = ('uid', 'id', 'd', 'own', 'ctl', 'loc', 'ex', 'dmg', 'dby', 'buff', 'stun', 'emp', 'att', 'eq',
                 'tm', 'ta', 'ts', 'base', 'role', 'trg', 'nomove', 'unt', 'smite', 'fresh', 'steal', 'mighty', 'once', 'tor')

    def __init__(s, uid, id, d, own, ctl, loc):
        s.uid = uid; s.id = id; s.d = d; s.own = own; s.ctl = ctl; s.loc = loc
        s.ex = 1; s.dmg = 0; s.dby = 0; s.buff = 0; s.stun = 0; s.emp = 0
        s.att = 0          # uid de l'unité portant cet équipement
        s.eq = ()          # uids des équipements portés
        s.tm = 0           # modificateur de Puissance de combat (Might) ce tour
        s.ta = 0           # Assault gagné ce tour
        s.ts = 0           # Shield gagné ce combat
        s.base = -1        # Might de base remplacée ce tour (Guidebot)
        s.role = 0         # 1 attaquant, 2 défenseur
        s.trg = 0          # attaque/défense déjà déclenchée pendant ce combat
        s.nomove = -1      # joueur qui ne peut pas déplacer cette unité ce tour
        s.unt = 0          # inciblable par l'adversaire ce tour
        s.smite = 0        # bannie si elle meurt ce tour
        s.fresh = 0        # équipement attaché ce tour (Brutalizer)
        s.steal = 0        # uid d'Akshan qui contrôle cet équipement
        s.mighty = 0
        s.once = 0
        s.tor = 0          # renforcée par Tornado Warrior : ne l'est plus à la fin du tour

    def copy(s):
        n = Obj.__new__(Obj)
        n.uid = s.uid; n.id = s.id; n.d = s.d; n.own = s.own; n.ctl = s.ctl; n.loc = s.loc
        n.ex = s.ex; n.dmg = s.dmg; n.dby = s.dby; n.buff = s.buff; n.stun = s.stun; n.emp = s.emp
        n.att = s.att; n.eq = s.eq; n.tm = s.tm; n.ta = s.ta; n.ts = s.ts; n.base = s.base; n.role = s.role
        n.trg = s.trg; n.nomove = s.nomove; n.unt = s.unt; n.smite = s.smite; n.fresh = s.fresh
        n.steal = s.steal; n.mighty = s.mighty; n.once = s.once; n.tor = s.tor
        return n


class BF:
    __slots__ = ('d', 'ctl', 'con', 'scored', 'fd', 'hc', 'rose')

    def __init__(s, d):
        s.d = d; s.ctl = -1; s.con = -1; s.scored = 0
        s.fd = None        # (id, joueur, tour où elle a été cachée)
        s.hc = 0           # Hunters' Circle : joueurs ayant déjà joué ici ce tour
        s.rose = 0         # Black Rose Sanctum : joueurs déjà servis ce tour

    def copy(s):
        n = BF.__new__(BF)
        n.d = s.d; n.ctl = s.ctl; n.con = s.con; n.scored = s.scored; n.fd = s.fd; n.hc = s.hc; n.rose = s.rose
        return n


class Item:
    """Un élément de la chaîne : carte, capacité déclenchée ou activée."""
    __slots__ = ('uid', 'kind', 'key', 'd', 'id', 'ctl', 'src', 'loc', 'hloc', 'frm', 'mode', 'eff', 'acc', 'opt',
                 'rep', 'show', 'tg', 'fin', 'x', 'after', 'nth', 'ev', 'floc')

    def __init__(s, uid, kind, key, d, id, ctl):
        s.uid = uid; s.kind = kind; s.key = key; s.d = d; s.id = id; s.ctl = ctl
        s.src = 0; s.loc = -1; s.hloc = -1; s.frm = 'hand'; s.mode = 0; s.eff = 0; s.acc = 0; s.opt = 0
        s.rep = 0; s.show = None; s.tg = []; s.fin = 0; s.x = None; s.after = None; s.nth = 0; s.ev = 0; s.floc = -1

    def copy(s):
        n = Item.__new__(Item)
        for a in Item.__slots__:
            setattr(n, a, getattr(s, a))
        n.tg = [list(t) for t in s.tg]
        return n


class SD:
    __slots__ = ('loc', 'combat', 'st', 'focus', 'passes', 'atk', 'recalled')

    def __init__(s, loc, atk):
        s.loc = loc; s.combat = 0; s.st = 'start'; s.focus = atk; s.passes = 0; s.atk = atk; s.recalled = 0

    def copy(s):
        n = SD(s.loc, s.atk); n.combat = s.combat; n.st = s.st; n.focus = s.focus; n.passes = s.passes
        n.recalled = s.recalled
        return n


TRIG = {}    # clé -> T            (rempli par effects.py)
COND = {}    # clé -> condition vérifiée au moment du déclenchement
ABIL = {}    # clé -> T            (capacités activées)

COPY2 = ('hand', 'deck', 'trash', 'ban', 'rdeck', 'rdy', 'exh')
COPY1 = ('champ', 'pts', 'xp', 'pen', 'lex', 'lemp', 'tcount', 'np', 'eqp', 'died', 'disc', 'nbaron', 'nelder',
         'nrek', 'nez', 'fl', 'extra', 'ashe', 'cdef', 'kn', 'newtr')
COPY0 = ('own', 'leg', 'over', 'winner', 'turn', 'tp', 'first', 'ph', 'prio', 'passes', 'chst', 'nuid', 'ev', 'rs',
         'decree', 'flags', 'names', 'endreason', 'mull', 'soi', 'plan')


class Game:
    def __init__(self):
        self.soi = 1; self.plan = 0; self.agents = None; self.log = None; self.choices = None; self.script = None; self.keep = False
        self.safe = None; self.since = []; self.stop = None

    # ------------------------------------------------------------------ création
    @staticmethod
    def new(decks, seed, first=None, bfs=None, agents=None, log=None):
        """decks : deux dict {legend, champion, runes, battlefields, main}. bfs : noms des champs de bataille
        (sinon tirés au hasard, règle du match en une manche)."""
        g = Game()
        g.agents = agents; g.log = log; g.choices = []
        g.rs = (seed * 2654435761 + 88172645463325252) & 0xFFFFFFFFFFFFFFFF or 1
        for _ in range(5):
            g.rnd(7)
        g.names = [DECKS_NAME(d) for d in decks]
        g.nuid = 100000; g.ev = 0
        g.cdef = []; g.own = []; g.hand = [[], []]; g.deck = [[], []]; g.trash = [[], []]; g.ban = [[], []]
        g.rdeck = [[], []]; g.rdy = [[0] * 6, [0] * 6]; g.exh = [[0] * 6, [0] * 6]
        g.champ = [-1, -1]
        # identifiants tirés au hasard : un identifiant ne révèle rien de la carte
        cards = []
        for p in (0, 1):
            cards += [(p, CARDS[n]) for n, k in decks[p]['main'].items() for _ in range(k)]
            cards.append((p, CARDS[decks[p]['champion']], 1))
        g.shuffle(cards)
        for c in cards:
            i = len(g.cdef); g.cdef.append(c[1]); g.own.append(c[0])
            if len(c) == 3:
                g.champ[c[0]] = i
            else:
                g.deck[c[0]].append(i)
        g.kn = [0] * len(g.cdef)
        for p in (0, 1):
            g.kn[g.champ[p]] = 3
            g.rdeck[p] = [DI[n] for n, k in decks[p]['runes'].items() for _ in range(k)]
            g.shuffle(g.rdeck[p]); g.shuffle(g.deck[p])
        g.leg = [CARDS[d['legend']] for d in decks]
        g.lex = [0, 0]; g.lemp = [0, 0]
        g.pts = [0, 0]; g.xp = [0, 0]
        g.pen = [0, 0]                       # énergie flottante
        g.ppw = [[0] * 7, [0] * 7]           # puissance flottante par domaine, 6 = libre
        g.tcount = [0, 0]                    # tours joués par chaque joueur
        g.np = [0, 0]                        # cartes finalisées ce tour
        g.eqp = [0, 0]; g.died = [0, 0]; g.disc = [0, 0]
        g.nbaron = [0, 0]; g.nelder = [0, 0]; g.nrek = [0, 0]; g.nez = [0, 0]; g.fl = []
        g.objs = {}; g.chain = []; g.newtr = []; g.extra = []; g.ashe = []
        g.over = 0; g.winner = -1; g.endreason = ''
        g.turn = 0; g.ph = -1; g.prio = 0; g.passes = 0; g.chst = 0; g.decree = -1; g.flags = 0
        g.sd = None; g.mull = [0, 0]
        g.first = g.tp = g.rnd(2) if first is None else first
        if bfs is None:
            bfs = [d['battlefields'][g.rnd(len(d['battlefields']))] for d in decks]
        g.bf = [None, None, BF(CARDS[bfs[0]]), BF(CARDS[bfs[1]])]
        for p in (0, 1):
            for _ in range(4):
                g.take(p)
        return g

    def clone(self):
        n = Game()
        for a in COPY0:
            setattr(n, a, getattr(self, a))
        for a in COPY1:
            setattr(n, a, getattr(self, a)[:])
        for a in COPY2:
            x = getattr(self, a); setattr(n, a, [x[0][:], x[1][:]])
        n.ppw = [self.ppw[0][:], self.ppw[1][:]]
        n.objs = {u: o.copy() for u, o in self.objs.items()}
        n.bf = [b and b.copy() for b in self.bf]
        n.chain = [i.copy() for i in self.chain]
        n.newtr = [i.copy() for i in self.newtr]
        n.sd = self.sd and self.sd.copy()
        n.agents = self.agents
        return n

    # ------------------------------------------------------------------ information de chaque joueur
    def view(self, p):
        """Copie de la partie telle que le joueur p la voit : les cartes inconnues de lui sont masquées,
        l'ordre des pioches et des runes et le générateur de hasard sont effacés."""
        n = self.clone()
        n.agents = None; n.rs = 0
        n.cdef = [d if k >> p & 1 else HIDDEN for d, k in zip(self.cdef, self.kn)]
        n.rdeck = [sorted(self.rdeck[0]), sorted(self.rdeck[1])]
        return n

    def determinize(self, p, seed, kn=None):
        """Transforme cette copie en un monde possible du point de vue de p : tout ce qu'il ignore
        (main et carte cachée adverses, ordre des pioches) est redistribué au hasard."""
        self.rs = (seed * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF or 1
        self.rnd(2); self.rnd(2)
        kn = kn or self.kn
        for q in (0, 1):
            fd = [b.fd[0] for b in self.bf[2:] if b.fd and b.fd[1] == q and not kn[b.fd[0]] >> p & 1]
            ids = [i for i in self.hand[q] + self.deck[q] if not kn[i] >> p & 1]
            ds = sorted([self.cdef[i] for i in fd + ids], key=DNAME)   # l'ordre réel ne doit rien influencer
            self.shuffle(ds)
            for i in fd:                          # une carte cachée a forcément le mot-clé Hidden
                k = next(k for k, d in enumerate(ds) if d.hidden)
                self.cdef[i] = ds.pop(k)
            for i, d in zip(ids, ds):
                self.cdef[i] = d
            self.rdeck[q].sort(); self.shuffle(self.rdeck[q])

    # ------------------------------------------------------------------ hasard reproductible
    def rnd(self, n):
        x = self.rs
        x ^= (x << 13) & 0xFFFFFFFFFFFFFFFF; x ^= x >> 7; x ^= (x << 17) & 0xFFFFFFFFFFFFFFFF
        self.rs = x
        return (x >> 11) % n

    def shuffle(self, l):
        for i in range(len(l) - 1, 0, -1):
            j = self.rnd(i + 1); l[i], l[j] = l[j], l[i]

    # ------------------------------------------------------------------ choix
    def ask(self, p, kind, opts, it=None):
        n = len(opts)
        if n == 1:
            return opts[0]
        if self.script:
            i, m = self.script.pop(0)[:2]
            if i < 0:                 # choix secret de l'autre joueur : on le resimule
                i = self.agents[p](self, p, kind, opts, it)
            elif m != n:
                raise Illegal('replay')
        else:
            i = self.agents[p](self, p, kind, opts, it)
            if not 0 <= i < n:
                raise Illegal('choix hors limites')
        if self.choices is not None:
            self.choices.append((i, n))
        if self.keep:
            self.since.append((i, n, p, kind))
        return opts[i]

    def yes(self, p, kind, it=None):
        return self.ask(p, kind, (0, 1), it)

    def say(self, s):
        if self.log is not None:
            self.log.append(s)

    def nm(self, p):
        return self.names[p]

    def ln(self, loc):
        return 'base de ' + self.names[loc] if loc < 2 else self.bf[loc].d.name

    # ------------------------------------------------------------------ zones
    def shuffle_unknown(self, ids):
        """Mélange une liste d'identifiants en effaçant tout ce que les joueurs savaient."""
        ds = [self.cdef[i] for i in ids]
        self.shuffle(ds)
        for i, d in zip(ids, ds):
            self.cdef[i] = d; self.kn[i] = 0

    def burnout(self, p):
        t = self.trash[p]; self.trash[p] = []
        self.shuffle_unknown(t)
        self.deck[p] = t + self.deck[p]
        self.pts[1 - p] += 1
        self.say(f'{self.nm(p)} : pioche vide (Burn Out), {self.nm(1 - p)} gagne 1 point ({self.pts[1 - p]}).')
        if not t and self.pts[1 - p] >= VICTORY and self.pts[1 - p] > self.pts[p]:
            self.win(1 - p, 'pioche vide')

    def top(self, p):
        """Retire et renvoie la carte du dessus de la pioche (Burn Out si nécessaire)."""
        while not self.deck[p]:
            if self.over:
                return -1
            self.burnout(p)
        return self.deck[p].pop()

    def take(self, p):
        i = self.top(p)
        if i >= 0:
            self.kn[i] |= 1 << p; self.hand[p].append(i)
        return i

    def draw(self, p, n=1):
        for _ in range(n):
            i = self.take(p)
            if i >= 0:
                self.say(f'{self.nm(p)} pioche [{self.cdef[i].name}].')

    def to_trash(self, i):
        self.kn[i] = 3; self.trash[self.own[i]].append(i)

    def to_hand(self, i):
        self.kn[i] |= 1 << self.own[i]; self.hand[self.own[i]].append(i)

    def recycle(self, ids):
        """Remet des cartes sous la pioche de leur propriétaire (ordre aléatoire si plusieurs)."""
        ids = list(ids)
        if len(ids) > 1:
            self.shuffle(ids)
        for i in ids:
            self.deck[self.own[i]].insert(0, i)

    def discard(self, p, it=None):
        h = self.hand[p]
        if not h:
            return None
        i = self.ask(p, 'discard', self.uniq(h), it)
        h.remove(i); self.to_trash(i)
        self.say(f'{self.nm(p)} défausse {self.cdef[i].name}.')
        return i

    def uniq(self, ids):
        """Une seule option par carte identique."""
        if len(ids) < 2:
            return ids[:]
        seen = set(); out = []
        for i in ids:
            d = self.cdef[i]
            if d is HIDDEN or d.name not in seen:
                seen.add(d.name); out.append(i)
        return out

    def look(self, p, n):
        """Regarde les n cartes du dessus (sans Burn Out) et les retire provisoirement."""
        out = []
        while self.deck[p] and len(out) < n:
            i = self.deck[p].pop(); self.kn[i] |= 1 << p; out.append(i)
        return out

    def predict(self, p, n=1, it=None):
        c = self.look(p, n); keep = []; rec = []
        for i in c:
            (rec if self.ask(p, 'predict', (0, 1), ('id', i)) else keep).append(i)
        noms = ', '.join(self.cdef[i].name for i in rec) if self.log is not None else ''
        while keep:       # le premier choisi sera pioché en premier
            order = []
            while keep:
                i = self.ask(p, 'order', keep, None); keep = [k for k in keep if k != i]; order.append(i)
            self.deck[p] += order[::-1]
        self.recycle(rec)
        self.say(f'{self.nm(p)} regarde {len(c)} carte(s) ; recycle : {noms or "rien"}.')

    def mill(self, p, n):
        for _ in range(n):
            i = self.top(p)
            if i >= 0:
                self.to_trash(i); self.say(f'{self.nm(p)} met {self.cdef[i].name} de sa pioche à la défausse.')

    def revealed(self, p, i):
        """Une carte est révélée depuis la pioche."""
        self.kn[i] = 3
        if self.cdef[i].name == 'Undertitan':
            self.pen[p] += 2; self.say(f'{self.nm(p)} révèle Undertitan : +2 énergie.')

    def channel(self, p, n, ex=0):
        for _ in range(n):
            if self.rdeck[p]:
                r = self.rdeck[p].pop(); (self.exh if ex else self.rdy)[p][r] += 1
                self.say(f'{self.nm(p)} canalise une rune {FR[r]}' + (' épuisée.' if ex else '.'))

    def ready_runes(self, p, n):
        for _ in range(n):
            m = max(self.exh[p])
            if m:
                r = self.exh[p].index(m); self.exh[p][r] -= 1; self.rdy[p][r] += 1

    # ------------------------------------------------------------------ requêtes sur le plateau
    def units(self, loc=None, ctl=None):
        return [o for o in self.objs.values() if o.d.typ == 'U' and (loc is None or o.loc == loc)
                and (ctl is None or o.ctl == ctl)]

    def has(self, loc, p):
        for o in self.objs.values():
            if o.loc == loc and o.ctl == p and o.d.typ == 'U':
                return True
        return False

    def bfl(self):
        return range(2, len(self.bf))

    def isbf(self, loc, name):
        return loc >= 2 and self.bf[loc].d.name == name

    def eqs(self, o, name):
        for u in o.eq:
            e = self.objs[u]
            if e.d.name == name:
                return e
        return None

    def mt(self, o, noshield=0):
        """Might actuelle d'une unité."""
        d = o.d; p = o.ctl; loc = o.loc
        m = (d.M if o.base < 0 else o.base) + o.buff + o.tm
        if o.eq:
            for u in o.eq:
                e = self.objs[u]; m += e.d.mb
                if e.d.name == 'Brutalizer':
                    m += 2 * e.fresh
                elif e.d.name == 'Soul Sword':
                    m += self.xp[p] >= 3
                elif e.d.name == 'Hand Hammer':
                    m += 2 * (loc >= 2 and len([1 for x in self.objs.values()
                                              if x.loc == loc and x.ctl == p and x.d.typ == 'U']) == 2)
        if self.nbaron[p]:
            m += 2 * (self.nbaron[p] - (d.name == 'Baron Nashor'))
        if d.mf:
            m += d.mf(self, o)
        if loc >= 2:
            b = self.bf[loc].d.name
            if b == 'Trifarian War Camp':
                m += 1
            if o.role:
                if o.role == 1:
                    m += d.assault + o.ta
                else:
                    if b == 'Forbidding Waste' and self.alone(o):
                        m -= 2
                    if not noshield:
                        m += self.shield(o, m)
        return m

    def here(self, it):
        """Lieu actuel de la source (« ici »), ou -1 si elle a quitté le plateau."""
        o = self.objs.get(it.src)
        return o.loc if o is not None else -1

    def alone(self, o):
        for x in self.objs.values():
            if x.loc == o.loc and x.ctl == o.ctl and x is not o and x.d.typ == 'U':
                return False
        return True

    def shield(self, o, m=None):
        s = o.d.shield + o.ts
        if self.flags & 1:
            s += 2 * sum(1 for x in self.objs.values() if x.loc == o.loc and x.ctl == o.ctl
                         and x.d.name == 'Hunting Blind')
        if o.d.name == 'Fiora, Victorious' and (self.mt(o, 1) if m is None else m) >= 5:
            s += 1
        return s

    def ismighty(self, o):
        return self.mt(o) >= 5

    def defl(self, o):
        d = o.d
        if d.name == 'Kayle, Justified':
            return 3 if o.emp >= 3 else 0
        if d.name == 'Fiora, Victorious':
            return int(self.mt(o) >= 5)
        return d.deflect

    def gank(self, o):
        d = o.d
        if d.ganking or (o.eq and (self.eqs(o, 'Boots of Swiftness') or self.eqs(o, 'Blade of the Exile'))):
            return True
        if d.name == 'Kayle, Justified':
            return o.emp >= 3
        if d.name == 'Fiora, Victorious':
            return self.mt(o) >= 5
        return bool(self.flags & 2) and any(x.loc == o.loc and x.ctl == o.ctl and x.d.name == 'Portable Portal'
                                            for x in self.objs.values())

    def tank(self, o):
        return bool(o.d.tank or (o.eq and self.eqs(o, "Doran's Shield")))

    def lethal(self, o, by):
        """Dégâts encore nécessaires pour tuer o par une source contrôlée par le joueur `by`."""
        if by != o.ctl and self.nelder[by]:
            return 1
        return max(1, self.mt(o) - o.dmg)

    # ------------------------------------------------------------------ événements
    def trig(self, key, ctl, srcd, src=0, loc=-1, x=None, hloc=-1, id=-1):
        self.nuid += 1
        it = Item(self.nuid, 'trig', key, srcd, id, ctl)
        it.src = src; it.loc = loc; it.x = x; it.hloc = hloc; it.ev = self.ev
        self.newtr.append(it)

    def fire(self, o, when, x=None, hloc=-1):
        """Déclenche les capacités de o pour l'événement `when`."""
        for k in o.d.tr.get(when, ()):
            c = COND.get(k)
            if c and not c(self, o, x):
                continue
            if k == 'gutter':           # capacité qui ajoute une ressource : immédiate, hors chaîne
                self.ppw[o.ctl][6] += 1; self.say(f'{self.nm(o.ctl)} gagne 1 puissance libre.')
                continue
            self.trig(k, o.ctl, o.d, o.uid, o.loc, x, hloc)

    def enter(self, d, id, ctl, loc, ready=0, frm=None):
        self.nuid += 1
        o = Obj(self.nuid, id, d, ctl if d.token else self.own[id], ctl, loc)
        if d.typ == 'G' or ready:
            o.ex = 0
        if id >= 0:
            self.kn[id] = 3
        n = d.name
        if n == 'Baron Nashor':
            if len(self.bf) == 4:
                self.bf.append(BF(PIT)); o.loc = 4
                self.say('Le Baron Pit apparaît.')
            self.nbaron[ctl] += 1
        elif n == 'Elder Dragon':
            self.nelder[ctl] += 1
        elif n == "Rek'Sai, Breacher":
            self.nrek[ctl] += 1
        elif n == 'Ezreal, Prodigy':
            self.nez[ctl] += 1
        elif n == 'Hunting Blind':
            self.flags |= 1
        elif n == 'Portable Portal':
            self.flags |= 2
        elif n == 'Vilemaw':
            self.flags |= 4
        elif n == 'Riven, Deserter':
            self.flags |= 8
        elif n == 'Seal of Discord':
            self.flags |= 16
        self.objs[o.uid] = o
        if d.typ == 'U':
            o.mighty = d.M >= 5
            self.arrive(o)
        return o

    def arrive(self, o):
        if o.loc >= 2:
            b = self.bf[o.loc]
            if b.ctl != o.ctl and b.con < 0:
                b.con = o.ctl

    def leave(self, o):
        """Retire o du plateau (sans décider où va la carte)."""
        for u in o.eq:
            e = self.objs[u]; e.att = 0; e.loc = o.loc
        o.eq = ()
        del self.objs[o.uid]
        n = o.d.name; p = o.ctl
        if n == 'Baron Nashor':
            self.nbaron[p] -= 1
        elif n == 'Elder Dragon':
            self.nelder[p] -= 1
        elif n == "Rek'Sai, Breacher":
            self.nrek[p] -= 1
        elif n == 'Ezreal, Prodigy':
            self.nez[p] -= 1
        elif n == 'Akshan, Mischievous':
            for x in list(self.objs.values()):
                if x.steal == o.uid:
                    self.detach(x); x.steal = 0; x.ctl = x.own
        if o.att:
            self.detach(o)

    def detach(self, e):
        if e.att:
            h = self.objs[e.att]; h.eq = tuple(u for u in h.eq if u != e.uid); e.att = 0

    def attach(self, e, u):
        if e.att == u.uid:
            return
        self.detach(e)
        e.att = u.uid; u.eq += (e.uid,); e.loc = u.loc; e.fresh = 1
        self.say(f'{e.d.name} est attaché à {u.d.name} ({self.mt(u)}).')

    def kill(self, os):
        """Tue simultanément une liste de permanents."""
        self.ev += 1
        os = [o for o in os if o.uid in self.objs]
        for o in os:
            if o.smite:
                continue
            self.died[o.ctl] = 1
            self.fire(o, 'die')
            if o.d.typ == 'U':
                if o.loc >= 2 and self.bf[o.loc].d.name == 'Black Rose Sanctum' and not o.d.token \
                        and not self.bf[o.loc].rose >> o.ctl & 1:
                    self.bf[o.loc].rose |= 1 << o.ctl
                    self.trig('rose', o.ctl, self.bf[o.loc].d, 0, o.loc)
                for x in self.objs.values():
                    if x.d.name == 'Pyke, Returned' and x.ctl != o.ctl and x.loc >= 2 and not x.once:
                        x.once = 1; self.trig('gold1', x.ctl, x.d, x.uid, x.loc)
        for o in os:
            self.leave(o)
            if o.smite:
                self.say(f'{o.d.name} est banni au lieu de mourir.')
                if o.id >= 0:
                    self.ban[o.own].append(o.id)
            else:
                self.say(f'{o.d.name} ({self.nm(o.ctl)}) meurt.')
                if o.id >= 0:
                    self.to_trash(o.id)

    def bounce(self, o):
        self.ev += 1
        self.leave(o)
        self.say(f'{o.d.name} retourne en main.')
        if o.id >= 0:
            self.kn[o.id] = 3; self.to_hand(o.id)
        if o.d.typ == 'U' and self.isbf(o.loc, "Ripper's Bay"):
            self.trig('ripper', o.own, self.bf[o.loc].d, 0, o.loc)

    def banish(self, o):
        self.ev += 1
        self.leave(o)
        self.say(f'{o.d.name} est banni.')
        if o.id >= 0:
            self.ban[o.own].append(o.id)

    def deal(self, o, n, by):
        if n <= 0:
            return
        o.dmg += n; o.dby |= 1 << by
        self.say(f'{o.d.name} subit {n} dégâts ({o.dmg}/{self.mt(o)}).')
        if self.decree >= 0:
            self.ev += 1; self.trig('decree', self.decree, CARDS['Imperial Decree'], o.uid)

    def exhaust(self, o):
        if not o.ex:
            o.ex = 1; self.fire(o, 'exhaust')
            if self.flags & 8 and o.d.typ == 'U':
                for x in list(self.objs.values()):
                    if x.d.name == 'Riven, Deserter' and x.ctl == o.ctl and x is not o:
                        self.trig('riven', x.ctl, x.d, x.uid, x.loc)

    def stun(self, o):
        if not o.stun:
            o.stun = 1; self.say(f'{o.d.name} est étourdi.')

    def pump(self, o, n, mn=None):
        """+/- Might ce tour ; mn = minimum éventuel, figé au moment de l'application."""
        if mn is not None:
            m = self.mt(o); n = min(0, max(n, mn - m))
        o.tm += n
        self.say(f'{o.d.name} {n:+d} ({self.mt(o)}).')

    def dobuff(self, o):
        if not o.buff:
            o.buff = 1; self.say(f'{o.d.name} reçoit un buff ({self.mt(o)}).')

    def canmove(self, o, by=None):
        return o.nomove < 0 or o.nomove != (o.ctl if by is None else by)

    def move(self, os, dest, by=None):
        """Déplace des unités vers `dest` (base : la base de leur contrôleur)."""
        self.ev += 1
        done = []
        for o in os:
            if o.loc == dest or not self.canmove(o, by) or (dest < 2 and dest != o.ctl):
                continue
            o.loc = dest; done.append(o)
            for u in o.eq:
                self.objs[u].loc = dest
        if done:
            self.say(f"{', '.join(o.d.name for o in done)} → {self.ln(dest)}.")
        for o in done:
            self.arrive(o)
        for o in done:
            if o.d.name != 'Rift Herald' or dest >= 2:
                self.fire(o, 'move')
            if o.eq:
                for u in o.eq:
                    if self.objs[u].d.name == 'Eye of the Herald':
                        self.trig('eye', o.ctl, self.objs[u].d, o.uid, dest)
        return done

    def recall(self, o):
        o.loc = o.ctl; o.role = 0
        for u in o.eq:
            self.objs[u].loc = o.loc
        self.say(f'{o.d.name} est rappelé à la base.')

    def token(self, p, name, loc=None, ready=0, it=None):
        """Joue un jeton. loc=None : le joueur choisit sa base ou un champ de bataille qu'il contrôle."""
        d = TOK[name]
        if loc is None:
            if it is not None and it.hloc >= 0:
                loc = it.hloc
            else:
                loc = self.ask(p, 'tokloc', [p] + [l for l in self.bfl() if self.bf[l].ctl == p
                                                   and self.bf[l].d.name != 'Rockfall Path'], ('tok', name))
        if d.typ == 'G':
            o = self.enter(d, -1, p, loc, 1); o.ex = 0 if ready else 1
            self.say(f'{self.nm(p)} crée un jeton {name}.')
            return o
        if self.isbf(loc, 'Rockfall Path'):
            return None
        ready = ready or self.exile(p, loc)
        if not ready and self.nrek[p] and self.payable(p, 1, 0, 0, 1) and self.yes(p, 'accel', ('tok', name)):
            self.pay(p, 1, 0, 0, 1); ready = 1
        o = self.enter(d, -1, p, loc, ready)
        self.say(f'{self.nm(p)} crée un jeton {name} ({self.ln(loc)}).')
        self.unit_played(o, None)
        return o

    def exile(self, p, loc):
        """Légende de Riven : mes unités jouées sur un champ que je contrôle arrivent prêtes."""
        return int(loc >= 2 and self.leg[p].name == 'The Exile' and self.bf[loc].ctl == p)

    def rakel(self, o):
        """Rakelstake : la première unité ou le premier objet joué ici par chaque joueur, à chaque tour."""
        if o.loc >= 2 and self.bf[o.loc].d.name == 'Rakelstake' and not self.bf[o.loc].hc >> 2 + o.ctl & 1:
            self.bf[o.loc].hc |= 4 << o.ctl
            self.trig('rakel', o.ctl, self.bf[o.loc].d, 0, o.loc)

    def unit_played(self, o, it):
        self.ev += 1
        self.rakel(o)
        x = None
        if it is not None:
            x = (it.opt, None if it.show is None else it.show[0], it.frm)
        self.fire(o, 'play', x, it.hloc if it is not None else -1)
        if o.d.weapon or (o.d.name == 'Sand Soldier' and self.leg[o.ctl].name == 'Emperor of the Sands'):
            self.trig('weapon', o.ctl, o.d, o.uid, o.loc)
        for v in self.objs.values():
            if v.d.name == 'Vex, Apathetic' and v.ctl != o.ctl and v.loc >= 2:
                self.trig('vex', v.ctl, v.d, v.uid, v.loc, o.uid)

    def card_played(self, it, o=None):
        """Déclencheurs « quand vous jouez une carte », à la résolution."""
        p = it.ctl
        if o is None:
            self.ev += 1
        if it.frm != 'hand' and self.leg[p].name == 'Heart of the Tempest':
            self.trig('kennenleg', p, self.leg[p])
        for v in list(self.objs.values()):
            if v.ctl != p:
                continue
            n = v.d.name
            if n == 'Astral Heron' and it.nth == 1 and v.loc >= 2:
                self.trig('heron', p, v.d, v.uid, v.loc)
            elif n == 'Piltovan Guidebot':
                self.trig('guidebot', p, v.d, v.uid, v.loc, it.d.E)

    # ------------------------------------------------------------------ coûts
    def golds(self, p):
        return [o for o in self.objs.values() if o.ctl == p and o.d.name == 'Gold' and not o.ex]

    def sceaux(self, p):
        """Seal of Discord prêts : chacun donne 1 puissance Chaos, sans se sacrifier."""
        return [o for o in self.objs.values() if o.ctl == p and o.d.name == 'Seal of Discord' and not o.ex]

    def payable(self, p, E, pc, mask, pa, spell=0):
        r = self.rdy[p]; x = self.exh[p]; w = self.ppw[p]
        if E > 0:
            have = self.pen[p] + sum(r)
            if have < E and self.sd and self.leg[p].name == 'Scorn of the Moon' and not self.lex[p]:
                have += 1
            if have < E:
                return False
        n = pc + pa
        if n <= 0:
            return True
        uni = w[6]; chaos = 0
        for o in self.objs.values():
            if o.ctl == p and o.d.name == 'Gold' and not o.ex:
                uni += 1
            elif self.flags & 16 and o.ctl == p and o.d.name == 'Seal of Discord' and not o.ex:
                chaos += 1
        if spell and self.leg[p].name == 'Daughter of the Void' and not self.lex[p]:
            uni += 1
        good = other = 0
        for i in range(6):
            q = r[i] + x[i] + w[i] + (chaos if i == 4 else 0)
            if mask >> i & 1:
                good += q
            else:
                other += q
        if pc > good + uni:
            return False
        return n <= good + other + uni

    def pay(self, p, E, pc, mask, pa, spell=0):
        if not self.payable(p, E, pc, mask, pa, spell):
            raise Illegal('paiement impossible')
        r = self.rdy[p]; x = self.exh[p]; w = self.ppw[p]
        k = min(E, self.pen[p]); self.pen[p] -= k; E -= k
        if E and self.sd and self.leg[p].name == 'Scorn of the Moon' and not self.lex[p]:
            self.lex[p] = 1; E -= 1; self.say(f'{self.nm(p)} épuise sa légende (1 énergie).')
        # puissance d'abord décidée, pour épuiser en priorité les runes qui seront recyclées
        rec = []
        for need, msk in ((pc, mask), (pa, 63)):
            for _ in range(need):
                f = [i for i in range(6) if msk >> i & 1 and w[i]]
                if f:
                    w[f[0]] -= 1; continue
                if w[6]:
                    w[6] -= 1; continue
                if self.flags & 16 and msk >> 4 & 1:       # un sceau revient à chaque tour : toujours avant une rune
                    se = self.sceaux(p)
                    if se:
                        se[0].ex = 1; self.say(f'{self.nm(p)} épuise Seal of Discord (1 puissance).'); continue
                src = []
                if spell and self.leg[p].name == 'Daughter of the Void' and not self.lex[p]:
                    src.append('legende')
                gl = self.golds(p)
                if gl:
                    src.append('or')
                ru = [i for i in range(6) if msk >> i & 1 and r[i] + x[i] - rec.count(i) > 0]
                left = pc + pa - len(rec)
                if ru:
                    src.append('rune')
                if not src:
                    raise Illegal('puissance')
                s = self.ask(p, 'source', src)
                if s == 'legende':
                    self.lex[p] = 1; self.say(f'{self.nm(p)} épuise sa légende (1 puissance).')
                elif s == 'or':
                    self.kill([gl[0]])
                else:
                    b = max(ru, key=lambda i: (min(1, x[i] - rec.count(i) > 0), r[i] + x[i] - rec.count(i)))
                    rec.append(b)
        ex = []
        flot = 0
        for i in rec:          # runes à recycler : les épuisées d'abord, sinon on les épuise pour l'énergie (règle 164.2)
            if x[i]:
                x[i] -= 1
            else:
                r[i] -= 1
                if E:
                    E -= 1; ex.append(i)
                else:          # énergie flottante : elle reste disponible jusqu'à la fin du tour (règle 167)
                    self.pen[p] += 1; flot += 1
        while E:
            m = max(r); i = r.index(m); r[i] -= 1; x[i] += 1; E -= 1; ex.append(i)
        for i in rec:
            self.rdeck[p].insert(0, i)
        if rec:
            self.say(f"{self.nm(p)} recycle {', '.join(FR[i] for i in rec)}" + (f' et garde {flot} énergie flottante.' if flot else '.'))
        return True

    def cost(self, it):
        """(énergie, puissance du domaine, puissance libre) de l'élément, avec les choix déjà faits."""
        d = it.d; p = it.ctl
        if it.kind == 'card':
            if it.mode == 3:
                E, pc, pa = (d.E, d.P, 0) if it.id in self.fl else d.flow
            elif it.frm == 'fd' or it.mode == 2:
                E = pc = pa = 0
            else:
                E = 0 if it.mode == 1 else d.E
                pc = d.P; pa = 0
            if it.x == 'buff':            # Call to Glory
                E = pc = 0
            for on, c in ((it.acc, (1, 1)), (it.opt, d.optcost), (it.rep, d.repeat)):
                if on:
                    e, q = c
                    for _ in range(self.nez[p]):
                        if q:
                            q -= 1
                        elif e:
                            e -= 1
                    E += e; pc += q
            if not d.nodeflect:
                pa += self.deflcost(it)
            if d.name == 'Noxus Hopeful' and self.np[p]:
                E -= 2
            elif d.name == 'Sky Splitter':
                E -= max([0] + [self.mt(o) for o in self.objs.values() if o.ctl == p and o.d.typ == 'U'])
            if self.disc[p]:
                k = self.disc[p]; E -= 2 * k; q = 2 * k
                t = min(pc, q); pc -= t; pa -= min(pa, q - t)
            if d.typ != 'S' and p == self.tp and it.loc >= 2 and self.bf[it.loc].d.name == "Hunters' Circle" \
                    and not self.bf[it.loc].hc >> p & 1:
                E -= 1
            return max(0, E), pc, pa
        t = (TRIG if it.kind == 'trig' else ABIL)[it.key]
        c = t.cost
        if it.x == 'nocost' or it.x == 'unite' or not isinstance(c, tuple):
            c = (0, 0, 0)
        elif it.key == 'equip' and it.d.name == 'Blade of the Exile':
            c = (0, 0, 1)
        if it.key == 'empower' and self.isbf(it.loc, 'Risen Altar'):
            c = (2, 0, 0)
        elif it.key == 'empower7' and self.isbf(it.loc, 'Risen Altar'):
            c = (6, 0, 0)
        elif it.key == 'kharox' and self.isbf(it.loc, 'Risen Altar'):
            c = (5, 2, 0)
        elif it.key == 'matriarche' and it.kind == 'abil' and self.isbf(it.loc, 'Risen Altar'):
            c = (1, 1, 0)
        if it.kind == 'trig' and it.x is not None and isinstance(it.x, tuple) and it.x and it.x[0] == 'mode' \
                and it.x[1] == 1:
            c = (0, 1, 0)
        return c[0], c[1], c[2] + self.deflcost(it)

    def deflcost(self, it):
        n = 0; p = it.ctl
        for t in it.tg:
            for u in t:
                o = self.objs.get(u) if u > 99999 else None
                if o is not None and o.ctl != p and o.d.typ == 'U':
                    n += self.defl(o)
        return n

    def afford(self, it):
        E, pc, pa = self.cost(it)
        return self.payable(it.ctl, E, pc, it.d.dom, pa, it.kind == 'card' and it.d.typ == 'S')

    # ------------------------------------------------------------------ cibles
    def tslots(self, it):
        if it.kind == 'card':
            s = it.d.slots if it.d.typ == 'S' else ()
            return s * 2 if it.rep else s
        return (TRIG if it.kind == 'trig' else ABIL)[it.key].slots

    def okobj(self, it, s, o, tg):
        d = o.d
        if s.k == 'u':
            if d.typ != 'U':
                return False
        elif s.k == 'g':
            if d.typ != 'G':
                return False
        if o.ctl != it.ctl and (o.unt or d.nochoose):
            return False
        if it.hloc >= 0 and not s.free and o.loc != it.hloc:
            return False
        return s.f is None or bool(s.f(self, it, o, tg))

    def cands(self, it, s, tg):
        k = s.k
        if k in 'ugo':
            return [u for u, o in self.objs.items() if self.okobj(it, s, o, tg)]
        if k == 'l':
            return [l for l in self.bfl() if (it.hloc < 0 or l == it.hloc) and (s.f is None or s.f(self, it, l, tg))]
        if k == 'd':
            if not tg[-2]:
                return []
            o = self.objs[tg[-2][0]]
            return [l for l in [o.ctl] + list(self.bfl()) if l != o.loc and (s.f is None or s.f(self, it, l, tg))]
        if k in 'sa':
            return [c.uid for c in self.chain if c.fin and c is not it and (k == 'a' or c.kind == 'card')
                    and (s.f is None or s.f(self, it, c, tg))]
        if k == 't':
            return [i for i in self.uniq(self.trash[it.ctl]) if s.f is None or s.f(self, it, i, tg)]
        raise ValueError(k)

    def can_finish(self, it, k=0):
        """Existe-t-il une suite de choix légale et payable à partir de l'emplacement k ?"""
        ss = self.tslots(it)
        if k >= len(ss):
            return self.afford(it)
        s = ss[k]; tg = it.tg
        tg.append([])
        try:
            if s.mn == 0 or (s.k == 'd' and not tg[-2]):
                return self.can_finish(it, k + 1)
            for c in self.cands(it, s, tg):
                tg[-1].append(c)
                ok = self.can_finish(it, k + 1)
                tg[-1].pop()
                if ok:
                    return True
            return False
        finally:
            del tg[k:]

    def choose(self, it):
        """Choisit toutes les cibles (la faisabilité a été vérifiée)."""
        ss = self.tslots(it)
        it.tg = []
        for k, s in enumerate(ss):
            it.tg.append([])
            cur = it.tg[-1]
            if s.k == 'd' and not it.tg[-2]:
                continue
            for i in range(s.mx):
                opts = []
                for c in self.cands(it, s, it.tg):
                    if c in cur:
                        continue
                    cur.append(c)
                    if self.finish_rest(it, k + 1):
                        opts.append(c)
                    cur.pop()
                if i >= s.mn:
                    opts.append(None)
                if not opts:
                    raise Illegal('pas de cible')
                c = self.ask(it.ctl, 'target', opts, it)
                if c is None:
                    break
                cur.append(c)

    def finish_rest(self, it, k):
        return self.can_finish(it, k)

    def T(self, it, k):
        """Cibles encore légales de l'emplacement k (objets, éléments de chaîne, lieux ou cartes)."""
        ss = self.tslots(it)
        s = ss[k]; out = []
        if k >= len(it.tg):
            return out
        pre = it.tg[:k] + [[]]
        for c in it.tg[k]:
            if s.k in 'ugo':
                o = self.objs.get(c)
                if o is not None and self.okobj(it, s, o, pre):
                    out.append(o); pre[-1].append(c)
            elif s.k in 'sa':
                for x in self.chain:
                    if x.uid == c and (s.f is None or s.f(self, it, x, pre)):
                        out.append(x)
            elif s.k == 't':
                if c in self.trash[it.ctl]:
                    out.append(c)
            else:
                out.append(c)
        return out

    # ------------------------------------------------------------------ jouer une carte
    def neutral(self, p):
        return self.ph == 5 and p == self.tp and not self.sd and not self.chain

    def locs(self, it):
        """Lieux où ce permanent peut être joué maintenant."""
        d = it.d; p = it.ctl
        if it.frm == 'fd':
            l = [it.hloc]
        elif it.floc >= 0:
            l = [it.floc]
        elif d.typ == 'G':
            return list(self.bfl()) if d.deploy else [p]
        else:
            free = it.eff or d.reaction or self.neutral(p)
            l = [p] + [b for b in self.bfl() if self.bf[b].ctl == p] if free else []
            if d.ambush:
                l += [b for b in self.bfl() if b not in l and self.has(b, p)]
            elif d.name == 'Rengar, Pouncing' and self.sd and self.sd.combat and self.sd.atk == p \
                    and self.sd.loc not in l:
                l.append(self.sd.loc)
            elif d.name == 'Sneaky Deckhand' and free:
                l += [b for b in self.bfl() if self.bf[b].ctl < 0 and not self.units(b) and b < 4]
        if d.typ == 'U':
            l = [b for b in l if b < 2 or self.bf[b].d.name != 'Rockfall Path']
        return l

    def timing(self, p, d, frm):
        if self.neutral(p):
            return True
        if self.chain:
            return bool(d.reaction or d.ambush or frm == 'fd')
        if self.sd:
            return bool(d.action or d.ambush or frm == 'fd')
        return False

    def mk(self, p, id, frm, mode=0, eff=0, hloc=-1, floc=-1, after=None):
        self.nuid += 1
        it = Item(self.nuid, 'card', None, self.cdef[id], id, p)
        it.frm = frm; it.mode = mode; it.eff = eff; it.hloc = hloc; it.floc = floc; it.after = after
        return it

    def playable(self, it):
        d = it.d; p = it.ctl
        if d is HIDDEN:
            return False
        if not it.eff and not self.timing(p, d, it.frm):
            return False
        if d.typ != 'S':
            if d.E > 3 and it.frm != 'fd' and not it.mode and not self.disc[p] and d.name != 'Noxus Hopeful' \
                    and self.pen[p] + sum(self.rdy[p]) + 2 < d.E:
                return False
            ls = self.locs(it)
            for l in ls:
                it.loc = l
                if self.afford(it):
                    it.loc = -1
                    return True
            it.loc = -1
            return False
        if d.name == 'Life from Stone' and not any(o.ctl == p and not o.ex for o in self.units()):
            return False
        if d.name == 'Sacrifice' and not any(o.ctl == p and self.ismighty(o) for o in self.units()):
            return False
        if not it.mode and it.frm != 'fd' and d.name != 'Sky Splitter' and not self.disc[p] \
                and d.name != 'Call to Glory' and not self.payable(p, d.E, d.P, d.dom, 0, 1):
            return False
        if self.can_finish(it):
            return True
        if d.name == 'Call to Glory' and any(o.ctl == p and o.buff for o in self.units()):
            it.x = 'buff'; r = self.can_finish(it); it.x = None
            return r
        return False

    def fin_card(self, it):
        """Étapes 2 à 5 : choix, coût, paiement. False = la carte ne peut pas être jouée."""
        if not self.playable(it):
            return False
        d = it.d; p = it.ctl; ask = self.ask
        if d.typ != 'S':
            ls = []
            for l in self.locs(it):
                it.loc = l
                if self.afford(it):
                    ls.append(l)
            it.loc = -1
            it.loc = ask(p, 'loc', ls, it)
            if d.typ == 'U' and (d.accel or (self.nrek[p] and it.frm != 'hand')):
                it.acc = 1
                it.acc = int(self.afford(it) and self.yes(p, 'accel', it))
            if d.optcost:
                it.opt = 1
                it.opt = int(self.afford(it) and self.yes(p, 'opt', it))
        else:
            if d.name == 'Call to Glory':
                bs = [o.uid for o in self.units(ctl=p) if o.buff]
                if bs:
                    b = ask(p, 'spendbuff', bs + ([None] if self.can_finish(it) else []), it)
                    if b is not None:
                        self.objs[b].buff = 0; it.x = 'buff'
                        self.say(f'{self.nm(p)} dépense le buff de {self.objs[b].d.name}.')
            if d.optcost:
                it.opt = 1
                it.opt = int(self.can_finish(it) and self.yes(p, 'opt', it))
            if d.repeat:
                it.rep = 1
                it.rep = int(self.can_finish(it) and self.yes(p, 'repeat', it))
        if d.show:
            it.show = self.showoff(it, d.show)
        if d.typ == 'S':
            self.choose(it)
        E, pc, pa = self.cost(it)
        # la carte est annoncée avant le paiement
        self.say(f"{self.nm(p)} joue {d.name}" + self.describe(it) + f' [coût {E}' + (f'+{pc + pa}P' if pc + pa else '') + '].')
        self.pay(p, E, pc, d.dom, pa, d.typ == 'S')
        if d.name == 'Sacrifice':
            u = ask(p, 'sacrifice', [o.uid for o in self.units(ctl=p) if self.ismighty(o)], it)
            self.kill([self.objs[u]])
        elif d.name == 'Life from Stone':
            u = self.objs[ask(p, 'fatigue', [o.uid for o in self.units(ctl=p) if not o.ex], it)]
            self.say(f'{u.d.name} est épuisée pour payer le coût.'); self.exhaust(u)
        it.fin = 1
        self.np[p] += 1; it.nth = self.np[p]; self.disc[p] = 0
        if d.equipment:
            self.eqp[p] = 1
        if d.typ != 'S' and p == self.tp and it.loc >= 2:
            self.bf[it.loc].hc |= 1 << p
        self.kn[it.id] = 3
        return True

    def describe(self, it):
        if self.log is None:
            return ''
        s = ''
        if it.frm != 'hand':
            s += {'fd': ' (carte cachée)', 'trash': ' (depuis la défausse)', 'champ': ' (champion)',
                  'ban': ' (depuis le bannissement)', 'deck': ' (depuis la pioche)'}[it.frm]
        if it.loc >= 0 and it.kind == 'card':
            s += f' → {self.ln(it.loc)}'
        for a, n in ((it.acc, 'Accelerate'), (it.opt, 'coût optionnel'), (it.rep, 'Repeat'), (it.show, 'Show Off')):
            if a:
                s += f' +{n}'
        t = []
        for sl, tg in zip(self.tslots(it), it.tg):
            for u in tg:
                if sl.k in 'ugo':
                    o = self.objs[u]; t.append(f'{o.d.name} ({self.nm(o.ctl)}, {self.ln(o.loc)})')
                elif sl.k in 'ld':
                    t.append(self.ln(u))
                elif sl.k == 't':
                    t.append(self.cdef[u].name)
                else:
                    t += [c.d.name for c in self.chain if c.uid == u]
        return s + (' sur ' + ', '.join(t) if t else '')

    def showoff(self, it, f):
        """Montre une carte : plateau de préférence (n'apprend rien à l'adversaire), sinon main."""
        p = it.ctl; best = {}
        for o in self.objs.values():
            if o.ctl == p and f(o.d, o.d.token):
                best.setdefault(o.d.P, ('b', o.uid))
        for i in self.hand[p]:
            if i != it.id and f(self.cdef[i], 0):
                best.setdefault(self.cdef[i].P, ('h', i))
        if not best:
            return None
        opts = [(v, k) for v, k in best.items()] if it.d.name == 'The Empyrean' else \
            [min(((v, k) for v, k in best.items()), key=lambda t: t[1][0])]
        c = self.ask(p, 'showoff', opts + [None], it)
        if c is None:
            return None
        if c[1][0] == 'h':
            self.kn[c[1][1]] = 3; self.say(f'{self.nm(p)} montre {self.cdef[c[1][1]].name}.')
        return c

    def resolve_perm(self, it):
        d = it.d; p = it.ctl
        rdy = it.acc or (d.name == 'Lingering Animus' and self.died[p]) or (d.typ == 'U' and self.exile(p, it.loc))
        o = self.enter(d, it.id, p, it.loc, rdy)
        self.unit_played(o, it) if d.typ == 'U' else self.gear_played(o, it)
        self.card_played(it, o)

    def gear_played(self, o, it):
        self.ev += 1
        self.rakel(o)
        self.fire(o, 'play', None, it.hloc)
        if o.d.quick or (o.d.name == 'Edge of Night' and it.frm == 'fd'):
            self.trig('quick', o.ctl, o.d, o.uid, o.loc, None, it.hloc)

    def put_away(self, it, dest='trash'):
        """Range une carte qui quitte la chaîne."""
        i = it.id; p = self.own[i]
        if it.mode == 3 or it.after == 'ban':
            self.ban[p].append(i)
        elif it.after == 'rec':
            self.recycle([i])
        elif dest == 'hand':
            self.kn[i] = 3; self.to_hand(i)
        else:
            self.to_trash(i)

    def counter(self, c, dest='trash'):
        if c not in self.chain:
            return False
        if c.d.nocounter and c.kind == 'card':
            self.say(f'{c.d.name} ne peut pas être contré.')
            return False
        self.chain.remove(c)
        self.say(f'{c.d.name} est contré.')
        if c.kind == 'card':
            self.put_away(c, dest)
        return True

    def qplay(self, p, id, frm, mode=0, floc=-1, after=None, hloc=-1):
        """Un effet demande de jouer une carte : elle devient un élément en attente sur la chaîne."""
        it = self.mk(p, id, frm, mode, 1, -1, floc, after)
        if hloc >= 0 and it.d.typ == 'U':
            it.floc = hloc
        self.newtr.append(it); self.ev += 1; it.ev = self.ev
        return it

    # ------------------------------------------------------------------ chaîne
    def flush(self):
        """Met les déclencheurs en attente sur la chaîne, dans l'ordre choisi par leur contrôleur."""
        while self.newtr:
            ev = self.newtr[0].ev
            grp = [t for t in self.newtr if t.ev == ev]
            self.newtr = [t for t in self.newtr if t.ev != ev]
            for p in (self.tp, 1 - self.tp):
                mine = [t for t in grp if t.ctl == p]
                while mine:
                    if len(mine) > 1 and len({(t.key, t.d.name) for t in mine}) > 1:
                        k = self.ask(p, 'trigorder', list(range(len(mine))), mine)
                    else:
                        k = 0
                    self.add(mine.pop(k))

    def add(self, it):
        if not self.chain and not self.chst:
            self.chst = 1 if it.kind != 'trig' and not it.eff else 2
        self.chain.append(it)

    def finalize(self, it):
        p = it.ctl
        if it.kind == 'card':
            if not self.fin_card(it):
                self.chain.remove(it); self.unplay(it)
                return
            if it.d.typ != 'S':
                self.chain.remove(it); self.resolve_perm(it)
                return
        else:
            if not self.fin_abil(it):
                self.chain.remove(it)
                return
            it.fin = 1
        self.prio = p; self.passes = 0

    def unplay(self, it):
        """Une carte qu'un effet voulait jouer ne peut pas l'être : elle retourne d'où elle vient."""
        i = it.id; p = self.own[i]
        self.say(f'{it.d.name} ne peut pas être joué.')
        {'hand': self.hand, 'trash': self.trash, 'ban': self.ban}[it.frm][p].append(i)

    def fin_abil(self, it):
        t = (TRIG if it.kind == 'trig' else ABIL)[it.key]; p = it.ctl
        if it.kind == 'trig':
            if t.modes:
                ms = t.modes(self, it)
                m = self.ask(p, 'mode', ms, it)
                it.x = ('mode', m)
            if t.cost == 'leg' and self.lex[p]:
                return False
            if t.cost == 'buff' and not any(o.buff for o in self.units(ctl=p)):
                return False
            if t.cost == 'disc' and not self.hand[p]:
                return False
            if not self.can_finish(it):
                return False
            if t.may and not self.yes(p, 'may', it):
                return False
        self.choose(it)
        E, pc, pa = self.cost(it)
        if it.kind == 'trig':
            self.say(f'Déclencheur de {it.d.name} ({self.nm(p)}){self.describe(it)}.')
        self.pay(p, E, pc, it.d.dom, pa)
        if t.cost == 'leg':
            self.lex[p] = 1
        elif t.cost == 'buff':
            u = self.ask(p, 'spendbuff', [o.uid for o in self.units(ctl=p) if o.buff], it)
            self.objs[u].buff = 0
        elif t.cost == 'disc':
            self.discard(p, it)
        elif t.cost == 'unite' or it.x == 'unite':       # « épuiser une unité alliée »
            u = self.objs[self.ask(p, 'fatigue', [o.uid for o in self.units(ctl=p) if not o.ex], it)]
            self.say(f'{u.d.name} est épuisée pour payer le coût.'); self.ev += 1; self.exhaust(u)
        return True

    def resolve(self):
        it = self.chain[-1]
        if it.kind == 'card':
            self.say(f'{it.d.name} se résout.')
            n = len(it.d.slots)
            it.d.run(self, it, 0)
            if it.rep:
                it.d.run(self, it, n)
            self.chain.remove(it)
            self.put_away(it)
            self.card_played(it)
        else:
            (TRIG if it.kind == 'trig' else ABIL)[it.key].run(self, it)
            self.chain.remove(it)
        if self.chain:
            self.prio = self.chain[-1].ctl
        self.passes = 0

    # ------------------------------------------------------------------ actions possibles
    def acts(self, p):
        """Toutes les actions légales du joueur p (sans « passer »)."""
        out = []; np = self.neutral(p); cd = self.cdef; h = self.hand[p]
        c = self.champ[p]; f = [i for i in self.trash[p] if cd[i].flow or i in self.fl]
        if not np:               # hors de ma phase libre : seules certaines cartes ont le bon moment
            if self.chain:
                h = [i for i in h if cd[i].reaction or cd[i].ambush]
                f = [i for i in f if cd[i].reaction or cd[i].ambush]
            else:
                h = [i for i in h if cd[i].action or cd[i].ambush]
                f = [i for i in f if cd[i].action or cd[i].ambush]
        for i in self.uniq(h):
            if self.playable(self.mk0(p, i, 'hand')):
                out.append(('play', i, 'hand'))
        if c >= 0 and self.playable(self.mk0(p, c, 'champ')):
            out.append(('play', c, 'champ'))
        for i in self.uniq(f):
            if self.playable(self.mk0(p, i, 'trash', 3)):
                out.append(('play', i, 'trash'))
        for l in self.bfl():
            f = self.bf[l].fd
            if f and f[1] == p and f[2] < self.turn and self.playable(self.mk0(p, f[0], 'fd', 0, l)):
                out.append(('play', f[0], 'fd'))
        if self.sd and not self.chain and self.leg[p].name == 'Heart of the Tempest' or np:
            self.legacts(p, out)
        if not np:
            return out
        # cacher une carte
        if self.payable(p, 0, 0, 0, 1):
            ls = [l for l in self.bfl() if self.bf[l].ctl == p and self.bf[l].fd is None]
            if ls:
                for i in self.uniq(self.hand[p] + ([c] if c >= 0 else [])):
                    if self.cdef[i].hidden:
                        out += [('hide', i, l) for l in ls]
        # mouvement standard
        ds = set()
        for o in self.objs.values():
            if o.ctl != p:
                continue
            if o.d.typ == 'U':
                if not o.ex and self.canmove(o):
                    ds.update(self.dests(o))
                if o.d.name == 'Kayle, Justified' and o.emp < 3:
                    e = 2 if self.isbf(o.loc, 'Risen Altar') else 3
                    if self.payable(p, e, 0, 0, 0):
                        out.append(('emp', o.uid))
                elif o.d.name == 'Steel Paws' and not o.emp:
                    if self.payable(p, 6 if self.isbf(o.loc, 'Risen Altar') else 7, 0, 0, 0):
                        out.append(('emp', o.uid))
                elif not o.emp and o.d.name in RENFORT:
                    e, q = RENFORT[o.d.name]
                    if self.payable(p, e - int(self.isbf(o.loc, 'Risen Altar')), q, o.d.dom, 0):
                        out.append(('emp', o.uid))
                elif o.d.name == 'Riven, Deserter' and not o.once and self.prete(p):
                    out.append(('emp', o.uid))
            elif o.d.equipment and not o.att:
                if self.eqcost(p, o) and self.has_unit(p):
                    out.append(('equip', o.uid))
        out += [('move', l) for l in sorted(ds)]
        return out

    def prete(self, p):
        return any(o.ctl == p and not o.ex and o.d.typ == 'U' for o in self.objs.values())

    def has_unit(self, p):
        return any(o.ctl == p and o.d.typ == 'U' for o in self.objs.values())

    def eqcost(self, p, e, less=0):
        """Le coût d'Equip est-il payable ?"""
        if e.d.name == "Shepherd's Heirloom":
            return self.xp[p] >= 1
        if e.d.name == 'Blade of the Exile':
            return self.prete(p) or self.payable(p, 0, 0, 0, 1 - less)
        return self.payable(p, 0, 1 - less, e.d.dom, 0)

    def dests(self, o):
        if o.loc < 2:
            return list(self.bfl())
        l = [o.ctl]
        if self.gank(o):
            l += [b for b in self.bfl() if b != o.loc]
        elif len(self.bf) == 5 and o.loc != 4:
            l.append(4)
        return l

    def mk0(self, p, id, frm, mode=0, hloc=-1):
        it = Item(0, 'card', None, self.cdef[id], id, p)
        it.frm = frm; it.mode = mode; it.hloc = hloc
        return it

    def legacts(self, p, out):
        n = self.leg[p].name
        if self.lex[p]:
            return
        if n == 'Emperor of the Sands':
            if self.eqp[p] and self.neutral(p) and self.payable(p, 1, 0, 0, 0):
                out.append(('leg', 'azir'))
        elif n == 'Heart of the Tempest':
            if self.lemp[p] and self.abilok(p, 'kennen'):
                out.append(('leg', 'kennen'))
        if self.neutral(p) and any(self.bf[l].ctl == p and self.bf[l].d.name == 'Forge of the Fluft'
                                   for l in self.bfl()) and self.abilok(p, 'forge'):
            out.append(('leg', 'forge'))

    def abilok(self, p, key):
        it = Item(0, 'abil', key, self.leg[p], -1, p)
        return self.can_finish(it)

    def do(self, p, a):
        k = a[0]
        if k == 'play':
            i, frm = a[1], a[2]; hl = -1; mode = 0
            if frm == 'hand':
                self.hand[p].remove(i)
            elif frm == 'champ':
                self.champ[p] = -1
            elif frm == 'trash':
                self.trash[p].remove(i); mode = 3
            else:
                for l in self.bfl():
                    if self.bf[l].fd and self.bf[l].fd[0] == i:
                        hl = l; self.bf[l].fd = None
            it = self.mk(p, i, frm, mode, 0, hl)
            # l'état reste celui d'avant la carte pour vérifier le moment du jeu
            if not self.fin_card(it):
                raise Illegal('carte injouable')
            self.add(it)
            if it.d.typ != 'S':
                self.chain.remove(it); self.resolve_perm(it)
            else:
                self.prio = p; self.passes = 0
        elif k == 'move':
            dest = a[1]; os = []
            c = sorted(o.uid for o in self.objs.values() if o.ctl == p and o.d.typ == 'U' and not o.ex
                       and self.canmove(o) and dest in self.dests(o))
            while c:
                u = self.ask(p, 'mover', c + ([None] if os else []), ('dest', dest, os))
                if u is None:
                    break
                os.append(u); c = [x for x in c if x > u]
            os = [self.objs[u] for u in os]
            self.say(f'{self.nm(p)} déplace ' + ', '.join(o.d.name for o in os) + f' vers {self.ln(dest)}.')
            self.ev += 1
            for o in os:
                self.exhaust(o)
            self.move(os, dest, p)
        elif k == 'hide':
            i, l = a[1], a[2]
            self.pay(p, 0, 0, 0, 1)
            if i == self.champ[p]:
                self.champ[p] = -1
            else:
                self.hand[p].remove(i)
                for j in self.hand[p]:       # l'adversaire ne sait plus quelles cartes Hidden sont encore en main
                    if self.cdef[j].hidden:
                        self.kn[j] &= 1 << p
                self.kn[i] = 1 << p
            self.bf[l].fd = (i, p, self.turn)
            self.say(f'{self.nm(p)} cache une carte à {self.ln(l)} [{self.cdef[i].name}].')
            if self.bf[l].d.name == "Bandle Scouts' Academy":
                self.ev += 1; self.trig('gold1', p, self.bf[l].d, 0, l)
        else:
            self.nuid += 1
            if k == 'equip':
                e = self.objs[a[1]]
                it = Item(self.nuid, 'abil', 'equip', e.d, -1, p); it.src = e.uid
            elif k == 'emp':
                o = self.objs[a[1]]
                it = Item(self.nuid, 'abil', ACTIVE.get(o.d.name, 'empower'), o.d, -1, p); it.src = o.uid; it.loc = o.loc
                if o.d.name == 'Riven, Deserter':
                    o.once = 1
            else:
                it = Item(self.nuid, 'abil', a[1], self.leg[p], -1, p)
                self.lex[p] = 1
                if a[1] == 'kennen':
                    self.lemp[p] = 0
            if k == 'equip' and it.d.name == "Shepherd's Heirloom":
                self.xp[p] -= 1; it.x = 'nocost'
            if k == 'equip' and it.d.name == 'Blade of the Exile' and self.prete(p):
                if not self.payable(p, 0, 0, 0, 1) or self.ask(p, 'coutequip', (0, 1), it):
                    it.x = 'unite'
            self.fin_abil(it); it.fin = 1
            self.say(f'{self.nm(p)} active {it.d.name}{self.describe(it)}.')
            self.add(it); self.prio = p; self.passes = 0

    # ------------------------------------------------------------------ nettoyage (règle 323)
    def win(self, p, why):
        self.over = 1; self.winner = p; self.endreason = why
        self.say(f'*** {self.nm(p)} gagne ({why}) {self.pts[0]}-{self.pts[1]} ***')

    def cleanup(self, combat=0):
        while 1:
            ch = 0
            for p in (0, 1):
                if self.pts[p] >= VICTORY and self.pts[p] > self.pts[1 - p] and not self.over:
                    self.win(p, 'points')
            if self.over:
                return
            sd = self.sd
            if sd and sd.combat:
                self.roles()
            dead = []
            for o in self.objs.values():
                if o.dmg and o.d.typ == 'U':
                    if o.dmg >= self.mt(o) or (self.nelder[1 - o.ctl] and o.dby >> (1 - o.ctl) & 1):
                        dead.append(o)
            if dead:
                self.kill(dead); ch = 1
            if combat:
                combat = 0; ch = 1
                for o in self.objs.values():
                    o.dmg = o.dby = 0
                if sd.combat and self.has(sd.loc, sd.atk) and self.has(sd.loc, 1 - sd.atk):
                    for o in self.units(sd.loc, sd.atk):
                        self.recall(o)
                    sd.recalled = 1
            opn = not self.chain and not self.newtr
            occ = {}
            for o in self.objs.values():
                l = o.loc
                if l >= 2:
                    if o.d.typ == 'U':
                        occ[l] = occ.get(l, 0) | 1 << o.ctl
                    elif not o.att and not o.d.deploy:
                        o.loc = o.ctl
                elif l != o.ctl and not o.att:
                    o.loc = o.ctl
            for l in self.bfl():
                b = self.bf[l]; oc = occ.get(l, 0); here = sd is not None and sd.loc == l
                if b.ctl >= 0 and opn and not here and not oc >> b.ctl & 1:
                    self.say(f'{self.nm(b.ctl)} perd le contrôle de {b.d.name}.')
                    b.ctl = -1; ch = 1
                if b.fd and b.fd[1] != b.ctl:
                    self.say(f'La carte cachée à {b.d.name} est perdue.')
                    self.to_trash(b.fd[0]); b.fd = None
                if b.con >= 0 and not here and not oc >> b.con & 1:
                    b.con = -1; ch = 1
                if b.con < 0 and not here:
                    for p in (self.tp, 1 - self.tp):
                        if oc >> p & 1 and b.ctl != p:
                            b.con = p; ch = 1
                            break
            for p in (0, 1):
                if self.leg[p].name == 'Grand Duelist':
                    for o in self.objs.values():
                        if o.ctl == p and o.d.typ == 'U':
                            m = self.mt(o) >= 5
                            if m and not o.mighty:
                                self.ev += 1; self.trig('fioraleg', p, self.leg[p], o.uid)
                            o.mighty = m
            if not ch:
                return

    def roles(self):
        """Attribue les rôles attaquant/défenseur et déclenche « quand j'attaque/défends » une fois par combat."""
        sd = self.sd; new = ([], [])
        for o in self.objs.values():
            if o.d.typ != 'U':
                continue
            r = (1 if o.ctl == sd.atk else 2) if o.loc == sd.loc else 0
            if o.role != r:
                o.role = r
            if r and not o.trg & r:
                o.trg |= r; new[r - 1].append(o)
        for r in (0, 1):
            if new[r]:
                self.ev += 1
                for o in new[r]:
                    self.fire(o, 'defend' if r else 'attack')

    # ------------------------------------------------------------------ étapes
    def step(self):
        if self.over:
            return
        if self.keep:
            self.safe = None; s = self.clone(); s.keep = False; self.safe = s; self.since = []
        if self.ph < 0:
            return self.mulligan()
        self.cleanup()
        if self.over:
            return
        if self.newtr:
            self.flush()
        for it in self.chain:
            if not it.fin:
                return self.finalize(it)
        if self.chain:
            return self.priority()
        sd = self.sd
        if self.chst:
            if sd and self.chst == 1 and sd.st == 'open':
                sd.focus = 1 - sd.focus; sd.passes = 0
            self.chst = 0
        if sd:
            return self.sd_step(sd)
        st = [l for l in self.bfl() if self.bf[l].con >= 0]
        if st:
            l = self.ask(self.tp, 'showdown', st)
            self.sd = SD(l, self.bf[l].con)
            self.say(f'-- Affrontement à {self.ln(l)}.')
            return
        self.phase()

    def priority(self):
        p = self.prio
        if self.choices is None and not self.script and self.chain[-1].ctl == p and getattr(self.agents[p], 'fast', 0):
            acts = ()            # simulations : le joueur simple ne répond jamais à ses propres cartes
        else:
            acts = self.acts(p)
        a = self.ask(p, 'react', acts + [('pass',)]) if acts else ('pass',)
        if a[0] != 'pass':
            return self.do(p, a)
        self.passes += 1
        if self.passes >= 2:
            self.resolve()
        else:
            self.prio = 1 - p

    def sd_step(self, sd):
        b = self.bf[sd.loc]; loc = sd.loc
        if sd.st == 'start':
            sd.st = 'open'
            self.ev += 1
            for o in self.units(loc):
                self.fire(o, 'showdown')
            if self.has(loc, 0) and self.has(loc, 1):
                self.start_combat(sd)
            return
        if sd.st == 'open':
            if not sd.combat and self.has(loc, 0) and self.has(loc, 1):
                return self.start_combat(sd)
            p = sd.focus
            acts = self.acts(p)
            a = self.ask(p, 'focus', acts + [('pass',)]) if acts else ('pass',)
            if a[0] != 'pass':
                sd.passes = 0
                return self.do(p, a)
            sd.passes += 1
            if sd.passes >= 2:
                sd.st = 'close'
            else:
                sd.focus = 1 - p
            return
        if sd.st == 'close':
            if not sd.combat:
                self.sd = None; b.con = -1
                h = [p for p in (0, 1) if self.has(loc, p)]
                if len(h) == 1:
                    self.control(h[0], loc)
                return
            if self.has(loc, 0) and self.has(loc, 1):
                self.damage(sd)
            sd.st = 'result'
            self.cleanup(1)
            return
        h = [p for p in (0, 1) if self.has(loc, p)]
        if sd.st == 'result':
            sd.st = 'control'
            if len(h) == 1 and not sd.recalled:
                p = h[0]; self.ev += 1
                self.say(f'{self.nm(p)} gagne le combat à {self.ln(loc)}.')
                if self.leg[p].name == 'Glorious Executioner':
                    self.trig('draw1', p, self.leg[p])
            return
        if sd.st == 'control':
            sd.st = 'end'
            if len(h) < 2:
                b.con = -1
                if h:
                    self.control(h[0], loc)
                else:
                    b.ctl = -1
            return
        for o in self.objs.values():
            o.role = o.trg = o.ts = 0
        self.sd = None

    def start_combat(self, sd):
        sd.combat = 1
        sd.atk = self.bf[sd.loc].con
        self.say(f'-- Combat à {self.ln(sd.loc)} : {self.nm(sd.atk)} attaque.')
        self.roles()
        if self.bf[sd.loc].d.name == 'Fortified Position':
            self.trig('fortified', 1 - sd.atk, self.bf[sd.loc].d, 0, sd.loc)

    def muet(self, o):
        """Vilemaw adverse ici, plus fort que cette unité : elle n'inflige pas de dégâts de combat."""
        return self.flags & 4 and any(x.d.name == 'Vilemaw' and x.loc == o.loc and x.ctl != o.ctl and self.mt(o) < self.mt(x)
                                      for x in self.objs.values())

    def damage(self, sd):
        a = self.units(sd.loc, sd.atk); d = self.units(sd.loc, 1 - sd.atk)
        sa = sum(max(0, self.mt(o)) for o in a if not o.stun and not self.muet(o))
        sb = sum(max(0, self.mt(o)) for o in d if not o.stun and not self.muet(o))
        self.say(f'Dégâts : attaque {sa}, défense {sb}.')
        x = self.assign(sd.atk, sa, d); y = self.assign(1 - sd.atk, sb, a)
        for o, n in x:
            self.deal(o, n, sd.atk)
        for o, n in y:
            self.deal(o, n, 1 - sd.atk)

    def assign(self, p, n, os):
        """Répartit n dégâts : Tank d'abord, Backline en dernier, létal unité par unité."""
        out = []
        need = {o.uid: self.lethal(o, p) for o in os}
        groups = ([], [], [])
        for o in os:
            groups[0 if self.tank(o) else 2 if o.d.backline else 1].append(o)
        for g in groups:
            while g and n > 0:
                if n >= sum(need[o.uid] for o in g):
                    o = g[0]
                else:
                    opts = [o for o in g if need[o.uid] <= n]
                    if not opts or self.decree >= 0:
                        opts = g
                    u = self.ask(p, 'assign', [o.uid for o in opts], n)
                    o = self.objs[u]
                g.remove(o)
                k = min(n, need[o.uid]); n -= k; out.append([o, k])
        if n > 0 and out:
            out[-1][1] += n
        return out

    # ------------------------------------------------------------------ points
    def control(self, p, loc):
        b = self.bf[loc]
        if b.ctl == p:
            return
        b.ctl = p
        self.say(f'{self.nm(p)} prend le contrôle de {b.d.name}.')
        if b.scored >> p & 1:
            return
        b.scored |= 1 << p
        self.ev += 1
        if self.pts[p] < VICTORY - 1 or all(self.bf[l].scored >> p & 1 for l in self.bfl()):
            self.pts[p] += 1; self.say(f'{self.nm(p)} conquiert : {self.pts[0]}-{self.pts[1]}.')
        else:
            self.say(f'{self.nm(p)} conquiert mais ne peut pas marquer le dernier point : pioche.')
            self.draw(p)
        self.score_triggers(p, [loc], 'conquer')

    def score_triggers(self, p, ls, how):
        for l in ls:
            b = self.bf[l]
            if how == 'conquer':
                for k in b.d.tr.get('conquer', ()):
                    if k != 'sunken' or any(self.ismighty(o) for o in self.units(l, p)):
                        self.trig(k, p, b.d, 0, l)
            for o in list(self.objs.values()):
                if o.loc == l and o.ctl == p and not o.att:
                    self.fire(o, how); self.fire(o, 'score')
                elif o.loc == l and how == 'hold' and o.d.deploy:
                    self.trig('deploykill', o.ctl, o.d, o.uid, l)
            if how == 'conquer':
                if self.leg[p].name == 'Void Burrower':
                    self.trig('reksaileg', p, self.leg[p], 0, l)
            else:
                if b.d.name == 'Startipped Peak':
                    self.trig('peak', p, b.d, 0, l)
                if self.leg[p].name == 'Gloomist':
                    self.trig('vexleg', p, self.leg[p])
        if how == 'hold' and self.ashe:
            for a in self.ashe:
                if a[0] == p:
                    self.trig('ashe2', a[2], CARDS['Ashe, Focused'], 0, -1, a[1])
            self.ashe = [a for a in self.ashe if a[0] != p]

    # ------------------------------------------------------------------ tour
    def mulligan(self):
        self.ph = 0
        out = []
        for p in (self.first, 1 - self.first):
            back = []
            for _ in range(2):
                o = self.uniq([i for i in self.hand[p] if i not in back])
                i = self.ask(p, 'mulligan', o + [None], back)
                if i is None:
                    break
                back.append(i)
            out.append((p, back))
        for p, back in out:
            for i in back:
                self.hand[p].remove(i)
            for _ in back:
                self.take(p)
            self.recycle(back)
            self.mull[p] = len(back)
            self.say(f"{self.nm(p)} : mulligan de {len(back)} carte(s). Main : "
                     + ', '.join(self.cdef[i].name for i in self.hand[p]) + '.')
        self.mull = self.mull[:]
        self.start_turn(self.first)

    def start_turn(self, p):
        self.turn += 1; self.tp = p; self.ph = 0
        self.np = [0, 0]; self.eqp = [0, 0]; self.died = [0, 0]; self.disc = [0, 0]
        for l in self.bfl():
            b = self.bf[l]; b.scored = b.hc = b.rose = 0
        self.say(f'===== Tour {self.turn} : {self.nm(p)} ({self.pts[0]}-{self.pts[1]}) =====')
        if self.turn > MAXTURN:
            self.over = 1; self.winner = -1; self.endreason = 'limite de tours'

    def phase(self):
        p = self.tp; ph = self.ph
        if ph == 0:
            for o in self.objs.values():
                if o.ctl == p:
                    o.ex = 0
            self.lex[p] = 0
            for i in range(6):
                self.rdy[p][i] += self.exh[p][i]; self.exh[p][i] = 0
            self.ph = 1
        elif ph == 1:
            self.ph = 2; self.ev += 1
            for o in self.objs.values():
                if o.ctl == p and o.d.temporary and not o.att:
                    self.trig('temporary', p, o.d, o.uid, o.loc)
            for l in self.bfl():
                if self.bf[l].d.name == 'Frozen Fortress':
                    c = self.bf[l].ctl
                    self.trig('fortress', p if c < 0 else c, self.bf[l].d, 0, l)
        elif ph == 2:
            self.ph = 3
            ls = [l for l in self.bfl() if self.bf[l].ctl == p and not self.bf[l].scored >> p & 1]
            if ls:
                self.ev += 1
                for l in ls:
                    self.bf[l].scored |= 1 << p; self.pts[p] += 1
                self.say(f"{self.nm(p)} tient {', '.join(self.ln(l) for l in ls)} : {self.pts[0]}-{self.pts[1]}.")
                self.score_triggers(p, ls, 'hold')
        elif ph == 3:
            self.ph = 4
            self.channel(p, 3 if self.tcount[p] == 0 and p != self.first else 2)
            self.tcount[p] += 1
        elif ph == 4:
            self.ph = 5
            self.draw(p); self.empty()
        elif ph == 5:
            acts = self.acts(p)
            a = self.ask(p, 'main', acts + [('end',)]) if acts else ('end',)
            if a[0] == 'end':
                self.ph = 6
            else:
                self.do(p, a)
        else:
            for o in self.objs.values():
                if o.tor:
                    o.emp = max(0, o.emp - 1); o.tor = 0
                o.dmg = o.dby = o.stun = o.tm = o.ta = o.unt = o.smite = o.fresh = o.once = 0
                o.base = -1; o.nomove = -1
            self.decree = -1; self.fl = []
            self.empty()
            self.start_turn(self.extra.pop() if self.extra else 1 - p)

    def empty(self):
        self.pen = [0, 0]; self.ppw = [[0] * 7, [0] * 7]

    def run(self):
        while not self.over:
            self.step()
        return self.winner


DNAME = operator.attrgetter('name')


def DECKS_NAME(d):
    return d.get('name') or CARDS[d['champion']].name.split(',')[0]


from . import effects  # noqa: E402,F401  (enregistre les effets)
