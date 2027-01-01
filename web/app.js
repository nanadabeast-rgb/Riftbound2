{
const $ = i => document.getElementById(i), DOM = ['#ee4b3c', '#43c06d', '#4aa3ff', '#ff9a3c', '#b26bff', '#ffe066'];
const SANS = new Set(['Sand Soldier', 'Mech', 'Tentacle', '?']);
const slug = n => n.toLowerCase().replace(/'/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const esc = s => String(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const IMG = {}, url = n => IMG[slug(n)] || '', bg = n => url(n) ? `background-image:url(${url(n)})` : '';
const lire = k => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
const ecrire = (k, v) => { try { v === null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)); } catch {} };
const DECKS = { Draven: 'Glorious Executioner', Fiora: 'Grand Duelist', "Kai'Sa": 'Daughter of the Void', "Rek'Sai": 'Void Burrower', Azir: 'Emperor of the Sands', Diana: 'Scorn of the Moon', Vex: 'Gloomist', Kennen: 'Heart of the Tempest', 'Kennen Mid Range': 'Heart of the Tempest', Riven: 'The Exile' };
const nomDeck = d => d === 'Kennen' ? 'Kennen Nashor' : d;
let CONS = {};
let cat = null, conf = Object.assign({ moi: 'Draven', lui: 'Fiora', niveau: 'fort', premier: '-1', vitesse: 900 }, lire('rb-conf')), cote = 'moi';
let E = null, Q = null, file = [], anim = false, attend = false, sel = null, vuLog = 0, sauve = null, notes = [], pid = null, db = null, fini = false, relu = null;

/* ---------- accueil */
function accueil() {
  $('accueil').hidden = false; $('table').hidden = true;
  $('duel').innerHTML = ['moi', 'lui'].map(c => `<button data-c="${c}" class="${cote === c ? 'on' : ''}" style="${bg(DECKS[conf[c]])}"><span><small>${c === 'moi' ? 'Toi' : 'Claude'}</small>${esc(nomDeck(conf[c]))}</span></button>`).join('');
  $('quoi').textContent = cote === 'moi' ? 'Choisis ton deck' : 'Choisis le deck de Claude';
  $('decks').innerHTML = Object.keys(DECKS).map(d => `<button data-d="${esc(d)}" class="${conf[cote] === d ? 'on' : ''}" style="${bg(DECKS[d])}"><span>${esc(nomDeck(d))}</span></button>`).join('');
  const k = CONS[conf.moi]?.[conf.lui]; $('conseil').hidden = !k; $('conseil').textContent = `Conseils : ${nomDeck(conf.moi)} contre ${nomDeck(conf.lui)}`;
  $('niveau').value = conf.niveau; $('premier').value = conf.premier;
  const s = lire('rb-partie3'); $('reprise').hidden = !s; $('reprise').disabled = !cat;
  if (s) $('reprise').textContent = `Reprendre (${s.pts.join('-')})`;
  const b = lire('rb-bilan') || []; $('bilan').textContent = b.length ? `Tes parties finies : ${b.filter(x => x.g).length} victoire(s) sur ${b.length}.` : '';
}
$('duel').onclick = e => { const b = e.target.closest('[data-c]'); if (b) { cote = b.dataset.c; accueil(); } };
$('decks').onclick = e => { const b = e.target.closest('[data-d]'); if (b) { conf[cote] = b.dataset.d; if (cote === 'moi') cote = 'lui'; ecrire('rb-conf', conf); accueil(); } };
for (const k of ['niveau', 'premier']) $(k).onchange = e => { conf[k] = e.target.value; ecrire('rb-conf', conf); };
$('jouer').onclick = () => {
  const graine = Math.floor(Math.random() * 2 ** 31), premier = conf.premier === '-1' ? Math.floor(Math.random() * 2) : +conf.premier;
  debut(); pid = 'p' + Date.now(); ecrire('rb-suivi', { pid, notes });
  envoi({ t: 'neuve', moi: conf.moi, lui: conf.lui, niveau: conf.niveau, graine, premier });
};
$('reprise').onclick = () => { const s = lire('rb-partie3'), v = lire('rb-suivi') || {}; debut(); pid = v.pid || 'p' + Date.now(); notes = v.notes || []; envoi({ t: 'reprendre', txt: JSON.stringify(s) }); };
function debut() { E = Q = sel = null; file = []; vuLog = -1; notes = []; fini = false; $('accueil').hidden = true; $('table').hidden = false; for (const i of ['lui', 'b1', 'champs', 'b0', 'moi', 'main']) $(i).innerHTML = ''; }

/* ---------- moteur */
const W = new Worker('worker.js', { type: 'module' });
W.onerror = e => erreur('Le jeu ne démarre pas sur ce navigateur. ' + (e.message || ''));
function envoi(m) { attend = true; Q = null; sel = null; W.postMessage(m); demande(); }
W.onmessage = ({ data: d }) => {
  if (d.t === 'charge') $('charge').firstElementChild.style.transform = `scaleX(${d.part})`;
  else if (d.t === 'pret') { cat = d.catalogue; $('charge').hidden = true; $('jouer').disabled = false; $('reprise').disabled = false; }
  else if (d.t === 'etape') { file.push(d.e); defile(); }
  else if (d.t === 'etat') {
    sauve = JSON.parse(d.sauve); file.push(d.e); file[file.length - 1].bout = true; defile();
    if (sauve.fini) { ecrire('rb-partie3', null); if (!fini) { fini = true; ecrire('rb-bilan', [...(lire('rb-bilan') || []), { g: d.e.gagne, moi: conf.moi, lui: conf.lui }].slice(-200)); garder(); relu = { part: 0 }; W.postMessage({ t: 'relire', txt: d.sauve }); } }
    else ecrire('rb-partie3', sauve);
  } else if (d.t === 'relu') { relu = d; montreRelu(); }
  else if (d.t === 'erreur') { attend = false; if (d.sauve) sauve = JSON.parse(d.sauve); erreur(d.msg); }
};
function erreur(m) { feuille(`<h2>Le jeu a rencontré un problème</h2><p class="det">${esc(m)}</p><div class="act">${sauve ? '<button data-f="signaler" class="fort">Signaler à Claude</button>' : ''}<button data-f="fermer">Fermer</button></div>`); }
let garde = Promise.resolve();
function garder() {       // copie lisible par Claude, pour corriger ses erreurs
  if (!sauve) return garde; const doc = { ...sauve, conf: JSON.stringify(sauve.conf), notes: notes.slice(), quand: new Date().toISOString() }, id = pid;
  return garde = garde.then(async () => { db ??= await Promise.race([window.claude?.use ? window.claude.use('db') : null, new Promise(r => setTimeout(r, 15000, null))]); if (!db) return false; await db.doc('parties/' + id).set(doc); return true; }).catch(() => false);
}

/* ---------- déroulement animé */
const IGNORE = /^(Déclencheur|=====|.* canalise (?!.*épuisée)|Tu |-- Affrontement| *\S.* se résout|Dégâts)|pioche une carte|recycle|regarde| → [^[]*\.$/;
async function defile() {
  if (anim) return; anim = true;
  while (file.length) {
    const e = file.shift(), neuf = vuLog < 0 ? [] : e.journal.slice(Math.min(vuLog, e.journal.length)); vuLog = e.journal.length;
    dessine(e);
    const l = neuf.filter(x => !IGNORE.test(x) || /^Claude joue/.test(x));
    if (neuf.some(x => x.startsWith('=====')) && !e.fini) await banniere(e.mien ? 'À ton tour' : 'Tour de Claude', null, e.mien, .8);
    if (l.length) await banniere(l.slice(-3).join('\n'), (l.find(x => /^Claude joue/.test(x)) || '').match(/^Claude joue (.*?)(?: \(| →| sur | \+| \[)/)?.[1], !l.some(x => x.startsWith('Claude')), 1 + l.length * .25);
    if (e.bout) { attend = false; Q = e.question; sel = null; demande(); if (e.fini) bilan(e); }
  }
  anim = false; if (attend) demande();
}
function banniere(t, carte, mien, k) {
  const b = $('bandeau'); b.style.setProperty('--c', mien ? 'var(--moi)' : 'var(--lui)');
  b.innerHTML = (carte && cat.cartes[carte] && !SANS.has(carte) ? `<div class="im" style="${bg(carte)}"></div>` : '') + `<div>${esc(t).replace(/\n/g, '<br>')}</div>`; b.hidden = false;
  return new Promise(r => { const f = () => { clearTimeout(h); removeEventListener('pointerdown', f, true); b.hidden = true; r(); }; const h = setTimeout(f, conf.vitesse * k); addEventListener('pointerdown', f, true); });
}

/* ---------- plateau */
const peut = f => Q ? Q.opts.filter(f) : [];
function unite(o) {
  const a = Q && (Q.type === 'main' || Q.type === 'focus' ? false : peut(x => x.uid === o.uid).length), b = Q && Q.type === 'main' && o.moi && peut(x => x.act === 'move' && x.uids.includes(o.uid) || x.uid === o.uid).length;
  const mk = [o.stun && 'étourdie', o.role === 1 && 'attaque', o.role === 2 && 'défend', o.eq.length && 'équipée'].filter(Boolean).slice(0, 1).join('');
  return `<button class="u ${o.moi ? 'm' : ''} ${o.ex ? 'ex' : ''} ${o.typ === 'G' ? 'g' : ''} ${a || b && !sel || sel?.uids.includes(o.uid) ? 'peut' : ''}" data-u="${o.uid}" style="${bg(o.nom)}" aria-label="${esc(o.nom)}">${o.mt === null ? '' : `<span class="mt">${o.mt}</span>`}${o.dmg ? `<span class="dg">${o.dmg}</span>` : ''}${mk ? `<span class="mk">${mk}</span>` : ''}<span class="n">${esc(o.nom.split(',')[0])}</span></button>`;
}
function camp(j, p) {
  const r = DOM.map((c, i) => `<i style="--d:${c}"></i>`.repeat(j.pret[i]) + `<i class="e" style="--d:${c}"></i>`.repeat(j.epuise[i])).join(''), lg = peut(x => x.act === 'leg').length && !p;
  return `<button class="leg ${j.lex ? 'ex' : ''} ${lg ? 'peut' : ''}" data-c="${esc(j.legende)}" data-leg="${p}" style="${bg(j.legende)}" aria-label="Légende ${esc(j.legende)}"></button>
  <div class="pts"><b>${j.pts}</b><span class="pts">${Array.from({ length: 8 }, (_, i) => `<i class="${i < j.pts ? 'p' : ''}"></i>`).join('')}</span></div>
  <div class="inf"><span class="runes" aria-label="Runes">${r}</span>${j.energie ? `<span class="flot" aria-label="Énergie flottante">+${j.energie} énergie</span>` : ''}${j.xp ? `<span>XP <b>${j.xp}</b></span>` : ''}${p ? `<span>Main <b>${j.main}</b></span>` : ''}</div>
  ${p && j.champion ? `<button class="leg" style="border-radius:8px;${bg(j.champion)}" data-c="${esc(j.champion)}" aria-label="Champion ${esc(j.champion)}"></button>` : ''}
  <button class="mini" data-pile="${p}">${p ? 'Cartes' : 'Cartes'}</button>${p ? '<button class="mini" data-menu>Menu</button>' : ''}`;
}
function dessine(e) {
  const av = new Map([...document.querySelectorAll('#table [data-u]')].map(x => [x.dataset.u, x.getBoundingClientRect()]));
  E = e; const [m, c] = e.joueurs;
  $('lui').innerHTML = camp(c, 1); $('moi').innerHTML = camp(m, 0);
  for (const b of [0, 1]) { $('b' + b).innerHTML = e.lieux[b].objs.map(unite).join(''); $('b' + b).dataset.v = b ? 'Base de Claude' : 'Ta base'; $('b' + b).classList.toggle('peut', peut(x => x.act === 'lieu' && x.loc === b).length > 0); }
  $('champs').innerHTML = e.lieux.slice(2).map(l => {
    const f = l.cachee, d = f ? `<button class="u dos ${f.moi ? 'm' : ''} ${f.moi && peut(x => x.d === 'fd' && x.card === f.id).length ? 'peut' : ''}" data-fd="${l.loc}" style="${f.moi ? bg(f.nom) + ';opacity:.85' : ''}" aria-label="Carte cachée"><span class="n">cachée</span></button>` : '';
    return `<div class="champ c${l.ctl} ${l.combat ? 'cb' : ''} ${peut(x => x.act === 'lieu' && x.loc === l.loc).length ? 'peut' : ''}" data-l="${l.loc}" style="--im:url(${url(l.nom)})">
    <div class="rang">${l.objs.filter(o => !o.moi).map(unite).join('')}${f && !f.moi ? d : ''}</div><button class="nom" data-c="${esc(l.nom)}">${esc(l.nom)}</button><div class="rang">${l.objs.filter(o => o.moi).map(unite).join('')}${f && f.moi ? d : ''}</div></div>`;
  }).join('');
  const carte = (x, ch) => `<button data-h="${x.id}" class="${ch ? 'ch' : ''} ${SANS.has(x.nom) ? 'txt' : ''} ${peut(o => o.nom === x.nom && (o.act === 'play' || o.act === 'hide' || o.act === 'carte') && (o.d !== 'fd' && o.d !== 'trash')).length ? 'peut' : ''}" style="${bg(x.nom)}" aria-label="${esc(x.nom)}"></button>`;
  $('main').innerHTML = (m.champion ? carte({ id: m.cid, nom: m.champion }, 1) : '') + m.cartes.map(x => carte(x)).join('') || '<span class="vide">Ta main est vide</span>';
  if (!matchMedia('(prefers-reduced-motion:reduce)').matches) for (const x of document.querySelectorAll('#table [data-u]')) {
    const a = av.get(x.dataset.u), b = x.getBoundingClientRect();
    if (!a) x.animate([{ scale: .3, opacity: 0 }, { scale: 1, opacity: 1 }], { duration: 260, easing: 'ease-out' });
    else if (Math.abs(a.x - b.x) + Math.abs(a.y - b.y) > 3) x.animate([{ translate: `${a.x - b.x}px ${a.y - b.y}px` }, { translate: '0 0' }], { duration: 320, easing: 'ease-in-out' });
  }
}
function demande() {
  if (E) dessine(E);
  const t = $('titre'), c = $('choix');
  if (!Q) { t.innerHTML = E && E.fini ? 'Partie finie' : '<span class="pense"><i></i><i></i><i></i></span><span>Claude réfléchit…</span>'; c.innerHTML = E && E.fini ? '<button data-f="accueil" class="fort">Nouvelle partie</button><button data-f="tournants">Mon bilan</button><button data-f="journal">Journal</button>' : ''; return; }
  const ch = E.chaine.slice(-1)[0], sous = Q.src ? `pour ${Q.src}` : ch ? `${ch.nom} (${ch.moi ? 'à toi' : 'Claude'})` : E.lieux.find(l => l.combat)?.nom || (Q.type === 'main' ? `tour ${E.tour}` : '');
  if (sel) {
    t.innerHTML = `Qui va à ${esc(E.lieux[sel.o.loc].nom || 'ta base')} ?`; const us = E.lieux.flatMap(l => l.objs).filter(o => sel.o.uids.includes(o.uid));
    c.innerHTML = us.map(o => `<button data-s="${o.uid}" class="${sel.uids.includes(o.uid) ? 'on' : ''}"><span class="vg" style="${bg(o.nom)}"></span>${esc(o.nom.split(',')[0])} ${o.mt}</button>`).join('') + `<button data-f="nonsel">Annuler</button><button data-f="aller" class="fort" ${sel.uids.length ? '' : 'disabled'}>Y aller</button>`; return;
  }
  const vg = o => o.nom && !SANS.has(o.nom) ? `<span class="vg" style="${bg(o.nom)}"></span>` : '';
  const L = Q.type === 'main' ? Q.opts.filter(o => o.act === 'fin' || o.act === 'leg' || o.d === 'fd' || o.d === 'trash') : Q.opts, der = o => o.act === 'fin' || o.act === 'non' && Q.n > 2 && o.i === Q.n - 1;
  t.innerHTML = `<span>${esc(Q.titre)} <small>${esc(sous)}</small></span>` + (E.retour ? '<button data-f="retour">Retour</button>' : '') + L.filter(der).map(o => `<button data-i="${o.i}" class="fort">${esc(o.lab)}</button>`).join('');
  c.innerHTML = L.filter(o => !der(o)).map(o => `<button data-i="${o.i}">${vg(o)}<span>${esc(o.act === 'play' || o.act === 'obj' ? `${o.lab.split(' ')[0]} ${o.nom.split(',')[0]}` : o.lab)}${o.ou ? `<small>${o.moi ? 'à toi' : 'à Claude'}, ${esc(o.ou)}${o.mt === null ? '' : ', force ' + o.mt}</small>` : ''}</span></button>`).join('');
  c.scrollLeft = 0;
}
const choisir = (i, plan) => { if (!Q || anim) return; fermer(); envoi({ t: 'choix', i, plan }); };
function prendre(o, uid) {
  if (o.act === 'move' && o.uids.length > 1) { fermer(); sel = { o, uids: uid ? [uid] : [] }; demande(); }
  else choisir(o.i, o.act === 'move' ? o.uids : null);
}

/* ---------- fiches */
function feuille(h) { $('feuille').innerHTML = h; $('feuille').scrollTop = 0; $('voile').hidden = false; }
function fermer() { $('voile').hidden = true; }
function fiche(nom, acts = [], det = '', uid = 0) {
  const c = cat.cartes[nom] || {};
  const lab = o => o.act === 'play' ? `${o.lab}${o.d === 'hand' || o.d === 'champ' ? ` (coût ${c.E}${c.P ? ` et ${c.P} puissance` : ''})` : ''}` : o.act === 'carte' ? { mulligan: 'Remettre cette carte', discard: 'Défausser', order: 'Piocher en premier' }[Q.type] || 'Choisir cette carte' : o.lab;
  feuille(`${!url(nom) ? `<h2>${esc(nom)}</h2><p class="det">${SANS.has(nom) ? 'Jeton' : ''}${c.M ? ` force ${c.M}` : ''}</p>` : `<img src="${url(nom)}" alt="${esc(nom)}">`}${det ? `<p class="det">${det}</p>` : ''}
  <div class="act">${acts.map(o => `<button class="fort" data-i="${o.i}" data-uid="${uid}">${esc(lab(o))}</button>`).join('')}<button data-f="fermer">Fermer</button></div>${c.txt ? `<details><summary>Texte de la carte</summary><p class="txc">${esc(c.txt)}</p></details>` : ''}`);
}
function bilan(e) { feuille(`<h2>${e.gagne ? 'Tu as gagné' : 'Claude a gagné'} ${e.joueurs[0].pts}-${e.joueurs[1].pts}</h2><p>${e.gagne ? 'Bien joué.' : 'Ce sera pour la prochaine.'} La partie est gardée : tu peux me dire ce que j’ai mal joué.</p><div id="relu"></div><div class="act"><button data-f="accueil" class="fort">Nouvelle partie</button><button data-f="signaler">Dire à Claude ce qu’il a mal joué</button><button data-f="journal">Relire le journal</button><button data-f="fermer">Voir le plateau</button></div>`); montreRelu(); }
function montreRelu() {
  const z = $('relu'); if (!z || !relu) return;
  if (!relu.res) { z.innerHTML = `<h3>Tes tournants</h3><p class="det">Je rejoue tes choix pour trouver tes erreurs et tes meilleurs coups : ${Math.round(100 * relu.part)} %. Cela peut prendre quelques minutes. Laisse la page ouverte.</p>`; return; }
  const l = (r, b) => `<li class="${b ? 'bon' : 'faux'}"><b>Tour ${r.tour}, à ${r.pts[0]}-${r.pts[1]}</b>${r.contre ? ` <span>contre ${esc(r.contre)}</span>` : ''}<br>Tu as choisi : ${esc(r.joue)} <em>${r.a} %</em><br>${b ? 'Sinon' : 'Mieux'} : ${esc(r.autre)} <em>${r.b} %</em></li>`;
  const f = relu.res.filter(r => !r.bon), b = relu.res.filter(r => r.bon);
  z.innerHTML = `<h3>À revoir</h3>${f.length ? `<ul>${f.map(r => l(r, 0)).join('')}</ul>` : '<p class="det">Aucune erreur nette trouvée.</p>'}${b.length ? `<h3>Tes meilleurs coups</h3><ul>${b.map(r => l(r, 1)).join('')}</ul>` : ''}<p class="det">Le pourcentage est ta chance de gagner après ce choix, estimée par un joueur rapide. Regarde surtout les gros écarts.</p>`;
}
function conseils() {
  const c = CONS[conf.moi]?.[conf.lui]; if (!c) return;
  const ul = l => `<ul>${l.map(x => `<li>${esc(x)}</li>`).join('')}</ul>`, im = l => `<div class="pile">${l.map(n => `<figure><i style="${bg(n)}"></i><figcaption>${esc(n)}</figcaption></figure>`).join('')}</div>`;
  const bloc = (t, x) => x && x.length ? `<h3>${t}</h3>${typeof x === 'string' ? `<p>${esc(x)}</p>` : ul(x)}` : '';
  feuille(`<div id="cons"><h2>${esc(nomDeck(conf.moi))} contre ${esc(nomDeck(conf.lui))}</h2><p>${esc(c.taux)}</p>${bloc('Comment gagner', c.gagner)}
  <h3>Cartes clés</h3>${im(c.cles.map(x => x[0]))}${ul(c.cles.map(x => `${x[0]} : ${x[1]}`))}
  <h3>Mulligan si tu commences</h3><p>${esc(c.premier)}</p><h3>Mulligan si tu joues en second</h3><p>${esc(c.second)}</p>
  ${bloc('Champ de bataille', c.champ)}${bloc('Ses cartes dangereuses', c.menaces)}${bloc('Erreurs à éviter', c.erreurs)}${bloc('Side (manches 2 et 3)', c.side)}<p class="det">${esc(CONS.source || '')}</p></div><button data-f="fermer" class="fort">Fermer</button>`);
}
const F = {
  conseils,
  fermer, tournants() { bilan(E); }, accueil() { W.postMessage({ t: 'arret' }); fermer(); accueil(); }, retour() { if (!anim && Q) { vuLog = -1; envoi({ t: 'retour' }); } }, nonsel() { sel = null; demande(); }, aller() { choisir(sel.o.i, sel.uids); },
  menu() { feuille(`<h2>Menu</h2><div class="act">${CONS[conf.moi]?.[conf.lui] ? '<button data-f="conseils">Conseils pour ce matchup</button>' : ''}<button data-f="journal">Journal de la partie</button><button data-f="signaler">Signaler une erreur de Claude</button><button data-f="vitesse">Vitesse : ${{ 1500: 'lente', 900: 'normale', 350: 'rapide' }[conf.vitesse]}</button><button data-f="accueil">Quitter (la partie est gardée)</button><button data-f="fermer" class="fort">Continuer</button></div>`); },
  vitesse() { conf.vitesse = { 1500: 900, 900: 350, 350: 1500 }[conf.vitesse]; ecrire('rb-conf', conf); F.menu(); },
  journal() { feuille(`<h2>Journal</h2><ol>${(E?.journal || []).map(l => `<li class="${l.startsWith('=====') ? 't' : /^Claude/.test(l) ? 'l' : ''}">${esc(l.replace(/=====/g, '').trim())}</li>`).join('')}</ol><button data-f="fermer" class="fort">Fermer</button>`); $('feuille').scrollTop = 1e6; },
  signaler() { feuille(`<h2>Qu’est-ce que j’ai mal joué ?</h2><p class="det">Tour ${E?.tour ?? 0}. Ta remarque est gardée avec la partie. Dis-moi ensuite dans notre conversation de la lire.</p><textarea id="note" placeholder="Exemple : il aurait dû cacher Stranger sur son champ"></textarea><div class="act"><button data-f="noter" class="fort">Garder ma remarque</button><button data-f="fermer">Annuler</button></div>`); },
  async noter() {
    const x = $('note').value.trim(); if (!x) return; notes.push({ tour: E?.tour ?? 0, choix: sauve?.ch.length ?? 0, texte: x }); ecrire('rb-suivi', { pid, notes });
    feuille('<p>J’enregistre…</p>'); const ok = await garder();
    feuille(ok ? '<h2>C’est noté</h2><p>Dis-moi dans notre conversation de lire tes parties.</p><button data-f="fermer" class="fort">Continuer</button>'
      : `<h2>Pas enregistré en ligne</h2><p>Copie ce texte et colle-le dans notre conversation.</p><textarea readonly>${esc(JSON.stringify({ ...sauve, notes }))}</textarea><div class="act"><button data-f="copier" class="fort">Copier</button><button data-f="fermer">Fermer</button></div>`);
  },
  copier() { const a = $('feuille').querySelector('textarea'); a.select(); navigator.clipboard?.writeText(a.value).catch(() => {}); },
};
const objet = u => E.lieux.flatMap(l => l.objs).find(o => o.uid === u);
document.addEventListener('click', e => {
  if (e.target.id === 'voile') return fermer();
  const b = e.target.closest('[data-f],[data-i],[data-s],[data-u],[data-fd],[data-h],[data-pile],[data-menu],[data-v2],[data-c],[data-l],.base'); if (!b || $('table').hidden && !b.dataset.f) return;
  const d = b.dataset;
  if (d.f) return F[d.f]();
  if (d.i) { const o = Q?.opts[+d.i]; return o && prendre(o, +d.uid || 0); }
  if (d.s) { const u = +d.s; sel.uids = sel.uids.includes(u) ? sel.uids.filter(x => x !== u) : [...sel.uids, u]; return demande(); }
  if (d.u) {
    const o = objet(+d.u); if (!o) return;
    if (sel && sel.o.uids.includes(o.uid)) { sel.uids = sel.uids.includes(o.uid) ? sel.uids.filter(x => x !== o.uid) : [...sel.uids, o.uid]; return demande(); }
    const t = Q && Q.type !== 'main' && Q.type !== 'focus' ? Q.opts.find(x => x.uid === o.uid) : null; if (t) return choisir(t.i);
    const det = [o.mt !== null && `Force ${o.mt}`, o.dmg && `${o.dmg} dégâts reçus`, o.ex && 'épuisée', o.stun && 'étourdie', o.buff && 'buff', o.emp && `Empower ${o.emp}`, o.tmp && 'temporaire', o.eq.length && 'porte ' + o.eq.map(esc).join(', ')].filter(Boolean).join(' · ');
    return fiche(o.nom, sel ? [] : peut(x => x.act === 'move' && x.uids.includes(o.uid) || x.act === 'obj' && x.uid === o.uid), det, o.uid);
  }
  if (d.fd) { const f = E.lieux[+d.fd].cachee; return f.moi ? fiche(f.nom, peut(x => x.d === 'fd' && x.card === f.id), 'Ta carte cachée') : feuille('<h2>Carte cachée de Claude</h2><p>Il peut la dévoiler gratuitement à partir du tour suivant.</p><button data-f="fermer" class="fort">Fermer</button>'); }
  if (d.h) {
    const m = E.joueurs[0], x = +d.h === m.cid ? { nom: m.champion } : m.cartes.find(c => c.id === +d.h);
    return fiche(x.nom, peut(o => o.nom === x.nom && (o.act === 'carte' || (o.act === 'play' || o.act === 'hide') && o.d !== 'fd' && o.d !== 'trash' && (o.card === m.cid) === (+d.h === m.cid))), +d.h === m.cid ? 'Ton champion' : '');
  }
  if (d.pile) {
    const j = E.joueurs[+d.pile], g = l => `<div class="pile">${l.map(n => `<button data-c="${esc(n)}" style="${bg(n)}" aria-label="${esc(n)}"></button>`).join('')}</div>`;
    return feuille(`<h2>${+d.pile ? 'Claude' : 'Toi'}, ${esc(j.deck)}</h2><p class="det">Main ${j.main} · Pioche ${j.pioche} · Runes prêtes ${j.pret.reduce((a, b) => a + b)}, épuisées ${j.epuise.reduce((a, b) => a + b)}</p>${+d.pile && j.cartes.length ? '<p>Cartes de sa main que tu connais</p>' + g(j.cartes.map(c => c.nom)) : ''}<p>Défausse (${j.defausse.length})</p>${g(j.defausse)}<button data-f="fermer" class="fort">Fermer</button>`);
  }
  if ('menu' in d) return F.menu();
  const lieu = b.closest('[data-l]')?.dataset.l ?? (b.id === 'b0' ? 0 : b.id === 'b1' ? 1 : null), o = lieu !== null && peut(x => x.act === 'lieu' && x.loc === +lieu)[0];
  if (o) return choisir(o.i);
  if (d.c) return fiche(d.c, d.leg === '0' ? peut(x => x.act === 'leg') : []);
});
accueil();
fetch('conseils.json').then(r => r.json()).then(c => { CONS = c; if (!$('accueil').hidden) accueil(); }).catch(() => {});
for (let k = 0; k < 6; k++) fetch(`images${k}.json`).then(r => r.json()).then(l => {
  for (const [n, d] of l) { const b = atob(d.slice(d.indexOf(',') + 1)), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); IMG[n] = URL.createObjectURL(new Blob([a], { type: 'image/webp' })); }
  if (!$('accueil').hidden) { if (!k) accueil(); } else if (E) dessine(E);
}).catch(() => {});
}
