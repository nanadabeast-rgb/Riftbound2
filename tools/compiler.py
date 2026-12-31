"""Fabrique une copie compilée du simulateur, plus rapide, dans un autre dossier (Cython nécessaire).
Les règles et les joueurs sont les mêmes fichiers ; seuls des types sont ajoutés. Vérifier ensuite avec tools/verifier.py.
 python -m tools.compiler DOSSIER"""
import glob, os, re, shutil, subprocess, sys
from riftbound.engine import Game, Obj, BF, Item, SD, S, T, DECKS
from riftbound.cards import D
from riftbound.agents import make

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODS = ('cards', 'engine', 'effects', 'imite', 'policy', 'value', 'search')

ARG = {k: 'int ' for k in ('p', 'l', 'loc', 'E', 'pc', 'mask', 'pa', 'spell', 'noshield', 'combat', 'k', 'mode', 'hloc', 'id', 'ctl')}
ARG.update(o='Obj ', it='Item ')
RET = {'mt': 'int', 'payable': 'bint', 'timing': 'bint', 'isbf': 'bint', 'neutral': 'bint', 'okobj': 'bint', 'afford': 'bint', 'can_finish': 'bint',
       'playable': 'bint', 'deflcost': 'int', 'uniq': 'list', 'mk0': 'Item', 'clone': 'Game', 'acts': 'list', 'canmove': 'bint', 'has': 'bint', 'cost': 'tuple'}
LOC = {'payable': 'r=list, x=list, w=list, have=cython.int, n=cython.int, uni=cython.int, good=cython.int, other=cython.int, i=cython.int, q=cython.int',
       'mt': 'd=D, p=cython.int, loc=cython.int, m=cython.int, e=Obj, b=str', 'cleanup': 'ch=cython.int, p=cython.int, sd=SD, l=cython.int, oc=cython.int, b=BF, m=cython.int, occ=dict',
       'roles': 'sd=SD, r=cython.int', 'okobj': 'd=D', 'uniq': 'd=D', 'deflcost': 'n=cython.int, p=cython.int, u=cython.int',
       'acts': 'np=cython.int, l=cython.int, c=cython.int', 'clone': 'n=Game', 'mk0': 'it=Item', 'can_finish': 's=S'}


def pxd(out):
    g = Game.new([DECKS['Azir'], DECKS['Vex']], 1, agents=[make('simple', 1), make('simple', 2)]); g.run()
    att = sorted(set(vars(g)) | {'par', 'soi', 'plan', 'agents', 'log', 'choices', 'script', 'keep', 'safe', 'since', 'stop', 'sd'})
    typ = {'objs': 'dict', **{k: 'list' for k in ('hand', 'deck', 'trash', 'cdef', 'kn', 'bf', 'chain', 'newtr', 'pts', 'rdy', 'exh', 'leg', 'own', 'champ', 'xp', 'pen', 'ppw')},
           **{k: 'int' for k in ('turn', 'tp', 'first', 'ph', 'prio', 'passes', 'chst', 'ev', 'nuid', 'over', 'winner', 'decree')}}
    ob = {k: 'int' for k in Obj.__slots__}; ob.update(d='D', eq='object', mighty='bint')
    def cls(n, a, t):
        return f'cdef class {n}:\n' + ''.join(f'    cdef public {t.get(k, "object")} {k}\n' for k in a)
    open(out + '/riftbound/cards.pxd', 'w').write(cls('D', D.__slots__, {'name': 'str', 'typ': 'str', 'tr': 'dict'}))
    src = open(ICI + '/riftbound/engine.py').read(); m = ''
    for f, a in re.findall(r'\n    def (bfl|mt|has|alone|cleanup|acts|payable|cost|afford|cands|okobj|can_finish|uniq|mk0|timing|clone|canmove|dests|isbf|neutral|deflcost|roles)\(self(.*?)\):', src):
        a = [x.strip().split('=') for x in a.split(',') if x.strip()]
        m += f'    cpdef {RET.get(f, "")} {f}(self' + ''.join(', ' + ARG.get(x[0], '') + x[0] + ('=*' if len(x) > 1 else '') for x in a) + ')\n'
    open(out + '/riftbound/engine.pxd', 'w').write(
        'from riftbound.cards cimport D\n' + ''.join(cls(c.__name__, c.__slots__, t) for c, t in (
            (S, {}), (T, {}), (Obj, ob), (BF, {'d': 'D'}), (Item, {'d': 'D'}), (SD, {k: 'int' for k in SD.__slots__ if k != 'st'})))
        + cls('Game', att, typ) + m)


def types(s, mod):
    """Ajoute les types aux fonctions qui reçoivent une partie g ou parcourent des unités o."""
    if mod in ('cards', 'engine'):
        head = 'import cython\n'
    else:
        head = 'import cython\nfrom cython.cimports.riftbound.engine import Game, Obj\n'
        s = re.sub(r'(\n *def \w+\((?:self, )?)g(?=[,)])', r'\1g: Game', s)
    s = s.replace('((0, 1) if two and i < N - 1 else (0,))', '([0, 1] if two and i < N - 1 else [0])')
    s = re.sub(r'(?<=self\.)T\(|(?<=g\.)T\(|(?<=def )T\(', 'T_(', s)
    s = s.replace('            setattr(s, a, 0)', "            if a not in ('name', 'typ', 'tr'):\n                setattr(s, a, 0)")
    s = s.replace('in self.bfl()', 'in range(2, len(self.bf))').replace('in g.bfl()', 'in range(2, len(g.bf))')
    if mod == 'engine':
        s = s.replace('from .cards import', 'from cython.cimports.riftbound.cards import D\nfrom .cards import')
    if mod != 'cards':
        L = s.split('\n'); out = []
        for i, l in enumerate(L):
            k = re.match(r'( *)def (\w+)\((.*)', l)
            if k and k[2] not in ('mulligan',):
                j = i + 1
                while j < len(L) and (not L[j].strip() or L[j].startswith(k[1] + ' ')):
                    j += 1
                b = '\n'.join(L[i + 1:j])
                par = re.split(r'[(,)]', l)
                if not any(x.strip().split('=')[0] == 'o' for x in par) and re.search(r'^\s+(for o in \S*(objs\.values\(\)|units\(.*\))|o = \S*objs\[)', b, re.M) \
                        and not re.search(r'\bo\[\d|for o in (?!\S*(objs\.values|units))|for \w+, o |lambda.*\bo\b|l != o\.loc|, o in ', b):
                    out.append(f'{k[1]}@cython.locals(o=Obj)')
            if k and mod == 'engine' and LOC.get(k[2]):
                out.append(f'{k[1]}@cython.locals({LOC[k[2]]})')
            out.append(l)
        s = '\n'.join(out)
    d = s.index('"""', 3) + 3 if s.startswith('"""') else 0
    return s[:d] + '\n' + head + s[d:]


def main(out):
    os.makedirs(out, exist_ok=True)
    for x in ('riftbound', 'data', 'tools', 'tests'):
        shutil.rmtree(f'{out}/{x}', ignore_errors=True); shutil.copytree(f'{ICI}/{x}', f'{out}/{x}', ignore=shutil.ignore_patterns('__pycache__'))
    pxd(out)
    for x in glob.glob(out + '/*/*.p*'):          # « cdef » est un mot réservé de Cython
        if not x.endswith('compiler.py'):
            t = open(x).read(); t = re.sub(r'\bcdef\b(?! (class|public))', 'cdfs', t); open(x, 'w').write(t)
    for m in MODS:
        p = f'{out}/riftbound/{m}.py'; s = types(open(p).read(), m); open(p, 'w').write(s)
    open(out + '/setup.py', 'w').write(f'''from setuptools import setup
from Cython.Build import cythonize
setup(ext_modules=cythonize([f'riftbound/{{m}}.py' for m in {MODS}], nthreads=4, compiler_directives=dict(
    language_level=3, nonecheck=True, cdivision=False, auto_pickle=False, annotation_typing=True)))
''')
    r = subprocess.run([sys.executable, 'setup.py', 'build_ext', '--inplace', '-j4'], cwd=out, capture_output=True, text=True,
                       env={**os.environ, 'CFLAGS': '-O2 -w'})
    if r.returncode:
        t = r.stdout + r.stderr; i = t.find('Error compiling'); print(t[max(0, i):][:3500] if i >= 0 else t[-3000:]); sys.exit(1)
    w = sorted(set(re.findall(r'warning: .*referenced before assignment', r.stdout + r.stderr)))
    if w:                      # variable typée lue depuis une fermeture : le calcul serait faux
        print('\n'.join(w)); sys.exit(1)
    print('compilé dans', out)


if __name__ == '__main__':
    main(sys.argv[1])
