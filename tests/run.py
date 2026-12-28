"""Lance tous les tests en parallèle : python3 -m tests.run"""
import sys, importlib, traceback, glob, os, inspect
from multiprocessing import Pool
MODS = sorted(os.path.basename(f)[:-3] for f in glob.glob(os.path.dirname(os.path.abspath(__file__)) + '/test_*.py'))


def go(a):
    m, n = a
    try:
        getattr(importlib.import_module('tests.' + m), n)()
        return a, None
    except Exception:
        return a, traceback.format_exc()


if __name__ == '__main__':
    js = [(m, n) for m in MODS for n, f in inspect.getmembers(importlib.import_module('tests.' + m)) if n.startswith('test_')]
    with Pool(4) as p:
        r = p.map(go, js)
    bad = [x for x in r if x[1]]
    for a, e in bad:
        l = e.strip().split('\n'); print('ECHEC', a, '|', [x.strip() for x in l if 'tests/test_' in x][-1:], '|', l[-3].strip(), '|', l[-1][:300])
    print(len(r) - len(bad), 'tests réussis sur', len(r)); sys.exit(bool(bad))
