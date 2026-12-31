"""Apprend l'estimation à arbres (data/arbres.json) sur des parties enregistrées. Il faut lightgbm, scipy et numpy, pour cet outil seulement.
 python -m tools.arbres SORTIE FICHIER...     (parties .jsonl ou .jsonl.gz ; test : graines multiples de 10)
Une position par tour, au début de la phase principale ; réponse à prédire : qui a gagné."""
import sys, json, gzip
from multiprocessing import Pool
from collections import Counter
import numpy as np, scipy.sparse as sp, lightgbm as lgb
from riftbound import store
from riftbound.engine import Game
from riftbound.value import feats, cards, NAMES

EX=('c:','d:','q:','r:','s:','tour')
DK=['Azir','Diana','Draven','Fiora',"Kai'Sa",'Kennen',"Rek'Sai",'Vex']
def mat(D,K=None):
    if K is None:
        C=Counter(k for d in D for k in d[3] if not k.startswith(EX)); K=sorted(k for k,n in C.items() if n>=100)
    ix={k:i for i,k in enumerate(K)}; r=[];c=[];v=[]
    for i,d in enumerate(D):
        for k,z in d[3].items():
            j=ix.get(k)
            if j is not None: r.append(i);c.append(j);v.append(z)
    X=np.array([d[2] for d in D],dtype=np.float32); me=np.array([[d[0]==k for k in DK] for d in D],dtype=np.float32)
    return sp.hstack([sp.csr_matrix(X),sp.csr_matrix((v,(r,c)),shape=(len(D),len(K)),dtype=np.float32),sp.csr_matrix(me)]).tocsr(),NAMES+K+['moi:'+k for k in DK]
def ll(p,Y): return round(float(-np.log(np.clip(np.where(Y==1,p,1-p),.02,.98)).mean()),4)
def export(m,K,out):
    J=m.dump_model(); F=[];T=[];L=[];R=[];V=[];S=[]
    def add(n):
        i=len(F); F.append(-1);T.append(0.);L.append(0);R.append(0);V.append(0.)
        if 'leaf_value' in n: V[i]=round(n['leaf_value'],5); return i
        F[i]=n['split_feature'];T[i]=round(float(n['threshold']),6);L[i]=add(n['left_child']);R[i]=add(n['right_child']); return i
    for t in J['tree_info']: S.append(add(t['tree_structure']))
    json.dump({'arbres':{'noms':K,'f':F,'t':T,'g':L,'d':R,'v':V,'racines':S}},open(out,'w'),ensure_ascii=False,separators=(',',':'))
def train(G,Y,n,lv,lr,w=None): return lgb.train(dict(objective='binary',learning_rate=lr,num_leaves=lv,min_data_in_leaf=150,feature_fraction=.3,bagging_fraction=.7,bagging_freq=1,verbose=-1,num_threads=4,lambda_l2=10),lgb.Dataset(G,Y,weight=w),n)


def f(r):
    try:
        g=Game.new(store.lists(r),r['seed'],first=r['first'],bfs=r['bfs']); g.script=list(zip(r['ch'],r['n'])); out=[]; t=0; nm=(r['a'],r['b'])
        while not g.over:
            if g.turn>t and g.ph==5 and not g.chain and not g.newtr and not g.sd:
                t=g.turn; p=g.tp; c=cards(g,p); out.append((nm[p],nm[1-p],[float(x) for x in feats(g,p)],c,p))
            g.step()
        if g.pts!=r['pts'] or g.winner!=r['w'] or g.winner<0: return []
        return [(d,e,x,c,int(p==g.winner),r['seed']) for d,e,x,c,p in out]
    except Exception as e: return []
def rows(fs):
    for x in fs:
        o=gzip.open(x,'rt') if x.endswith('gz') else open(x)
        for l in o:
            r=json.loads(l)
            if 'games' in r: continue
            yield r


if __name__ == '__main__':
    out, *fs = sys.argv[1:]; D = []; src = []
    with Pool(4) as p:
        for i, x in enumerate(fs):
            for d in p.imap_unordered(f, rows([x]), 32):
                D += d; src += [i] * len(d)
    G, K = mat(D); Y = np.array([d[4] for d in D]); te = np.array([d[5] % 10 == 0 for d in D]); src = np.array(src)
    m = train(G[~te], Y[~te], 700, 31, .04); p = m.predict(G)
    print(len(D), 'positions ; perte sur le test, par fichier', [ll(p[te & (src == i)], Y[te & (src == i)]) for i in range(len(fs))])
    export(m, K, out)
