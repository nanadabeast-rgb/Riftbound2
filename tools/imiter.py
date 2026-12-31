"""Apprend à imiter le joueur avancé (data/imite.json) sur ses parties enregistrées. Il faut scipy et numpy, pour cet outil seulement.
 python -m tools.imiter SORTIE FICHIER.jsonl.gz [nombre de parties]
Pour chaque décision : les mots de chaque coup (riftbound/imite.py), la note du joueur simple et le coup du joueur avancé."""
import sys, json, gzip, time, array
from multiprocessing import Pool
import numpy as np, scipy.sparse as sp
from scipy.optimize import minimize
from riftbound import store, imite as I
from riftbound.engine import Game
from riftbound.policy import Simple


def f(r):
    out=[]; it=iter(r['ch']); P=[Simple(1),Simple(2)]
    def ag(g,p,k,o,x):
        c=next(it)
        if k in('main','focus','react') and len(o)>1 and not (k=='react' and g.chain[-1].ctl==p):
            P[p].sc=None; b=P[p](g,p,k,o,x); s=P[p].sc
            if s and len(s)==len(o): out.append((k,I.traits(g,p,k,o,s),[round(z,2) for z in s],c,b,r['seed']))
        return c
    try:
        g=Game.new(store.lists(r),r['seed'],first=r['first'],bfs=r['bfs'],agents=[ag,ag]); g.run()
        return out if g.pts==r['pts'] else []
    except StopIteration: return []


def lire(fichier, nb):
    t=time.time(); R=[json.loads(l) for l in gzip.open(fichier,'rt')][:nb]
    V={}; G={k:([],[],[],[],[],[]) for k in('main','focus','react')}; n=0
    H={k:dict(idx=array.array('i'),ptr=array.array('q',[0]),s=array.array('f'),grp=array.array('q',[0]),c=array.array('i'),b=array.array('i'),seed=array.array('i')) for k in G}
    with Pool(4) as p:
        for o in p.imap_unordered(f,R,16):
            n+=not o
            for k,L,s,c,b,sd in o:
                h=H[k]
                for kk in L:
                    for w in kk: h['idx'].append(V.setdefault(k[0]+w,len(V)))
                    h['ptr'].append(len(h['idx']))
                h['s'].extend(s); h['grp'].append(len(h['s'])); h['c'].append(c); h['b'].append(b); h['seed'].append(sd)
    print(len(R), 'parties lues,', len(V), 'mots')
    return {k+'_'+a:np.array(x) for k,h in H.items() for a,x in h.items()}, V


def apprendre(Z, V, lam=3, mn=60):
    inv=[None]*len(V); out={}
    for k,i in V.items(): inv[i]=k
    for k in ('main','focus','react'):
        t=time.time(); idx=Z[k+'_idx']; ptr=Z[k+'_ptr']; s=Z[k+'_s']; grp=Z[k+'_grp']; c=Z[k+'_c']; b=Z[k+'_b']; sd=Z[k+'_seed']
        cnt=np.bincount(idx,minlength=len(V)); ok=cnt>=mn; new=np.cumsum(ok)-1; keep=ok[idx]; rows=np.repeat(np.arange(len(s)),np.diff(ptr))
        M=sp.csr_matrix((np.ones(keep.sum(),np.float32),(rows[keep],new[idx[keep]])),shape=(len(s),int(ok.sum()))); names=[inv[i][1:] for i in np.flatnonzero(ok)]
        del rows,keep
        x0=np.where(s>=-8,np.clip(s,-8,30),0).astype(np.float32); g=np.repeat(np.arange(len(c)),np.diff(grp)); ch=grp[:-1]+c; te=(sd%10==0); tr=~te
        wt=tr.astype(np.float32); y=np.zeros(len(s),np.float32); y[ch]=1; gw=wt[g]; MT=M.T.tocsr()
        def soft(z):
            m=np.maximum.reduceat(z,grp[:-1]); e=np.exp(z-m[g]); q=np.add.reduceat(e,grp[:-1]); return e/q[g], z-m[g]-np.log(q)[g]
        def fg(w):
            z=M@w[1:].astype(np.float32)+w[0]*x0; p,l=soft(z); r=(p-y)*gw
            return float(-(l[ch]*wt).sum()+lam/2*(w[1:]**2).sum()), np.concatenate([[float((r*x0).sum())],MT@r+lam*w[1:]]).astype(float)
        w=np.zeros(M.shape[1]+1); w[0]=.5
        w=minimize(fg,w,jac=True,method='L-BFGS-B',options=dict(maxiter=120,maxcor=8)).x
        z=M@w[1:].astype(np.float32)+w[0]*x0; p,l=soft(z); mx=np.maximum.reduceat(z,grp[:-1]); top=np.zeros(len(c),bool); np.logical_or.at(top,g[z>=mx[g]],np.zeros(1,bool)) if 0 else None
        good=z[ch]>=mx-1e-6
        print(k,len(c),'décisions',len(names),'mots | accord test : simple %.3f imité %.3f | perte %.3f | poids note %.3f'%((b==c)[te].mean(),good[te].mean(),-l[ch][te].mean(),w[0]),round(time.time()-t),'s',flush=True)
        out[k]={n:round(float(v),3) for n,v in zip(names,w[1:]) if abs(v)>=.01}; out['a_'+k]=round(float(w[0]),4); out['z_'+k]=1.0
    return out


if __name__ == '__main__':
    Z, V = lire(sys.argv[2], int((sys.argv[3:4] or [10 ** 9])[0]))
    json.dump(apprendre(Z, V), open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
