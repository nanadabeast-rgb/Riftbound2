"""Télécharge les images officielles des cartes pour la page jouable (non versées dans le dépôt).
 python -m tools.images DOSSIER"""
import json,re,urllib.request,io,os,sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/data/'; c=json.load(open(R+'cards.json')); f=json.load(open(R+'cards_full.json')); by={x['cardCode']:x for x in f}
U={n:by[x['cardCode']]['imageUrl'] for n,x in c.items()}
for t in ('Recruit','Sprite','Bird','Gold','Baron Pit','Sand Soldier','Mech','Tentacle'):
    l=[x for x in f if x['name'].split(' //')[0]==t or x['fullName'].startswith(t)]
    if l: U[t]=l[0]['imageUrl']
    else: print(t,[x['fullName'] for x in f if t in x['fullName'] and ('-t' in x['cardCode'] or x['cardType']=='Token')][:5])
D=sys.argv[1]; os.makedirs(D,exist_ok=True); slug=lambda n:re.sub('[^a-z0-9]+','-',n.lower().replace("'",'')).strip('-')
def g(x):
    n,u=x; p=f'{D}/{slug(n)}.webp'
    if not os.path.exists(p):
        for k in range(3):
            try: b=urllib.request.urlopen(urllib.request.Request(u+'?w=480&fm=png',headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read(); break
            except Exception as e: err=e; b=None
        if not b: return n,str(err)
        i=Image.open(io.BytesIO(b)).convert('RGB')
        if c.get(n,{}).get('cardType')=='Battlefield' and i.size[0]<i.size[1]: i=i.rotate(-90,expand=True)
        i.thumbnail((620,620)); i.save(p,'WEBP',quality=72,method=6)
    return n,Image.open(p).size
with ThreadPoolExecutor(8) as e: L=list(e.map(g,U.items()))
print(len(L),[x for x in L if isinstance(x[1],str)][:5],set(x[1] for x in L))
