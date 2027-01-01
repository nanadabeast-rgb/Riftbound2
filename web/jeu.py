"""Partie entre un humain (joueur 0) et le joueur automatique (joueur 1), pour la page web.
L'humain ne reçoit que ce qu'il a le droit de voir. Quand il doit choisir, le moteur s'arrête (Attente) ;
la réponse reprend l'étape en cours depuis sa copie de départ."""
import json, re
from riftbound import store
from riftbound.agents import make
from riftbound.cards import CARDS, DECKS, FR
from riftbound.engine import Game

NIVEAUX = {'fort': 'mc:n=12,rep=2,deep=4,plus=4,plan=2,fin=600,util=2,im=1,wf=1,dev=4',
           'normal': 'mc:n=5,rep=1,deep=4,plan=2,fin=150,util=2,im=1,wf=1',
           'rapide': 'imite'}
MOI, LUI = 'Toi', 'Claude'


class Nom(str):
    """Nom du deck pour les joueurs automatiques ; « Toi » ou « Claude » quand il est écrit dans le journal."""
    vu = ''

    def __format__(self, f):
        return self.vu


def noms(a, b):
    a = Nom(a); a.vu = MOI; b = Nom(b); b.vu = LUI
    return [a, b]


class Attente(Exception):
    pass


class Humain:
    """Répond avec les choix préparés, sinon arrête le moteur pour demander."""
    keep = True

    def __init__(self, j):
        self.j = j; self.plan = None; self.q = None

    def __call__(self, g, p, kind, opts, it):
        n = len(opts)
        if kind == 'react' and self.j.auto and g.chain[-1].ctl == p and g.chain[-1].kind != 'card':
            return n - 1                                  # jamais utile de répondre à sa propre capacité
        if kind == 'react' and self.j.auto and g.chain[-1].ctl == p and not any(c.ctl != p for c in g.chain):
            return n - 1
        if kind == 'source':
            return 0                                      # la légende (elle se redresse), puis un Gold, et une rune en dernier
        if kind == 'mover' and self.plan is not None:
            for i, o in enumerate(opts):
                if o in self.plan:
                    self.plan.remove(o); return i
            if opts[-1] is None:
                self.plan = None; return n - 1
        self.q = self.j.question(g, kind, opts, it)
        raise Attente


class Jeu:
    def __init__(self, moi, lui, seed, first, niveau='fort', decks=None):
        self.conf = dict(moi=moi, lui=lui, seed=seed, first=first, niveau=niveau)
        self.r = store.job(moi, lui, seed, first); self.auto = 1; self.log = []; self.h = Humain(self); self.q = None; self.pile = []
        self.ag = [self.h, make(NIVEAUX[niveau], seed % 100000 + 1)]
        self.g = Game.new(store.lists(self.r), seed, first=first, agents=self.ag, log=self.log)
        self.g.names = noms(moi, lui); self.g.keep = True; self.mark = 0; self.ch0 = []

    # ---------------------------------------------------------------- déroulement
    def suite(self, montrer=None):
        """Avance jusqu'à la prochaine question posée à l'humain ou la fin. montrer(json) : état après chaque action visible."""
        vu = len(self.log); self.q = None; self.h.q = None
        while not self.g.over:
            self.mark = len(self.log); self.ch0 = list(self.g.choices)
            if self._pas():
                break
            if montrer and len(self.log) > vu and not self.g.over:
                vu = len(self.log); montrer(self.etat())
        return self.etat()

    def _pas(self):
        try:
            self.g.step()
        except Attente:
            self.q = self.h.q
            return True
        return False

    def repondre(self, i, plan=None, montrer=None):
        """i : numéro de l'option choisie. plan : unités à déplacer, si l'option est un déplacement."""
        q = self.q; n = q['n']
        if not 0 <= i < n:
            raise ValueError('option')
        self.pile.append((self.g.safe, list(self.g.since), self.mark, list(self.ch0))); del self.pile[:-40]
        self._reprise(self.g.safe, [x[:2] for x in self.g.since] + [(i, n)]); self.h.plan = list(plan) if plan else None
        vu = self.mark; self.q = None
        if self._pas():
            return self.etat()
        if montrer and len(self.log) > vu and not self.g.over:
            montrer(self.etat())
        return self.suite(montrer)

    def _reprise(self, safe, script):
        c = safe.clone(); c.agents = self.ag; c.log = self.log; del self.log[self.mark:]
        c.choices = list(self.ch0); c.keep = True; c.script = list(script); self.g = c

    def annuler(self):
        """Revient à la question précédente."""
        if not self.pile:
            return self.etat()
        safe, since, self.mark, self.ch0 = self.pile.pop()
        self._reprise(safe, [x[:2] for x in since]); self.h.plan = None; self.q = None
        if not self._pas():
            return self.suite()
        return self.etat()

    def sauver(self):
        """Partie en cours : tout ce qu'il faut pour la reprendre ou la relire (store.replay)."""
        fini = self.g.over; x = self.g.choices if fini else list(self.ch0) + [x[:2] for x in self.g.since]
        return json.dumps(dict(self.r, conf=self.conf, ch=[c[0] for c in x], n=[c[1] for c in x], pts=list(self.g.pts),
                               w=self.g.winner if fini else -1, fini=int(fini), turns=self.g.turn))

    @staticmethod
    def reprendre(txt):
        d = json.loads(txt); j = Jeu(**d['conf']); j.g.script = list(zip(d['ch'], d['n']))
        return j

    # ---------------------------------------------------------------- ce que voit l'humain
    def carte(self, g, i):
        d = g.cdfs[i]
        return dict(id=i, nom=d.name, E=d.E, P=d.P, typ=d.typ)

    def obj(self, g, o):
        return dict(uid=o.uid, nom=o.d.name, typ=o.d.typ, moi=int(o.ctl == 0), ex=int(o.ex), mt=g.mt(o) if o.d.typ == 'U' else None, dmg=o.dmg,
                    stun=int(o.stun), buff=int(o.buff), emp=int(o.emp), role=o.role, tmp=int(bool(o.d.temporary)), eq=[g.objs[u].d.name for u in o.eq])

    def etat(self):
        g = self.g; J = []
        for p in (0, 1):
            J.append(dict(deck=(self.conf['moi'], self.conf['lui'])[p], pts=g.pts[p], legende=g.leg[p].name, lex=int(g.lex[p]), xp=g.xp[p],
                          champion=g.cdfs[g.champ[p]].name if g.champ[p] >= 0 else None, cid=g.champ[p], main=len(g.hand[p]), pioche=len(g.deck[p]),
                          cartes=[self.carte(g, i) for i in g.hand[p] if g.kn[i] & 1], defausse=[g.cdfs[i].name for i in g.trash[p]],
                          pret=g.rdy[p][:], epuise=g.exh[p][:], energie=g.pen[p]))
        lieux = []
        for l in range(len(g.bf)):
            b = g.bf[l]; os = [self.obj(g, o) for o in g.objs.values() if o.loc == l and not o.att]
            x = dict(loc=l, objs=os)
            if b:
                x.update(nom=b.d.name, ctl=b.ctl, combat=int(bool(g.sd) and g.sd.loc == l))
                if b.fd:
                    x['cachee'] = dict(moi=int(b.fd[1] == 0), id=b.fd[0] if b.fd[1] == 0 else -1, nom=g.cdfs[b.fd[0]].name if b.fd[1] == 0 else None)
            lieux.append(x)
        ch = [dict(nom=c.d.name, moi=int(c.ctl == 0), uid=c.uid, sort=int(c.kind == 'card')) for c in g.chain]
        return json.dumps(dict(joueurs=J, lieux=lieux, chaine=ch, tour=g.turn, mien=int(g.tp == 0), journal=self.recit(), question=self.q,
                               fini=int(g.over), gagne=int(g.winner == 0), fin=g.endreason, retour=len(self.pile)))

    def recit(self):
        """Journal sans les secrets de l'adversaire."""
        out = []
        a, b = self.conf['moi'], self.conf['lui']
        for s in self.log:
            s = s.replace('base de ' + a, 'base' if a == b else 'ta base').replace('base de ' + b, 'base de Claude')
            if s.startswith(LUI):
                s = re.sub(r' \[(?!coût)[^\]]*\]', '' if 'cache une carte' in s else ' une carte', s)
                s = re.sub(r'(mulligan de \d carte\(s\))\..*', r'\1.', s)
                if 'regarde' in s:
                    s = re.sub(r' ; recycle :.*', '.', s)
            elif s.startswith('Toi '):
                s = re.sub(r'^Toi (\w+)', lambda m: 'Tu ' + {'tient': 'tiens', 'conquiert': 'conquiers'}.get(m[1], m[1] + 's'), s)
            out.append(s)
        return out

    # ---------------------------------------------------------------- questions
    def nom(self, g, u):
        if u is None:
            return None
        if u in g.objs:
            return g.objs[u].d.name
        for c in g.chain:
            if c.uid == u:
                return c.d.name
        return g.cdfs[u].name if 0 <= u < len(g.cdfs) else str(u)

    def lieu(self, l):
        return 'Ta base' if l == 0 else 'Base de Claude' if l == 1 else self.g.bf[l].d.name

    def question(self, g, kind, opts, it):
        src = it.d.name if hasattr(it, 'd') else it[1] if isinstance(it, tuple) and it[0] == 'tok' else g.cdfs[it[1]].name if isinstance(it, tuple) and it[0] == 'id' else None
        O = []; T = ''
        def add(lab, **k):
            O.append(dict(k, i=len(O), lab=lab))
        if kind in ('main', 'focus', 'react'):
            T = {'main': 'À toi de jouer', 'focus': 'Affrontement : veux-tu agir ?', 'react': 'Veux-tu répondre ?'}[kind]
            for a in opts:
                k = a[0]
                if k == 'play':
                    add({'fd': 'Dévoiler', 'trash': 'Jouer depuis la défausse', 'champ': 'Jouer le champion', 'hand': 'Jouer'}[a[2]], act='play', card=a[1], nom=g.cdfs[a[1]].name, d=a[2])
                elif k == 'hide':
                    add('Cacher à ' + g.bf[a[2]].d.name, act='hide', card=a[1], nom=g.cdfs[a[1]].name, loc=a[2])
                elif k == 'move':
                    add('Aller : ' + self.lieu(a[1]), act='move', loc=a[1],
                        uids=[o.uid for o in g.objs.values() if o.ctl == 0 and o.d.typ == 'U' and not o.ex and g.canmove(o) and a[1] in g.dests(o)])
                elif k == 'equip':
                    add('Équiper', act='obj', uid=a[1], nom=g.objs[a[1]].d.name)
                elif k == 'emp':
                    add('Épuiser une unité, en redresser une' if g.objs[a[1]].d.name == 'Riven, Deserter' else 'Renforcer (Empower)', act='obj', uid=a[1], nom=g.objs[a[1]].d.name)
                elif k == 'leg':
                    add('Utiliser la Forge' if a[1] == 'forge' else 'Utiliser ta légende', act='leg', nom=g.leg[0].name)
                else:
                    add('Finir le tour' if k == 'end' else 'Passer', act='fin')
        elif kind in ('predict', 'accel', 'opt', 'repeat', 'may', 'rancon'):
            if kind == 'predict':
                T = 'Garder cette carte sur ta pioche ?'; add('Garder'); add('Recycler')
            else:
                T = {'accel': 'Payer Accelerate pour entrer prête ?', 'opt': 'Payer le coût optionnel ?', 'repeat': 'Payer Repeat ?', 'may': 'Utiliser cet effet ?', 'rancon': 'Hard Bargain : payer 2 énergies pour garder ton sort ?'}[kind]
                add('Non'); add('Oui')
        else:
            T = {'mulligan': 'Mulligan : quelle carte remettre ?', 'target': 'Choisis une cible', 'mover': 'Déplacer aussi ?', 'discard': 'Défausse une carte', 'order': 'Quelle carte piocher en premier ?',
                 'pick': 'Choisis une carte', 'snatch': 'Choisis une carte de sa main', 'cull': 'Quelle unité sacrifier ?', 'assign': f'Dégâts à répartir ({it}) : qui d’abord ?', 'loc': 'Où la jouer ?', 'tokloc': 'Où créer le jeton ?',
                 'showdown': 'Quel affrontement d’abord ?', 'trigorder': 'Quel effet d’abord ?', 'mode': 'Choisis un effet', 'spendbuff': 'Quel buff dépenser ?', 'source': 'Payer la puissance avec ?',
                 'showoff': 'Montrer une carte ?', 'sacrifice': 'Quelle unité sacrifier ?', 'fatigue': 'Quelle unité épuiser ?', 'coutequip': 'Équiper : payer comment ?'}.get(kind, 'Choisis')
            sk = ''
            if kind == 'target':
                k = len(it.tg) - 1; sk = g.tslots(it)[k].k
            for a in opts:
                if a is None:
                    add({'mulligan': 'Garder le reste', 'mover': 'C’est tout', 'target': 'Terminé', 'pick': 'Rien prendre', 'showoff': 'Ne rien montrer', 'spendbuff': 'Non'}.get(kind, 'Aucune'), act='non')
                elif kind in ('loc', 'tokloc', 'showdown') or sk in ('l', 'd'):
                    add(self.lieu(a), act='lieu', loc=a)
                elif kind == 'trigorder':
                    add(it[a].d.name, act='carte', nom=it[a].d.name)
                elif kind == 'mode':
                    add(MODES.get((it.key, a), f'Effet {a}'), act='non')
                elif kind == 'coutequip':
                    add(('Recycler une rune (1 puissance)', 'Épuiser une unité')[a], act='non')
                elif kind == 'source':
                    add({'or': 'Un jeton Gold', 'rune': 'Recycler une rune', 'legende': 'Épuiser ta légende'}[a], act='non')
                elif kind == 'showoff':
                    u = a[1][1]; x = g.objs[u].d.name if a[1][0] == 'b' else g.cdfs[u].name
                    add(x, act='carte', nom=x)
                elif isinstance(a, int):
                    x = self.nom(g, a); ob = g.objs.get(a) if a > 99999 else None
                    add(x, act='unite' if ob else 'carte', nom=x, **({'uid': a, 'moi': int(ob.ctl == 0), 'ou': self.lieu(ob.loc), 'mt': g.mt(ob) if ob.d.typ == 'U' else None} if ob else {}))
                else:
                    add(str(a), act='non')
        return dict(type=kind, titre=T, src=src, n=len(opts), opts=O)


class Relecture:
    """Relit une partie finie : à chaque choix important de l'humain, essaie les autres coups en finissant la partie avec le joueur rapide,
    la main adverse et les pioches étant tirées au hasard. Un coup n'est montré que si l'écart se confirme sur des tirages neufs."""
    N1, N2, NEUF, MAXI = 3, 7, 40, 6

    def __init__(self, txt):
        d = json.loads(txt); c = d['conf']; self.moi, self.lui = c['moi'], c['lui']; it = iter(d['ch']); self.D = []
        j = Jeu.__new__(Jeu); j.conf = c

        def note(g, p, kind, opts, x):
            r = next(it)
            if p == 0 and len(opts) > 1 and (kind in ('main', 'focus') or kind == 'react' and any(z.ctl for z in g.chain)):
                j.g = g; q = j.question(g, kind, opts, x)
                self.D.append(dict(safe=g.safe.clone(), kn=g.kn[:], since=[(-1, 0) if w and y == 'mulligan' else (a, m) for a, m, w, y in g.since], n=len(opts), r=r, tour=g.turn, kind=kind,
                                   pts=list(g.pts), lab=[self.lab(o) for o in q['opts']], contre=g.chain[-1].d.name if kind == 'react' and g.chain[-1].d else ''))
            return r
        g = Game.new(store.lists(store.job(self.moi, self.lui, d['seed'], d['first'])), d['seed'], first=d['first'], agents=[note, note]); g.keep = True; g.run()
        self.fini = list(g.pts) == list(d['pts']); self.it = self.travail()

    @staticmethod
    def lab(o):
        if o['act'] == 'move':
            return 'Aller à ' + o['lab'][8:].replace('Ta base', 'ta base')
        return o['lab'].replace('Jouer le champion', 'Jouer') + (' ' + o['nom'] if o['act'] in ('play', 'obj') else '') if o['act'] != 'hide' else f"Cacher {o['nom']} {o['lab'][7:]}"

    def joue(self, x, i, s):
        g = x['safe'].clone(); g.determinize(0, s * 7919 + 13, x['kn']); g.choices = None; g.log = None; g.keep = False
        g.script = x['since'] + [(i, x['n'])]; g.agents = [make('imite', s * 2 + 1), make('imite', s * 2 + 2)]
        try:
            g.run()
        except Exception as e:
            if str(e) != 'replay':
                raise
            return None
        return int(g.winner == 0)

    def serie(self, x, L, a, b):
        V = {i: [] for i in L}
        for s in range(a, b):
            v = [self.joue(x, i, s) for i in L]
            if None not in v:
                for i, k in zip(L, v):
                    V[i].append(k)
        return V

    def travail(self):
        D = self.D; C = []; m = lambda v: sum(v) / max(1, len(v))
        for k, x in enumerate(D):
            V = self.serie(x, range(x['n']), 0, self.N1)
            L = [x['r']] + sorted((i for i in V if i != x['r']), key=lambda i: -m(V[i]))[:2]
            for i, v in self.serie(x, L, self.N1, self.N1 + self.N2).items():
                V[i] += v
            o = max(L[1:], key=lambda i: m(V[i])); C.append((m(V[o]) - m(V[x['r']]), k, o))
            x['vu'] = m(V[x['r']]); yield .7 * (k + 1) / len(D)
        E = []; B = []; T = set()
        for e, k, o in sorted(C, reverse=True):          # un seul moment par tour : la suite du tour répète souvent la même erreur
            if e >= .15 and len(E) < self.MAXI and sum(D[z[0]]['tour'] == D[k]['tour'] for z in E) < 2:
                E.append((k, o))
        for e, k, o in sorted(C):
            if e <= -.2 and D[k]['r'] < D[k]['n'] - 1 and len(B) < 4 and D[k]['tour'] not in T:
                B.append((k, o)); T.add(D[k]['tour'])
        R = []
        for z, (k, o) in enumerate(E + B):
            x = D[k]; V = self.serie(x, [x['r'], o], 100, 100 + self.NEUF); d = [a - b for a, b in zip(V[o], V[x['r']])]
            if z >= len(E):
                d = [-a for a in d]
            pa = m(V[x['r']]); apres = [y for y in D[k + 1:] if y['tour'] == x['tour'] and x['kind'] == y['kind'] == 'main']
            if z < len(E) and apres:            # la suite réelle du tour peut valoir mieux que celle du joueur rapide : pas de fausse erreur
                y = max(apres, key=lambda y: y['vu']); pa = max(pa, m(self.serie(y, [y['r']], 200, 200 + self.NEUF)[y['r']]))
                if m(V[o]) - pa < .1:
                    yield .7 + .3 * (z + 1) / len(E + B)
                    continue
            n = len(d); a = m(d); se = (sum((y - a) ** 2 for y in d)) ** .5 / max(1, n)
            if n >= 20 and a >= .1 and a > 2 * se:
                R.append(dict(bon=int(z >= len(E)), tour=x['tour'], pts=x['pts'], joue=x['lab'][x['r']], autre=x['lab'][o], contre=x['contre'], a=round(100 * pa), b=round(100 * m(V[o]))))
            yield .7 + .3 * (z + 1) / len(E + B)
        out = []
        for b, n in ((0, 3), (1, 2)):
            vus = set()
            for r in sorted((r for r in R if r['bon'] == b), key=lambda r: -abs(r['a'] - r['b'])):
                if r['tour'] not in vus and len(vus) < n:
                    vus.add(r['tour']); out.append(r)
        self.res = sorted(out, key=lambda r: (r['bon'], r['tour'])); yield 1

    def pas(self):
        """Un petit bout de travail ; rend l'avancement, puis le résultat."""
        a = next(self.it); return json.dumps(dict(part=a, res=self.res if a == 1 and hasattr(self, 'res') else None))


MODES = {('innovator', 0): 'Créer un jeton Gold', ('innovator', 1): 'Payer 1 puissance pour piocher'}


def catalogue():
    """Texte et coût de chaque carte, et les 8 decks."""
    from riftbound.cards import TOK, PIT
    return json.dumps(dict(cartes={n: dict(typ=d.typ, E=d.E, P=d.P, M=d.M, txt=d.text) for n, d in list(CARDS.items()) + list(TOK.items()) + [(PIT.name, PIT)]},
                           decks={n: dict(legende=d['legend'], champion=d['champion'], main=d['main'], champs=d['battlefields']) for n, d in DECKS.items()}, domaines=FR))
