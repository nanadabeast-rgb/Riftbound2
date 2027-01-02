# Riftbound contre Claude : projet complet

Simulateur de Riftbound à un contre un, avec un bot qui joue seul. Tout tourne sur l'ordinateur : aucun appel à un modèle d'IA ni à internet pendant une partie.

## Contenu

| Élément | Rôle |
|---|---|
| `jouer.mjs` | joue une partie complète bot contre bot dans Node.js |
| `exemple-bot-externe.mjs` | modèle pour brancher un autre bot contre le nôtre (Node.js) |
| `moteur.mjs` | charge le moteur `.wasm` dans Node.js (utilisé par les deux scripts) |
| `page/` | la page web, dernière version en ligne : `index.html`, `style.css`, `app.js`, `worker.js`, `moteur/` (moteur compilé `.wasm` et données), `py/` (Python pour navigateur) |
| `source/riftbound/` | le code source lisible, en Python : règles et bot |
| `source/data/` | cartes, decks, réglages, poids et modèles appris |
| `source/web/` | source de la page, dont `jeu.py` (le lien entre le moteur et un joueur extérieur) |
| `source/tools/`, `source/tests/` | outils (dont `partie.py` et `compiler.py`) et 236 tests |

Dans `source/riftbound/` : `engine.py` = règles ; `effects.py` = effets des cartes ; `cards.py` = lecture des cartes ; `policy.py` = joueur à règles fixes ; `imite.py` = corrections apprises ; `search.py` = réflexion du bot ; `value.py` = note d'une position ; `agents.py` = création des joueurs ; `store.py` = sauvegarde, relecture, matchs en deux manches gagnantes.

Fichiers dont le bot a besoin (`source/data/`, et les mêmes dans `page/moteur/`) :
- `cards.json` (cartes), `decks.json` (decks), `anciens.json` (ancienne liste de Vex, pour relire de vieilles parties) ;
- `reglages.json` (réglages par deck), `mulligan.json` (tables de mulligan), `plans.json` (plan de jeu par deck) ;
- `imite.json` et `arbres.json` (modèles appris sur des parties), `poids.json` (première version de la note d'une position).

Les autres fichiers de `source/data/` servent aux outils : `side.json` (plans de réserve, calculés avant les derniers decks), `cards_full.json` (base complète des cartes), `valeurs.json`, etc.

**Decks.** Les huit decks d'origine sont Azir, Kennen (« Kennen Nashor » dans la page), Draven, Diana, Vex, Fiora, Kai'Sa et Rek'Sai. Deux decks plus récents sont aussi là : Riven et Kennen Mid Range. Dans `decks.json`, chaque deck contient `legend`, `champion`, `runes` (12), `battlefields` (3), `main` (39 cartes, plus le champion choisi) et `side` (réserve de 10 cartes).

**Images.** Elles ne sont pas fournies : les fichiers `page/images0.json` à `images5.json` sont des listes vides. La page marche, mais les cartes de la main sont des cadres vides : toucher une carte pour voir son nom et son texte.

## Lancer une partie sans affichage

### Avec Node.js (rien à installer de plus)

Essayé avec Node.js 22 sous Linux.

```
node jouer.mjs Draven Fiora --premier 0 --graine 41 --niveaux fort,rapide
```

- Le premier deck cité est le **joueur 0**, le second le **joueur 1**. Mettre entre guillemets les noms avec une apostrophe ou un espace : `"Kai'Sa"`, `"Rek'Sai"`, `"Kennen Mid Range"`.
- `--premier 0` ou `1` : qui commence. Sans cette option, c'est tiré avec la graine.
- `--graine` : nombre entier. Mêmes options et même graine = exactement la même partie.
- `--niveaux` : niveau du joueur 0, puis du joueur 1 (`fort`, `normal`, `rapide`, ou `hasard` pour tester).
- `--champs "Forge of the Fluft,Risen Altar"` : champ de bataille de chaque joueur. Sinon il est tiré au hasard parmi les trois du deck.
- `--json` : seulement le résultat, avec les listes `ch` et `n` qui permettent de relire la partie.

Chaque coup s'affiche, puis le score final. Ce récit est celui d'un arbitre : il montre les deux mains. Ne pas le donner à un bot.

### Avec Python (code source, sans compiler)

Python 3 suffit (essayé avec 3.13) :

```
cd source
python3 -m tools.partie Draven Fiora --premier 0 --graine 41 --niveaux fort,rapide
```

Les options sont les mêmes (`--premier -1` pour tirer au sort). Le code Python et les `.wasm` ont donné exactement la même partie dans mon essai. Sous Windows, utiliser `python -X utf8 -m tools.partie …` pour les accents (non essayé sous Windows).

Depuis un programme :

```python
from tools.partie import jouer
r = jouer('Draven', 'Fiora', premier=0, graine=41, niveau0='fort', niveau1='rapide', dire=print)
print(r['gagnant'], r['points'])      # 0 ou 1 ; -1 si la limite de 120 tours est atteinte
```

Autres commandes, depuis `source` : `python3 -m tests.run` (tous les tests). Pour un match en deux manches gagnantes avec réserve, voir `store.match` dans `riftbound/store.py`. Certains outils d'apprentissage demandent `numpy`, mais pas les parties.

### Ouvrir la page

Elle ne s'ouvre pas par un double-clic. Il faut un petit serveur :

```
cd page
python3 -m http.server 8000
```

puis ouvrir `http://localhost:8000`. Hors du site d'origine, le bouton « Signaler » ne peut pas enregistrer en ligne : il propose de copier le texte. Internet ne sert qu'à charger les polices d'écriture.

## Comment le bot reçoit la position et renvoie son coup

### 1. Dans le moteur (Python)

Un joueur est une fonction. Le moteur l'appelle à chaque choix et elle rend **un numéro d'option** :

```python
def mon_bot(g, p, kind, opts, it):
    # g : la partie ; p : mon numéro (0 ou 1) ; kind : type de choix ; opts : options légales ; it : carte ou capacité concernée
    v = g.view(p)          # ce que j'ai le droit de voir : à utiliser à la place de g
    return 0               # numéro dans opts, de 0 à len(opts) - 1

jouer('Draven', 'Fiora', premier=0, graine=41, agents=[mon_bot, make(NIVEAUX['fort'], 7)])   # make et NIVEAUX : dans tools/partie.py
```

- Toutes les options proposées sont légales. Un numéro hors limites arrête la partie avec une erreur.
- S'il n'y a qu'une option, le moteur la joue sans demander.
- **Attention à la triche :** `g` contient toute la partie, y compris la main adverse. Un bot honnête lit seulement `g.view(p)`, qui remplace les cartes inconnues par une carte masquée et efface l'ordre des pioches. Notre bot fort reçoit `g`, mais il redistribue au hasard tout ce qu'il ne doit pas connaître avant de réfléchir (`Game.determinize`). Pour jouer contre le bot d'un ami, préférer la méthode 2, où rien de secret ne sort du moteur.

Dans `main`, `focus` et `react`, une option est une action : `('play', carte, origine)` avec l'origine `'hand'`, `'champ'`, `'trash'` ou `'fd'` (carte cachée) ; `('hide', carte, lieu)` ; `('move', lieu)` ; `('equip', objet)` ; `('emp', objet)` ; `('leg', …)` ; `('pass',)` ou `('end',)`, toujours en dernier.

### 2. Un bot extérieur, avec du JSON (conseillé)

`source/web/jeu.py` contient la classe `Jeu`. Le bot extérieur est le joueur 0, le nôtre le joueur 1. Le moteur s'arrête à chaque choix du joueur 0 et donne sa position en texte JSON, sans les secrets de l'adversaire. Modèles prêts à copier, où il suffit de remplacer la fonction `choisir` :

```
node exemple-bot-externe.mjs Draven Fiora 0 41 fort
cd source && python3 web/exemple_bot_externe.py Draven Fiora 0 41 fort
```

(deck extérieur, notre deck, qui commence, graine, niveau de notre bot)

1. `Jeu(deck0, deck1, graine, premier, niveau)`, puis `suite()` : avance jusqu'au premier choix et rend la position.
2. `repondre(i, unites)` : `i` est le numéro de l'option. `unites` ne sert qu'aux déplacements : la liste des `uid` à déplacer ensemble. Rend la position suivante.
3. On recommence jusqu'à ce que `fini` vaille 1.

Exemple de position, raccourci :

```json
{
 "tour": 9, "mien": 1, "fini": 0, "gagne": 0,
 "joueurs": [
  {"deck": "Draven", "pts": 4, "main": 5, "pioche": 27, "champion": "Draven, Showboat",
   "cartes": [{"id": 29, "nom": "Bedeviling Stranger", "E": 2, "P": 0, "typ": "U"}],
   "defausse": ["Rebuke"], "pret": [0,0,0,0,0,0], "epuise": [4,0,0,0,0,0], "energie": 0, "lex": 0, "xp": 4},
  {"deck": "Fiora", "pts": 3, "main": 6, "cartes": [{"id": 61, "nom": "Kayle, Justified", "E": 3, "P": 0, "typ": "U"}]}
 ],
 "lieux": [
  {"loc": 0, "objs": [{"uid": 100031, "nom": "Evelynn, Entrancing", "typ": "U", "moi": 1, "ex": 0, "mt": 4, "dmg": 0, "eq": ["Edge of Night"]}]},
  {"loc": 3, "nom": "Sunken Temple", "ctl": 1, "combat": 0, "objs": []}
 ],
 "chaine": [], "journal": ["Tu conquiers : 4-3."],
 "question": {"type": "main", "titre": "À toi de jouer", "n": 3, "opts": [
   {"i": 0, "act": "hide", "card": 29, "loc": 2, "lab": "Cacher à Forge of the Fluft"},
   {"i": 1, "act": "move", "loc": 3, "uids": [100031], "lab": "Aller : Sunken Temple"},
   {"i": 2, "act": "fin", "lab": "Finir le tour"}]}
}
```

- `joueurs[0]` est le bot extérieur, `joueurs[1]` le nôtre. `main` et `pioche` sont des nombres de cartes ; `cartes` liste les cartes de la main que le bot extérieur a le droit de connaître.
- `pret` et `epuise` : runes prêtes et épuisées, dans l’ordre Fureur (Fury), Calme (Calm), Esprit (Mind), Corps (Body), Chaos, Ordre (Order). `energie` : énergie flottante. `lex` : légende épuisée.
- `loc` : 0 = base du joueur 0, 1 = base du joueur 1, 2 et 3 = champs de bataille, 4 = Baron Pit. `ctl` : qui contrôle le champ (-1 = personne). `cachee` : carte cachée à cet endroit.
- Un objet : `moi` = 1 s'il est au joueur 0, `ex` = épuisé, `mt` = force, `dmg` = dégâts, `stun` = étourdi, `eq` = équipements.
- `typ` : `U` unité, `S` sort, `G` équipement ou objet. `E` : énergie. `P` : puissance.

Types de questions (`question.type`) :

| Type | Sens |
|---|---|
| `mulligan` | carte à remettre, une à la fois, deux au plus |
| `main` | mon tour : jouer, cacher, déplacer, équiper, finir |
| `focus` | agir ou passer dans un affrontement |
| `react` | répondre ou passer quand une carte est sur la chaîne |
| `target`, `loc`, `tokloc` | cible, lieu, lieu d'un jeton |
| `accel`, `opt`, `repeat`, `may`, `rancon`, `predict` | oui ou non (option 0 = non ; pour `predict`, 0 = garder) |
| `discard`, `pick`, `snatch`, `cull`, `sacrifice`, `fatigue`, `spendbuff`, `showoff`, `order` | choisir une carte ou une unité |
| `mover` | après un déplacement : quelle unité envoyer, une à la fois ; la dernière option termine, sauf pour la première unité. Pas posée en JSON si `unites` est donné |
| `assign` | qui reçoit les dégâts d'abord |
| `source` | avec quoi payer la puissance (méthode 1 seulement) |
| `mode`, `coutequip`, `trigorder`, `showdown` | effet, manière de payer, ordre |

Dans ce mode, deux choses sont décidées toutes seules pour le bot extérieur : la puissance est payée d'abord avec la légende, puis un Gold, puis une rune ; et il n'est pas interrogé pour répondre à sa propre carte ou capacité quand l'adversaire n'a rien ajouté.

## Ce que changent les niveaux

| | Fort | Normal | Rapide |
|---|---|---|---|
| Réflexion | imagine des mains et pioches adverses possibles, y essaie chaque coup et joue la suite | pareil, mais moins | aucune : règles fixes et corrections apprises |
| Séries de mondes imaginés (`n`, `rep`) | 12, doublées | 5, simples | – |
| Coups prévus après celui étudié (`deep`) | 4 | 4 | – |
| Séries en plus si deux coups sont presque égaux (`plus`) | oui | non | – |
| À 6 points ou plus : suites essayées pour gagner ce tour (`fin`) | 600 | 150 | – |
| Revérifie avant de finir un tour où il peut encore jouer (`dev`) | oui | non | – |
| Une partie Draven–Fiora chez moi | environ 40 s (fort contre fort) | environ 4 s (contre rapide) | environ 1 s |

Les réglages exacts sont dans `NIVEAUX`, dans `source/tools/partie.py`. La réflexion est un nombre d'essais, pas une durée : un ordinateur lent joue les mêmes coups, plus lentement.

Ce qui est mesuré : une ancienne version du bot qui réfléchit gagnait 92 % ± 3 des parties contre l'ancien joueur à règles fixes. L'écart exact entre les niveaux Fort, Normal et Rapide d'aujourd'hui n'a pas été mesuré.

## Limites : règles simplifiées, manquantes ou pas sûres

Règles suivies : Core Rules du 9 octobre 2026. Chaque carte des dix decks a un effet programmé et au moins un test. Mais la même « main » a écrit l'effet et le test : une carte mal comprise peut passer les deux.

**Cartes manquantes.** Seules les cartes de ces decks, de leurs réserves et de l'ancienne liste de Vex sont programmées (`cards.json`). Une autre carte demande d'écrire son effet dans `effects.py`. `cards_full.json` contient les textes des autres cartes, mais pas leurs effets.

**Simplifié**
- Runes : le programme choisit lui-même quelles runes épuiser et recycler (domaine le plus fourni, les épuisées d'abord). On ne peut pas épuiser des runes d'avance pour garder de l'énergie. L'énergie flottante n'existe que lorsqu'une rune prête est recyclée.
- Redresser 2 runes : elles sont choisies automatiquement.
- L'énergie de la légende Diana est dépensée dès le premier paiement dans un affrontement.
- Cartes identiques : une seule option est proposée. Show Off : les cartes de même coût de puissance sont regroupées.
- Bellows Breath : si une cible a changé de lieu, le plus grand groupe encore au même endroit est touché.
- Dégâts de combat : répartis automatiquement quand le choix ne change rien.
- **Le bot connaît la liste du deck adverse** (pas sa main, ses cartes cachées ni l'ordre de sa pioche). C'est un avantage contre un bot qui ne la connaît pas.

**Absent**
- Abandon volontaire, limite de temps, coups hors règles et arbitrage.
- `jouer.mjs` joue une seule manche, sans réserve.
- Une partie s'arrête sans gagnant après 120 tours.

**Lecture de règle pas sûre**
1. Cacher une carte : permis seulement pendant sa phase principale, hors affrontement et chaîne vide.
2. Rek'Sai, Breacher donne Accelerate aussi aux jetons (avis de juges, pas officiel).
3. Légende Fiora : une unité imprimée à moins de 5 qui arrive avec 5 ou plus « devient Mighty » ; une unité imprimée à 5 ou plus, non.
4. Le passage à Mighty est vérifié à chaque nettoyage, pas au milieu d'un sort.
5. Astral Heron : si la première carte du tour est contrée, pas de réduction ce tour-là.
6. Baron Pit n'est contrôlé par personne à sa création : Baron le conteste, puis le conquiert.
7. Tideturner étourdi par Vex ne bouge pas, mais l'autre unité vient quand même à sa place.
8. Deathgrip ne peut pas être jouée sans deux unités alliées.
9. Repulse, Not So Fast et Decree of Focus ne comptent que les vraies cibles, pas les choix faits à la résolution.
10. Ruined Monastery : main vide, on peut quand même canaliser la rune.

**Decks récents.** Riven et Kennen Mid Range ont été ajoutés le 1er janvier 2027. Leurs cartes ont des tests, mais bien moins de parties jouées, et le bot les joue moins bien que les huit autres.

## Recompiler les `.wasm`

Voir `source/web/README.md` (Emscripten 5.0.3, Pyodide 314.0.8). Après une modification du code Python, il faut recompiler pour que la page et `jouer.mjs` en tiennent compte ; `python3 -m tools.partie` la prend en compte tout de suite. `tools.images` et `tools.build_data` ne servent qu'à refaire les images et la liste des cartes.

## Droits

Riftbound, les noms et les textes des cartes appartiennent à Riot Games ; ce projet n'est pas officiel. `page/py/` contient Pyodide (licence MPL 2.0) et la bibliothèque standard de Python (licence PSF).
