"""Définitions de cartes : données (data/cards.json) + mots-clés. Les effets sont dans effects.py."""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMS = ['Fury', 'Calm', 'Mind', 'Body', 'Chaos', 'Order']
FR = ['Fureur', 'Calme', 'Esprit', 'Corps', 'Chaos', 'Ordre']
DI = {n: i for i, n in enumerate(DOMS)}
TYPES = {'Unit': 'U', 'Gear': 'G', 'Spell': 'S', 'Legend': 'L', 'Battlefield': 'B'}


class D:
    """Une définition de carte (immuable, partagée entre toutes les parties)."""
    __slots__ = ('name', 'typ', 'dom', 'E', 'P', 'M', 'mb', 'tags', 'token', 'text', 'effect',
                 'hidden', 'action', 'reaction', 'accel', 'assault', 'shield', 'tank', 'backline', 'deflect',
                 'ganking', 'ambush', 'temporary', 'deploy', 'equipment', 'equip', 'quick', 'weapon', 'flow',
                 'repeat', 'optcost', 'slots', 'run', 'tr', 'abil', 'mf', 'show', 'nocounter', 'nodeflect',
                 'nochoose', 'extra')

    def __init__(s, name, typ, **k):
        for a in D.__slots__:
            setattr(s, a, 0)
        s.name = name; s.typ = typ; s.tags = (); s.text = ''; s.effect = ''
        s.slots = (); s.run = None; s.tr = {}; s.abil = (); s.mf = None; s.show = None
        s.equip = s.flow = s.repeat = s.optcost = None
        for a, v in k.items():
            setattr(s, a, v)

    def __repr__(s):
        return s.name


HIDDEN = D('?', '?')
KW = {'Hidden': 'hidden', 'Action': 'action', 'Reaction': 'reaction', 'Accelerate': 'accel', 'Assault': 'assault',
      'Shield': 'shield', 'Tank': 'tank', 'Backline': 'backline', 'Deflect': 'deflect', 'Ganking': 'ganking',
      'Ambush': 'ambush', 'Temporary': 'temporary', 'Deploy': 'deploy', 'Quick-Draw': 'quick', 'Weaponmaster': 'weapon'}


def _load():
    raw = json.load(open(os.path.join(ROOT, 'data', 'cards.json'), encoding='utf8'))
    out = {}
    for n, c in raw.items():
        t = TYPES[c['cardType']]
        d = D(n, t, E=c['energy'] or 0, P=c['power'] or 0, tags=tuple(c['tags'] or ()),
              text=c['abilityEffective'] or '', effect=c.get('effectText') or '',
              dom=sum(1 << DI[x] for x in (c['domains'] or []) if x in DI))
        if t == 'U':
            d.M = c['might'] or 0
        if t == 'G':
            d.mb = c['might'] or 0
            d.equipment = int('Equipment' in d.tags)
        for line in d.text.split('\n'):
            # un mot-clé "propre" ouvre la ligne et n'est suivi que de son rappel entre parenthèses
            m = re.match(r'^\[([A-Za-z\-]+)(?: (\d+))?\]\s*(\(.*)?$', line.strip())
            if m and m[1] in KW:
                setattr(d, KW[m[1]], int(m[2] or 1))
        if d.quick:
            d.reaction = 1
        if d.reaction:
            d.action = 1
        out[n] = d
    return out


CARDS = _load()
TOK = {
    'Recruit': D('Recruit', 'U', token=1, M=1, tags=('Recruit',)),
    'Sprite': D('Sprite', 'U', token=1, M=3, tags=('Fae',), temporary=1),
    'Sand Soldier': D('Sand Soldier', 'U', token=1, M=2, tags=('Shurima',)),
    'Mech': D('Mech', 'U', token=1, M=3, tags=('Mech',)),
    'Bird': D('Bird', 'U', token=1, M=1, tags=('Bird',), deflect=1),
    'Tentacle': D('Tentacle', 'U', token=1, M=1, tags=('Bilgewater',)),
    'Gold': D('Gold', 'G', token=1),
}
PIT = D('Baron Pit', 'B', token=1, text='Units can move here from anywhere.')
DECKS = json.load(open(os.path.join(ROOT, 'data', 'decks.json'), encoding='utf8'))
