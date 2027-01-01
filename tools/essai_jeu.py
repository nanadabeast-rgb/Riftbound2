"""Essai du jeu humain contre ordinateur, avec un humain qui joue au hasard : aucune erreur, aucun secret montré, retour et reprise fidèles.
 python tools/essai_jeu.py DOSSIER_COMPILE PARTIES [niveau]"""
import sys,json,random; import os; sys.path[:0]=[sys.argv[1],os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/web']
from multiprocessing import Pool
import jeu; from riftbound import store; from riftbound.cards import CARDS,DECKS
D=sorted(DECKS)
def f(k):
    r=random.Random(k); a,b=r.choice(D),r.choice(D); J=jeu.Jeu(a,b,k,r.randrange(2),sys.argv[3] if len(sys.argv)>3 else 'rapide'); mid=[]; n=0; kinds=set()
    e=json.loads(J.suite(mid.append))
    while not e['fini']:
        q=e['question']; kinds.add(q['type']); n+=1
        assert q['n']==len(q['opts']) and n<3000,(q,n)
        # fuite : noms de la main adverse inconnus de moi
        cach={J.g.cdfs[i].name for i in J.g.hand[1] if not J.g.kn[i]&1}|{b.fd and b.fd[1]==1 and J.g.cdfs[b.fd[0]].name for b in J.g.bf[2:]}
        vis=json.dumps({x:y for x,y in e.items() if x!='journal'},ensure_ascii=False)
        if r.random()<.1 and J.pile:
            av=J.sauver(); n0=len(J.pile); e=json.loads(J.annuler()); assert len(J.pile)==n0-1; continue
        if r.random()<.05:
            s=J.sauver(); K=jeu.Jeu.reprendre(s); e2=json.loads(K.suite()); e2['retour']=e['retour']; assert e2==e,[x for x in e if e[x]!=e2[x]]; J=K
        o=r.choice(q['opts'][:-1]) if q['type'] in('main','mover') and len(q['opts'])>1 and r.random()<.8 else r.choice(q['opts'])
        e=json.loads(J.repondre(o['i'],r.sample(o['uids'],r.randint(1,len(o['uids']))) if o.get('uids') else None,mid.append))
    s=json.loads(J.sauver()); g,_=store.replay(s); assert g.pts==s['pts'] and g.over
    # journal : ce que Claude pioche, cache ou garde n'apparaît pas
    for l in e['journal']:
        if l.startswith('Claude') and ('pioche [' in l or 'Main :' in l or 'cache une carte' in l and '[' in l): raise AssertionError(l)
    return n,len(mid),e['gagne'],kinds
if __name__=='__main__':
    with Pool(4) as p: R=p.map(f,range(int(sys.argv[2])),1)
    K=set().union(*(x[3] for x in R)); print(len(R),'parties',sum(x[0] for x in R),'décisions, victoires du hasard',sum(x[2] for x in R),sorted(K))
