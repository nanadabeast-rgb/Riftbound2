// Modèle pour brancher un autre bot contre le nôtre. Le bot extérieur est le joueur 0, le nôtre le joueur 1.
//   node exemple-bot-externe.mjs Draven Fiora 0 41 fort
// Ici le bot extérieur joue au hasard : remplacer la fonction choisir().
import { charger } from './moteur.mjs';

// Reçoit la position (voir LISEZMOI.md), rend le numéro de l'option choisie, et pour un déplacement les unités à déplacer.
// Peut aussi être asynchrone : interroger un autre programme, un serveur, etc.
let x = 12345; const hasard = k => (x = (x * 1103515245 + 12345) % 2147483648, Math.floor(x / 65536) % k);
async function choisir(position) {
  const o = position.question.opts[hasard(position.question.n)];
  return { i: o.i, unites: o.uids?.length ? [o.uids[hasard(o.uids.length)]] : null };
}

const [moi = 'Draven', lui = 'Fiora', premier = '0', graine = '41', niveau = 'rapide'] = process.argv.slice(2);
const { py, jeu } = await charger();
const partie = jeu.Jeu(moi, lui, Number(graine), Number(premier), niveau);
let e = JSON.parse(partie.suite()), lignes = 0;
const ecrire = () => { while (lignes < e.journal.length) console.log(e.journal[lignes++]); };
while (!e.fini) {
  ecrire();
  const c = await choisir(e);
  e = JSON.parse(partie.repondre(c.i, c.unites ? py.toPy(c.unites) : null));
}
ecrire();
console.log(`\nScore final : ${moi} (bot extérieur) ${e.joueurs[0].pts} - ${e.joueurs[1].pts} ${lui} (notre bot), ${e.tour} tours.`);
