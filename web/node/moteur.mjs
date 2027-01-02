// Charge le moteur compilé (WebAssembly) de la page dans Node.js, sans navigateur ni installation.
// Rend { py, partie, jeu } : l'interpréteur, le module tools/partie.py (bot contre bot) et le module jeu (bot contre un joueur extérieur).
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ICI = dirname(fileURLToPath(import.meta.url)), PAGE = join(ICI, 'page');
const BIB = '/lib/python3.14';

export async function charger() {
  const { loadPyodide } = await import(pathToFileURL(join(PAGE, 'py', 'pyodide.mjs')).href);
  const biblio = JSON.parse(readFileSync(join(PAGE, 'py', 'python.json'), 'utf8'));
  const d = mkdtempSync(join(tmpdir(), 'riftbound-')), vide = join(d, 'vide.zip');       // la bibliothèque est en texte clair, le zip attendu reste vide
  writeFileSync(vide, new Uint8Array([80, 75, 5, 6, ...Array(18).fill(0)]));
  let py;
  try {
    py = await loadPyodide({
      indexURL: join(PAGE, 'py') + '/', stdLibURL: vide, env: { PYTHONPATH: BIB },
      fsInit: async FS => { for (const [n, s] of biblio) { const c = BIB + '/' + n; FS.mkdirTree(c.slice(0, c.lastIndexOf('/'))); FS.writeFile(c, s); } },
    });
  } finally { rmSync(d, { recursive: true, force: true }); }
  for (const x of ['/w', '/w/riftbound', '/w/data']) py.FS.mkdir(x);
  for (const { de, vers } of JSON.parse(readFileSync(join(PAGE, 'moteur.json'), 'utf8')).fichiers) py.FS.writeFile('/w/' + vers, readFileSync(join(PAGE, de)));
  py.FS.writeFile('/w/partie.py', readFileSync(join(ICI, 'source', 'tools', 'partie.py')));
  py.runPython("import sys; sys.path.insert(0,'/w'); import partie, jeu");
  return { py, partie: py.pyimport('partie'), jeu: py.pyimport('jeu') };
}
