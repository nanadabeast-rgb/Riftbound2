# JOURNAL – choix et règles douteuses

## Sources lues
- Core Rules du 9 octobre 2026 (en entier), Tournament Rules (sections 403 à 410 : format des matchs), errata,
  notes de patch Radiance et Vendetta, FAQ Radiance, Vendetta, Unleashed et Spiritforged : https://playriftbound.com/en-us/rules-hub/
- Quand une FAQ et les Core Rules se contredisent, la FAQ la plus récente gagne ; les Core Rules récentes remplacent les vieilles FAQ.
- riftools.app refuse les accès automatiques (message du site) : je ne le contourne pas. Il faudra une autre source en phase 3.

## Données corrigées (`data/corrections.json`)
- Domaine de Hush absent de la base : Calme (vérifié sur l'image officielle).
- Texte d'effet de six équipements absent de la base : repris de la galerie officielle
  (Boots of Swiftness, Brutalizer, Doran's Shield, Eye of the Herald, Hand Hammer, Soul Sword).

## Règles douteuses et choix faits
1. Cacher une carte : seulement pendant ma phase principale, hors affrontement et chaîne vide.
2. Rek'Sai, Breacher donne Accelerate aussi aux jetons (avis de juges de la communauté, pas officiel :
   https://app.riftjudge.com/questions/9360).
3. Une unité imprimée à moins de 5 qui entre avec 5 ou plus « devient Mighty » (légende Fiora). Une unité imprimée à 5+ non.
4. Le passage à Mighty est vérifié à chaque nettoyage, pas au milieu de la résolution d'un sort.
5. Astral Heron : seule la première carte finalisée du tour compte ; si elle est contrée, pas de réduction ce tour-là.
6. Piltovan Guidebot se déclenche aussi quand on le joue lui-même (règle 383.2.c.1).
7. Abandon sur un sort joué par Flow : le sort est banni (officiel).
8. Baron Pit : non contrôlé à sa création, donc Baron le conteste puis le conquiert.
9. Tideturner étourdi par Vex : il ne peut pas bouger, mais l'autre unité vient quand même à sa place.
10. Deathgrip demande deux unités alliées : sans deuxième unité, la carte ne peut pas être jouée (règle 355.8).
11. Repulse, Not So Fast, Decree of Focus : seules les vraies « cibles » comptent, pas les choix faits à la résolution.
12. Ruined Monastery : main vide, on peut quand même canaliser la rune.

## Simplifications (aucune carte ignorée)
- Paiement des runes automatique : le programme épuise et recycle les runes du domaine le plus fourni, les épuisées d'abord.
  Le joueur choisit seulement entre rune, jeton Gold et légende Kai'Sa. Pas d'énergie gardée volontairement en réserve.
- L'énergie de la légende Diana sert dès le premier paiement pendant un affrontement.
- « Redresser 2 runes » : runes choisies automatiquement (domaine le plus fourni).
- Show Off : les cartes au même coût de puissance sont regroupées ; une carte du plateau est montrée avant une carte de la main.
- Cartes identiques en main ou en défausse : une seule option proposée.
- Bellows Breath : si une cible a changé de lieu, le plus grand groupe encore au même endroit est touché.
- Elder Dragon : les deux bases comptent comme un seul lieu ennemi (une unité ennemie ne peut être que dans la sienne).
- Combat : si aucun choix ne change quoi que ce soit, l'ordre des dégâts est automatique.
- Liste de l'adversaire supposée connue (mais jamais sa main, ses cartes cachées ni l'ordre de sa pioche).
- Abandon volontaire et limite de temps d'un match non simulés.

## Informations cachées
- Chaque carte a un identifiant tiré au hasard, qui ne révèle rien.
- `Game.view(joueur)` masque la main et les cartes cachées adverses, les deux pioches, l'ordre des runes et le hasard.
- Une carte vue légalement (révélée, renvoyée en main, regardée sur la pioche) reste connue de celui qui l'a vue.
- Limite : si je cache une carte, l'adversaire oublie quelles cartes Hidden il m'avait vues en main (choix prudent).
- `Game.determinize` fabrique un monde possible pour la recherche de la phase 2.

## Phase 1 – vérifications
- 175 tests : au moins un par carte (159 cartes) et par mot-clé, plus les règles générales ; un test échoue si une carte n'est pas couverte.
- 12 000 parties au hasard avec cartes de side : aucune erreur, aucune carte perdue ou en double, rejouage identique depuis la graine et les choix.
- Erreurs du moteur trouvées par ces tests et corrigées : Akshan quittant le plateau avec un équipement volé ;
  Gutter Guardian donnait sa puissance sans Show Off.
- Limite : les textes ont été traduits en code par la même personne qui a écrit les tests. Une mauvaise lecture d'une carte
  peut donc passer les deux. La relecture de 10 parties en phase 3 sert à cela.

## Phase 2 – les joueurs
- Joueur simple : règles fixes, avec mulligan et réglages propres à chaque deck, mesurés par simulation. Même effort pour les 8 decks.
- Joueur avancé : pour chaque choix, il imagine plusieurs mondes compatibles avec ce qu'il a le droit de savoir, joue chaque coup
  jusqu'à son prochain tour et juge la position. L'ordre réel des cartes n'a aucune influence (testé).
- Contrôle : 92,2 % ± 3,3 contre le joueur simple (256 parties). 185 tests réussis.
- Les réglages et le mulligan sont appris entre joueurs simples (le joueur avancé serait trop lent pour des centaines de milliers de parties).

## Phase 3 – vérifications
- 10 parties racontées dans `parties/relire/`. J'en ai relu trois en entier sans trouver d'erreur de règle ; votre relecture reste utile.
- Comparaison avec les vrais matchs : 9 matchups sur 11 dans la marge d'erreur en deux manches gagnantes. Écarts : Vex–Fiora et Diana–Kai'Sa.

## Phase 4 – choix
- Joueurs gelés avant la série (commit « Fin de la phase 2 »), réglage mc:n=6,rep=2. Aucune partie d'apprentissage n'est comptée dans le rapport.
- Deux manches gagnantes : champs de bataille tirés au sort sans remise, le perdant commence la manche suivante, side permis dès la 2e manche
  (Tournament Rules 403, 406, 407). Le perdant choisit toujours de commencer, car c'est ce qui gagne le plus ici.
- Side : plan calculé avec le joueur simple, gardé seulement s'il gagnait aussi dans 24 parties avec le joueur avancé.

## Deuxième série (500 parties par matchup)
- Joueurs figés : `mc:n=12,rep=2,deep=4,plus=4,util=1`. Mêmes decks, même mulligan, même side que la première série, graines nouvelles.
- 14 000 parties en une manche (`parties/serie2-bo1.jsonl.gz`) et 1 400 matchs en deux manches gagnantes (`parties/serie2-bo3.jsonl.gz`).
- Vérifié sur 2 800 de ces parties : aucun sort de force joué dans un affrontement sans adversaire.
- `data/stats1.json` : statistiques de la première série ; `data/stats.json` : celles de la deuxième.
- Parties jouées avec la copie compilée (`tools/compiler.py`), contrôlée par 6 400 parties identiques et les 185 tests.
- Essais de cartes et valeur des cartes : non refaits, ils viennent de la première série.

## 100 parties de Draven contre une légende au hasard
- 53 victoires. Rejouées avec les leçons (`util=3`) : 52. Avec en plus la réflexion longue (`loin=24`) : 48. Aucune des deux options n'est retenue ; le joueur fort reste `util=2`.
- Un coup jugé mauvais par des suites jouées vite est souvent une fausse alerte : le vérifier avec un joueur qui réfléchit, puis sur des graines nouvelles.
- Détail dans `parties/draven-100/`.

## Entraînement en boucle (31 décembre 2026)
- Estimation d'une position réapprise avec des arbres de décision (`data/arbres.json`, `tools/arbres.py`) : perte 0,539 → 0,503 sur des parties non vues. Seule, elle ne fait pas mieux jouer (49,2 % ± 4,5).
- Suites imaginées corrigées par ce que choisit le joueur avancé (`data/imite.json`, `riftbound/imite.py`, `tools/imiter.py`) : le joueur rapide passe à 56,2 % ± 0,6 contre l'ancien (8 000 paires).
- Les deux ensemble, joueur avancé (`n=8,rep=2`) : 56,2 % ± 3,5 contre l'ancien (266 paires, graines nouvelles). Contre les suites apprises seules : 53,2 % ± 3,9, non prouvé.
- Sans la règle de Stranger, au tour 3 de la partie 100, le nouveau joueur cache une carte seul (12 fois sur 12, puis 6 sur 12 avec la version suivante), mais Tornado Warrior plutôt que Stranger.
- Horizon de deux tours : moins bon (43,6 % ± 5,7). Interdire de reculer d'un champ tenu : -7,5 ± 11,2, donc pas une erreur démontrée.
- Joueur fort : `mc:n=12,rep=2,deep=4,plus=4,plan=2,fin=600,util=2,im=1,wf=1`.
- Parties : `parties/entrainement/` (2439 parties d'entraînement, 24 finales rejugées, une partie lisible).

## Réflexion maximale (`tools/reflexion.py`)

Chaque décision importante est jouée jusqu'à la fin par deux joueurs avancés, 16 à 64 fois par coup. Environ 40 minutes par partie.
Draven contre Fiora, graine 20270101 : 8-3, voir `parties/entrainement/draven-fiora.md`. Le gain de niveau n'est pas mesuré (une seule partie).
Fautes corrigées : carte cachée perdue avec son champ (Cull the Weak, puis recul de la dernière unité).

## Jouer contre Claude sur téléphone (`web/`)

Page web privée : le moteur et le joueur fort tournent dans le navigateur, compilés en WebAssembly, environ deux fois plus lents qu'ici.
Essais : 490 parties avec un humain qui joue au hasard, sans erreur ni secret montré ; parties entières dans la page sur un petit écran.

### 1er janvier 2027, après les 4 premières parties de l'utilisateur
- Hextech Ray lancé sur mon propre Plundering Poro : sorts de dégâts interdits sans cible adverse (0 fois sur 12 à cette position, test ajouté).
- Légende de Fiora avec Kayle : l'effet avait bien été utilisé au tour 6, mais le récit cachait les runes canalisées épuisées. Elles sont affichées.
- Bilan de fin de partie dans la page (`web/jeu.py`, `Relecture`) : choix de l'humain rejoués avec des mains et pioches tirées au hasard ;
  un écart n'est montré que s'il se confirme sur 40 tirages neufs. Il retrouve les erreurs d'Azir (tour 12) et de Vex (tour 9).

### Nuit du 1er au 2 janvier 2027
- Runes : l'énergie d'une rune recyclée non utilisée reste disponible jusqu'à la fin du tour (énergie flottante) ; un Gold est toujours dépensé avant de recycler une rune.
- Un joueur ne contre plus jamais son propre sort. Nouveaux decks : Riven, Kennen Mid Range.
- Joueur rapide : Riven +13,2 ± 1,1, Kennen Mid Range +8,9 ± 1,0. Réglages de Draven par adversaire : utiles au joueur rapide, rien de prouvé pour le joueur fort.
- 935 parties fortes de Draven contre Fiora, Vex, Diana et Rek'Sai : voir `parties/draven-nuit/README.md`.
