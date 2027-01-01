// Le moteur Python et le joueur automatique tournent ici, à part de l'affichage.
let total = 0, recu = 0, dit = 0;
const vrai = self.fetch.bind(self);           // adresses sous ./ seulement
self.fetch = async (u, o) => {              // compte les octets reçus pour la barre de chargement
  const r = await vrai(u, o);
  if (String(u.url || u).startsWith('blob:')) return r;
  if (!r.ok || !r.body) return r;
  const t = new TransformStream({ transform(c, k) {
    recu += c.byteLength; k.enqueue(c);
    if (recu - dit > 150000) { dit = recu; postMessage({ t: 'charge', part: Math.min(.97, recu / total) }); }
  } });
  const h = new Headers(r.headers); if (String(u.url || u).includes('.wasm')) h.set('content-type', 'application/wasm');
  return new Response(r.body.pipeThrough(t), { status: 200, headers: h });
};
let py, J;
const pret = (async () => {
  const m = await (await vrai('./moteur.json')).json(); total = m.total;
  const { loadPyodide } = await import('./py/pyodide.mjs');
  const base = new URL('./', self.location.href).href;
  const lib = self.fetch(base + 'py/python.json').then(r => r.json()), vide = URL.createObjectURL(new Blob([new Uint8Array([80, 75, 5, 6, ...Array(18).fill(0)])]));
  const fsInit = async FS => {                // la bibliothèque de Python, en fichiers texte
    for (const [n, s] of await lib) { const c = '/lib/python3.14/' + n; FS.mkdirTree(c.slice(0, c.lastIndexOf('/'))); FS.writeFile(c, s); }
  };
  const [p, ...f] = await Promise.all([loadPyodide({ indexURL: base + 'py/', stdLibURL: vide, fsInit, env: { PYTHONPATH: '/lib/python3.14' } }),
    ...m.fichiers.map(async x => [x.vers, new Uint8Array(await (await self.fetch(base + x.de)).arrayBuffer())])]);
  py = p;
  for (const d of ['/w', '/w/riftbound', '/w/data']) py.FS.mkdir(d);
  for (const [v, b] of f) py.FS.writeFile('/w/' + v, b);
  py.runPython("import sys; sys.path.insert(0,'/w'); import jeu");
  J = py.pyimport('jeu');
  postMessage({ t: 'pret', catalogue: JSON.parse(J.catalogue()) });
})().catch(e => postMessage({ t: 'erreur', msg: 'Chargement : ' + String(e && e.message || e).slice(-400) }));
let G = null, tache = 0;
async function relire(txt) {                 // bilan de la partie, par petits bouts pour pouvoir l'arrêter
  const moi = ++tache, R = J.Relecture(txt);
  for (;;) {
    await new Promise(r => setTimeout(r)); if (moi !== tache) return R.destroy();
    const x = JSON.parse(R.pas()); postMessage({ t: 'relu', part: x.part, res: x.res }); if (x.res) return R.destroy();
  }
}
const montrer = s => postMessage({ t: 'etape', e: JSON.parse(s) });
onmessage = async ({ data: d }) => {
  await pret; if (!J) return;
  try {
    if (d.t === 'relire') return await relire(d.txt);
    if (d.t === 'arret') { tache++; return; }
    tache++; let s;
    if (d.t === 'neuve') { G = J.Jeu(d.moi, d.lui, d.graine, d.premier, d.niveau); s = G.suite(montrer); }
    else if (d.t === 'reprendre') { G = J.Jeu.reprendre(d.txt); s = G.suite(); }
    else if (d.t === 'choix') s = G.repondre(d.i, d.plan ? py.toPy(d.plan) : null, montrer);
    else if (d.t === 'retour') s = G.annuler();
    postMessage({ t: 'etat', e: JSON.parse(s), sauve: G.sauver() });
  } catch (e) { postMessage({ t: 'erreur', msg: String(e && e.message || e).slice(-400), sauve: G ? G.sauver() : null }); }
};
