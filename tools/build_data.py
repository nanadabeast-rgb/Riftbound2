"""Lit les decks du cahier des charges et en extrait data/decks.json + data/cards.json (cartes utiles)."""
import json,re,glob,os,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec=open(glob.glob(R+'/cahier*.md')[0],encoding='utf8').read()
allc=json.load(open(R+'/data/cards_full.json',encoding='utf8'))
norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower().replace('é','e').replace('’',''))
idx={}
for c in allc:
    # les variantes (showcase, promo) ont le même texte : on garde l'impression de base, la plus récente à égalité
    k=norm(c['fullName']); old=idx.get(k)
    if old is None or (old['rarity']=='Showcase' and c['rarity']!='Showcase'): idx[k]=c
used={}; missing=[]
def get(n):
    c=idx.get(norm(n))
    if not c: missing.append(n); return n
    used[c['fullName']]=c; return c['fullName']
def lst(s):
    out={}
    for x in s.strip().rstrip('.').split(', '):
        m=re.match(r'(\d+) (.+)',x); out[get(m[2])]=out.get(get(m[2]),0)+int(m[1])
    return out
decks={}
sec=spec.split('## Decks')[1].split('## Phase 1')[0]
for b in re.split(r'\n### ',sec)[1:]:
    head,body=b.split('\n',1)
    legend=head.split(' (')[0]; f={}
    champ,runes=re.search(r'Champion : (.+?)\. Runes : (.+?)\.\n',body).groups()
    k=legend.split(',')[0]
    decks[k]=dict(legend=get(legend.split(', ',1)[1]),source=head.split(' (',1)[1].rstrip(')'),champion=get(champ),
      runes={r.split(' ')[1]:int(r.split(' ')[0]) for r in runes.split(', ')},
      battlefields=[get(x) for x in re.search(r'Terrains : (.+)\.',body)[1].split(', ')],
      main=lst(re.search(r'Deck : (.+)',body)[1]),side=lst(re.search(r'Side : (.+)',body)[1]))
# decks ajoutés depuis par le joueur (même forme que decks.json)
for k,d in json.load(open(R+'/data/decks_plus.json',encoding='utf8')).items():
    for n in [d['legend'],d['champion']]+d['battlefields']+list(d['main'])+list(d['side']): assert get(n)==n,n
    decks[k]=d
# les cartes des anciennes listes restent connues, pour relire les parties déjà sauvegardées
for v in json.load(open(R+'/data/anciens.json',encoding='utf8')).values():
    for d in v.values():
        for n in [d['legend'],d['champion']]+d['battlefields']+list(d['main'])+list(d['side']): get(n)
json.dump(decks,open(R+'/data/decks.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
keep=['cardCode','name','subtitle','fullName','domains','cardType','cardTypeLabels','tags','energy','power','might','abilityEffective','hasErrata']
cor=json.load(open(R+'/data/corrections.json',encoding='utf8'))
for n,v in cor['domains'].items(): used[n]['domains']=v
for n,v in cor['effectText'].items(): used[n]['effectText']=v
keep.append('effectText')
json.dump({n:{k:c.get(k) for k in keep} for n,c in sorted(used.items())},open(R+'/data/cards.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
if __name__=='__main__':
    for k,d in decks.items(): print(k,'main',sum(d['main'].values()),'side',sum(d['side'].values()),'runes',sum(d['runes'].values()))
    print('manquantes',missing,'uniques',len(used))
