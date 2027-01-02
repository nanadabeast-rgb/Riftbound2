// Une partie complète bot contre bot, sans navigateur. Affiche chaque coup, puis le score final.
//   node jouer.mjs Draven Fiora --premier 0 --graine 41 --niveaux fort,rapide
import { parseArgs } from 'node:util';
import { charger } from './moteur.mjs';

const { values: o, positionals: d } = parseArgs({ allowPositionals: true, options: {
  premier: { type: 'string', default: 'hasard' }, graine: { type: 'string', default: '1' }, niveaux: { type: 'string', default: 'fort,fort' },
  champs: { type: 'string' }, json: { type: 'boolean', default: false }, aide: { type: 'boolean', default: false } } });
const graine = Number(o.graine), n = o.niveaux.split(',');
if (o.aide || d.length !== 2 || !['0', '1', 'hasard'].includes(o.premier) || !Number.isSafeInteger(graine) || graine < 0) {
  console.log(`node jouer.mjs DECK0 DECK1 [--premier 0|1|hasard] [--graine 1] [--niveaux fort,fort] [--champs "champ du joueur 0,champ du joueur 1"] [--json]
Decks : Azir, Kennen, Draven, Diana, Vex, Fiora, "Kai'Sa", "Rek'Sai", Riven, "Kennen Mid Range". Niveaux : fort, normal, rapide, hasard.`);
  process.exit(o.aide ? 0 : 1);
}
const t = Date.now(), { partie } = await charger();
try {
  const r = JSON.parse(partie.jouer_json(JSON.stringify({ deck0: d[0], deck1: d[1], premier: o.premier === 'hasard' ? -1 : Number(o.premier), graine,
    niveau0: n[0], niveau1: n.at(-1), champs: o.champs ? o.champs.split(',').map(c => c.trim()) : null }), o.json ? undefined : s => console.log(s)));
  console.log(o.json ? JSON.stringify(r) : `\n${r.resume} (${Math.round((Date.now() - t) / 1000)} s)`);
} catch (e) { console.error(String(e.message).trim().split('\n').at(-1).replace('ValueError: ', '')); process.exitCode = 1; }
