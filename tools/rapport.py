"""Construit le rapport à lire sur téléphone : python -m tools.rapport stats.json SORTIE.html RESUME.md [stats de la série précédente]
Les textes propres aux résultats (conseil, essais de cartes, limites) sont dans data/textes.json."""
import sys, json, os
from riftbound.engine import DECKS

N = sorted(DECKS)
CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#0b1726);--ink:light-dark(#10223a,#eaf3fb);--sky:light-dark(#4fb3e8,#134a70);--soft:light-dark(#e8f5fd,#12263d);--or:#ff7a1a;--mut:light-dark(#4a5d75,#a9bdd2);--line:light-dark(#c9dcea,#2a4260);--head:light-dark(#10223a,#fff)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}html{scroll-padding-top:20px}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}
h1,h2,h3{font-family:Outfit,Inter,sans-serif;font-weight:600;line-height:1.08;margin:0}h1{font-size:clamp(32px,6vw,52px);max-width:18ch}h2{font-size:clamp(25px,4vw,34px);margin-bottom:10px}h3{font-size:19px;margin:20px 0 6px}
section{padding:clamp(26px,4vw,52px) max(5vw,16px)}section>*{max-width:1160px;margin-inline:auto}section>p{max-width:1160px}p{margin:8px auto}p>span.t{display:block;max-width:68ch}
.top{background:var(--sky);color:var(--head)}.alt{background:var(--soft)}
.lead{font-size:18px}
.bars{display:grid;gap:9px;margin-top:22px}.b{display:grid;grid-template-columns:74px minmax(0,1fr) 104px;gap:10px;align-items:center;font-weight:600}
.b i{display:block;height:26px;position:relative;background:color-mix(in srgb,var(--bg) 40%,transparent);border-radius:4px}.b i u{position:absolute;inset:0 auto 0 0;background:var(--ink);border-radius:4px}.b.x i u{background:var(--or)}.b i s{position:absolute;top:0;bottom:0;border-left:2px dashed var(--bg);left:50%}.b em{font-style:normal;font-size:14px}
.scroll{overflow-x:auto;margin-block:12px}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:7px 8px;text-align:center;border-bottom:1px solid var(--line);white-space:nowrap}th{font-weight:600}.name{text-align:left;font-weight:600}
td.c{border:2px solid var(--bg);font-weight:600;color:#10223a}
nav{display:flex;gap:18px;overflow-x:auto;padding:12px max(5vw,16px);background:var(--soft)}nav a{flex:none;color:var(--ink);font-weight:600}
details{border-bottom:1px solid var(--line);max-width:1160px;margin-inline:auto}summary{cursor:pointer;padding:13px 0;min-height:44px;font-weight:600;font-size:17px}summary span{font-weight:400;color:var(--mut);font-size:15px}
.two{display:grid;gap:22px;grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr));padding-bottom:20px}
dl{margin:0}dt{font-weight:600;margin-top:10px}dd{margin:2px 0 0}ul{margin:4px 0;padding-left:20px}
.n{color:var(--mut);font-size:14px}
@media(max-width:600px){table{font-size:13px}.scroll .name{position:sticky;left:0;background:var(--bg)}.alt .scroll .name{background:var(--soft)}th,td{padding:6px}.b{grid-template-columns:66px minmax(0,1fr) 96px}}
"""


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def v(x, m=1):
    return '–' if not x else f'{x[0]:.0f} %' + (f' <span class="n">± {x[1]:.0f}</span>' if m else '')


def color(p):
    """Orange : défavorable ; bleu : favorable ; blanc cassé au milieu."""
    t = max(-1, min(1, (p - 50) / 32)); a = (255, 150, 80) if t < 0 else (88, 178, 232); m = (243, 243, 240)
    return '#%02x%02x%02x' % tuple(round(m[i] + (a[i] - m[i]) * abs(t)) for i in range(3))


def grid(get):
    h = '<div class="scroll"><table><tr><th class="name">contre</th>' + ''.join(f'<th>{esc(b)}</th>' for b in N) + '</tr>'
    for a in N:
        h += f'<tr><td class="name">{esc(a)}</td>' + ''.join('<td></td>' if a == b or not get(a, b) else f'<td class="c" style="background:{color(get(a, b)[0])}">{get(a, b)[0]:.0f}</td>' for b in N) + '</tr>'
    return h + '</table></div>'


def table(head, rows, k=1):
    return '<div class="scroll"><table><tr>' + ''.join(f'<th{" class=name" if i < k else ""}>{x}</th>' for i, x in enumerate(head)) + '</tr>' + ''.join(
        '<tr>' + ''.join(f'<td{" class=name" if i < k else ""}>{x}</td>' for i, x in enumerate(r)) + '</tr>' for r in rows) + '</table></div>'


def hand(m, s):
    """Mulligan : cartes à garder / à rendre."""
    l = sorted(m['mull'][s].items(), key=lambda t: -t[1]); g = [f'{c} ({x:+.0f})' for c, x in l if x >= 2][:6]; r = [f'{c} ({x:+.0f})' for c, x in l[::-1] if x <= -2][:6]
    return f'<b>garder</b> {esc(", ".join(g) or "rien de spécial")} ; <b>rendre</b> {esc(", ".join(r) or "rien de spécial")}'


def plan(p):
    o, i = {}, {}
    for a, b in p:
        o[a] = o.get(a, 0) + 1; i[b] = i.get(b, 0) + 1
    f = lambda d: ', '.join(f'{n} {c}' for c, n in d.items())
    return f'<b>sortir</b> {esc(f(o))} ; <b>entrer</b> {esc(f(i))}' if p else 'aucun changement (aucun essai n\'a gagné plus)'


def cote(S, side, a, b):
    m = S['match'][f'{a}|{b}']
    return f'''<div><h3>Si vous jouez {esc(a)}</h3><dl>
<dt>Victoires</dt><dd>1 manche : {v(m['bo1'])} (premier {v(m['premier'], 0)}, second {v(m['second'], 0)}) ; 2 manches gagnantes : {v(m['bo3'])}</dd>
<dt>Cartes clés</dt><dd>{esc(', '.join(c for c, _ in m['cles']))}. <span class="n">Les moins utiles : {esc(', '.join(c for c, _ in m['faibles']))}</span></dd>
<dt>Mulligan, vous commencez</dt><dd>{hand(m, '1')}</dd><dt>Mulligan, vous êtes second</dt><dd>{hand(m, '0')}</dd>
<dt>Meilleures mains</dt><dd>{esc(' ; '.join(' + '.join(p) + f' ({x:+.0f})' for x, p in m['best']))}</dd>
<dt>Pires mains</dt><dd>{esc(' ; '.join(' + '.join(p) + f' ({x:+.0f})' for x, p in m['worst']))}</dd>
<dt>Erreurs à éviter</dt><dd><ul>{''.join(f'<li>{esc(s)} <span class="n">(tentation dans {n} % des parties, environ {g:.0f} points perdus)</span></li>' for s, n, g in m['erreurs'])}</ul></dd>
<dt>Side après la 1re manche</dt><dd>{plan(side.get(a, {}).get(b, []))}</dd></dl></div>'''


def ecart(a, b):
    """Différence b - a, marge et verdict."""
    d = b[0] - a[0]; e = (a[1] ** 2 + b[1] ** 2) ** .5
    return d, e, 'hausse' if d > e else 'baisse' if d < -e else 'pareil'


def avant(S, S1, rk, T):
    """Comparaison avec la première série."""
    D, E = S['decks'], S1['decks']; k1 = sorted(N, key=lambda d: -E[d]['bo1'][0]); rows = []
    f = lambda x: f'{x[0]:+.1f} <span class="n">± {x[1]:.1f}</span>'.replace('.', ',')
    for d in rk:
        x = ecart(E[d]['bo1'], D[d]['bo1']); y = ecart(E[d]['bo3'], D[d]['bo3'])
        rows.append([esc(d), f'{k1.index(d) + 1} → {rk.index(d) + 1}', v(E[d]['bo1']), v(D[d]['bo1']), f(x), x[2], v(E[d]['bo3']), v(D[d]['bo3']), f(y), y[2],
                     f"{E[d]['premier'][0]:.0f} → {D[d]['premier'][0]:.0f} %", f"{E[d]['second'][0]:.0f} → {D[d]['second'][0]:.0f} %"])
    h = f'<section id="avant" class="alt"><h2>Avant et après</h2>{T["avant"]}<h3>Par deck</h3>' + table(
        ['deck', 'rang', '1 manche avant', 'après', 'écart', 'verdict', '2 manches gagnantes avant', 'après', 'écart', 'verdict', 'en premier', 'en second'], rows)
    L = []
    for i, a in enumerate(N):
        for b in N[i + 1:]:
            m, n = S1['match'][f'{a}|{b}']['bo1'], S['match'][f'{a}|{b}']['bo1']; L.append((a, b, m, n, ecart(m, n)))
    L.sort(key=lambda t: -abs(t[4][0]))
    k = sum(t[4][2] != 'pareil' for t in L)
    h += f'<h3>Les 28 matchups en une manche, du plus grand changement au plus petit</h3><p><span class="t">{k} matchups sur 28 changent de plus que leur marge. Avec 28 comparaisons, un ou deux peuvent dépasser la marge par simple hasard.</span></p>' + table(
        ['matchup', 'avant', 'après', 'écart', 'verdict'], [[f'{esc(a)} – {esc(b)}', v(m), v(n), f(x), x[2]] for a, b, m, n, x in L])
    g = [('Parties en une manche', S1['n1'], S['n1']), ('Matchs en deux manches gagnantes', S1['n3'], S['n3']), ('Victoires du joueur qui commence', v(S1['premier']), v(S['premier'])),
         ('Tours par partie', S1['tours'], S['tours']), ('Matchs allant à la 3e manche', f"{S1['long3']} %", f"{S['long3']} %"),
         ('Victoires du premier à 5 points', v(S1['tete']['5']), v(S['tete']['5']))]
    return h + '<h3>Vue générale</h3>' + table(['', 'première série', 'deuxième série'], [[a, str(b).replace('.', ',') if isinstance(b, float) else b, str(c).replace('.', ',') if isinstance(c, float) else c] for a, b, c in g]) + '</section>'


def main(src, out, md, old=None):
    S = json.load(open(src)); T = json.load(open('data/textes.json')); side = json.load(open('data/side.json')); D = S['decks']; R = json.load(open('data/reel.json'))
    wt = {d: R['global'].get(d, [0, T['poids'].get(d, 0)])[1] for d in N}
    reel = lambda a: sum(D[a]['vs'][b][0] * wt[b] for b in N if b != a) / sum(wt[b] for b in N if b != a)
    rk = sorted(N, key=lambda d: -D[d]['bo1'][0]); H = []; w = H.append
    w(f'''<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Rapport decks Riftbound</title>
<meta name="claude:search" content="Rapport en français d'un simulateur de parties Riftbound entre huit decks : classement, tableau des matchups, mulligan, cartes clés, erreurs à éviter, side et conseil de deck. Se lit de haut en bas, avec une fiche à ouvrir par matchup. Fond blanc et bandeaux bleu ciel.">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Outfit:wght@600&display=swap" rel="stylesheet"><style>{CSS}</style></head><body>
<section class="top"><h1>{esc(T['titre'])}</h1><p class="lead"><span class="t">{esc(T['chapeau'])}</span></p><div class="bars">''')
    for d in rk:
        x = D[d]['bo1']; w(f'<div class="b{" x" if d == T["deck"] else ""}"><span>{esc(d)}</span><i><u style="width:{x[0]}%"></u><s></s></i><em>{x[0]:.0f} % ± {x[1]:.0f}</em></div>')
    w(f'''</div><p>Victoires en une manche, moyenne contre les 7 autres decks. Le trait marque 50 %. « ± » est la marge d'erreur : deux decks plus proches que leur marge sont à égalité.</p></section>
<nav><a href="#conseil">Conseil</a><a href="#tout">Tableau complet</a><a href="#matchs">Matchups</a>{'<a href="#avant">Avant et après</a>' if old else ''}<a href="#fiches">Fiches</a><a href="#lecons">Leçons</a><a href="#cartes">Cartes</a><a href="#reel">Vrais tournois</a><a href="#limites">Limites</a></nav>
<section id="conseil"><h2>{esc(T['conseil_titre'])}</h2>{T['conseil']}</section>''')
    S1 = json.load(open(old)) if old else None
    w('<section id="tout" class="alt"><h2>Tableau récapitulatif</h2>')
    rows = []
    for d in rk:
        z = D[d]; mi = min(z['vs'], key=lambda o: z['vs'][o][0]); ma = max(z['vs'], key=lambda o: z['vs'][o][0])
        rows.append([esc(d), v(z['bo1']), v(z['bo3']), f'{reel(d):.0f} %', v(z['premier']), v(z['second']), f'{esc(ma)} {z["max"]:.0f} %', f'{esc(mi)} {z["min"]:.0f} %', f'{z["vide"][0]:.0f} %',
                     f'{v(z["vide"][1], 0)} / {v(z["vide"][2], 0)}', z['tours'], f'{z["rapide"]} %', f'{z["ecrase"]} %', f'{z["serre"]} %', str(z['mull']).replace('.', ',')])
    w(table(['deck', '1 manche', '2 manches gagnantes', 'terrain réel*', 'en premier', 'en second', 'meilleur matchup', 'pire matchup', 'mains sans début', 'victoires avec / sans début', 'tours', 'victoires en 10 tours ou moins', 'défaites écrasantes', 'parties serrées', 'cartes rendues'], rows))
    w(f'''<p class="n">{S['n1']} parties en une manche et {S['n3']} matchs en deux manches gagnantes. « Mains sans début » : après le mulligan, aucune unité ni équipement à 3 énergies ou moins. « Défaite écrasante » : perdue de 5 points ou plus. « Serrée » : 1 point d'écart. Les tours comptent ceux des deux joueurs.<br>* Moyenne pondérée par la fréquence de chaque deck dans les tournois récents ; {esc(T['terrain'])}</p>''')
    A = S['premier']; te = S['tete']
    w(f'''<h3>Ce qui vaut pour tous les decks</h3><ul><li>Le joueur qui commence gagne <b>{v(A)}</b> des parties. En tournoi, le perdant de la manche choisit : prenez toujours la première place.</li>
<li>Le premier à 3 points gagne {v(te['3'], 0)} des parties, le premier à 5 points {v(te['5'], 0)}, le premier à 6 points {v(te['6'], 0)}.</li><li>Une partie dure en moyenne {str(S['tours']).replace('.', ',')} tours. {S['long3']} % des matchs vont jusqu'à la 3e manche.</li></ul></section>''')
    w(f'<section id="matchs"><h2>Qui bat qui</h2><p>Lire en ligne : pourcentage de victoire du deck de gauche. Bleu favorable, orange défavorable. Marge sur chaque case : environ ± {D[N[0]]["vs"][N[1]][1]:.0f} points.</p><h3>Une manche</h3>' + grid(lambda a, b: S['match'][f'{a}|{b}']['bo1']))
    w(f'<h3>Deux manches gagnantes, avec side</h3>{grid(lambda a, b: S["match"][f"{a}|{b}"]["bo3"])}<p class="n">Marge : environ ± {(S["match"][f"{N[0]}|{N[1]}"]["bo3"] or [0, 0])[1]:.0f} points par case.</p></section>')
    if S1:
        w(avant(S, S1, rk, T))
    w('<section id="fiches"' + ('' if S1 else ' class="alt"') + '><h2>Une fiche par matchup</h2><p><span class="t">Touchez un matchup pour l\'ouvrir. Les nombres entre parenthèses sont des points de victoire gagnés ou perdus. « Mains » : deux cartes gardées ensemble au départ.</span></p>')
    for i, a in enumerate(N):
        for b in N[i + 1:]:
            m = S['match'][f'{a}|{b}']['bo1']; w(f'<details><summary>{esc(a)} – {esc(b)} <span>{m[0]:.0f} – {100 - m[0]:.0f}</span></summary><div class="two">{cote(S, side, a, b)}{cote(S, side, b, a)}</div></details>')
    w(f'</section><section id="lecons"{' class="alt"' if S1 else ''}><h2>Les erreurs qui donnent la partie</h2>{T["lecons"]}<h3>Par deck, les tentations les plus coûteuses</h3>')
    for d in rk:
        w(f'<details><summary>{esc(d)}</summary><ul>' + ''.join(f'<li>{esc(s)} <span class="n">({n} % des parties, environ {g:.0f} points)</span></li>' for s, n, g in D[d]['erreurs']) + '</ul></details>')
    w('</section><section id="cartes"' + ('' if S1 else ' class="alt"') + '><h2>Cartes utiles et inutiles</h2><p><span class="t">Points de victoire gagnés pour chaque exemplaire mis dans le deck, mesurés sur 196 000 parties rapides avec des listes tirées au hasard. (side) : carte du side.</span></p>')
    for d in rk:
        l = sorted(D[d]['valeurs'].items(), key=lambda t: -t[1][0]); f = lambda q: ', '.join(f'{c}{"" if c in DECKS[d]["main"] else " (side)"} {x:+.1f}'.replace('.', ',') for c, (x, _) in q)
        w(f'<details><summary>{esc(d)}</summary><p><b>Les plus utiles :</b> {esc(f(l[:7]))}</p><p><b>Les moins utiles :</b> {esc(f(l[::-1][:7]))}</p></details>')
    w('</section><section id="reel"' + (' class="alt"' if S1 else '') + '><h2>Comparaison avec les vrais tournois</h2>')
    rows = []; ok = 0
    for a, b, p, n in R['matchs']:
        s1 = S['match'][f'{a}|{b}']['bo1']; s = S['match'][f'{a}|{b}']['bo3']; mr = 98 / n ** .5 if n else None; k = abs(s[0] - p) <= ((mr or 12) ** 2 + s[1] ** 2) ** .5; ok += k
        rows.append([f'{esc(a)} – {esc(b)}', f'{s1[0]:.0f} %', f'{s[0]:.0f} %', f'{p} %' + (f' <span class="n">± {mr:.0f}</span>' if mr else ''), n or '?', 'proche' if k else 'écart'])
    w(f'<p><span class="t">Résultats réels : guides de <a href="https://riftbound.gg/">riftbound.gg</a>, lus le 27 décembre 2026. Le verdict compare le réel avec la simulation en deux manches gagnantes. {ok} matchups sur {len(rows)} sont dans la marge d\'erreur ; cette marge est large, car il y a peu de matchs réels.</span></p>' + table(['matchup', '1 manche', '2 manches gagnantes', 'réel', 'matchs réels', 'verdict'], rows) + T['reel'] + '</section>')
    w(f'<section id="limites"{'' if S1 else ' class="alt"'}><h2>Limites et erreurs connues</h2>{T["limites"]}</section></body></html>')
    open(out, 'w', encoding='utf8').write(''.join(H))
    L = ['# Rapport : résumé', '', T['titre'], '', T['chapeau'], '', '| deck | 1 manche | 2 manches gagnantes | premier | second | pire matchup | mains sans début |', '|---|---|---|---|---|---|---|']
    q = lambda x: f'{x[0]:.0f} % ± {x[1]:.0f}' if x else '–'
    for d in rk:
        z = D[d]; mi = min(z['vs'], key=lambda o: z['vs'][o][0]); L.append(f'| {d} | {q(z["bo1"])} | {q(z["bo3"])} | {q(z["premier"])} | {q(z["second"])} | {mi} {z["min"]:.0f} % | {z["vide"][0]:.0f} % |')
    L += ['', '## Une manche (ligne contre colonne)', '', '| | ' + ' | '.join(N) + ' |', '|---' * 9 + '|'] + [f'| {a} | ' + ' | '.join('–' if a == b else f'{S["match"][f"{a}|{b}"]["bo1"][0]:.0f}' for b in N) + ' |' for a in N]
    L += ['', 'Rapport complet : `RAPPORT.html` (à ouvrir dans un navigateur).']
    open(md, 'w', encoding='utf8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:5])
