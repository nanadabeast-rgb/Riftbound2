# Leçons apprises en jouant

Méthode : jouer une série, relire des parties perdues, corriger, puis faire jouer l'ancien joueur contre le nouveau.
On garde la correction seulement si elle gagne plus. « ± » = marge d'erreur à 95 %. Un écart plus petit que la marge ne prouve rien.

## Joueur simple (règles fixes)
| Erreur vue dans les parties perdues | Correction | Mesure | Gardé ? |
|---|---|---|---|
| Azir empile ses équipements sur un défenseur alors que l'adversaire va marquer son dernier point | calculer le danger de défaite et reprendre un champ d'abord | +1,8 % ± 1,1 | oui |
| Temporal Breach gaspillé sur une unité adverse au lieu de servir de coup double | viser les unités alliées à effet d'arrivée | Kai'Sa +5, Diana +3 | oui |
| Runes laissées ouvertes sans aucune réaction en main ; deux équipements sur la même unité | dépenser ; répartir | dans le même essai | oui |
| Garder une carte cachée puis l'utiliser pendant son propre tour, sans besoin | elle vaut plus pendant le tour adverse | 0,0 % ± 1,2 | oui (sans effet mesurable) |
| Sacrifice joué trop tôt | règle spéciale | aucun gain | non |
| Garder au mulligan des sorts de réponse chers | mulligan mesuré par simulation : 200 000 parties où les cartes sont rendues au hasard | **+6,2 % ± 0,9**, puis +1,1 % ± 0,7 avec plus de parties | oui |
| Les mêmes réglages pour tous les decks | chaque réglage bouge au hasard dans 48 000 parties, on garde le sens qui gagne, deck par deck | **+5,6 % ± 0,6** puis +2,3 % ± 0,6 | oui |
| Encore deux tours de réglage | – | 50,3 et 49,6 % ± 0,9 : plafond atteint | arrêté |

Ce que les réglages par deck ont appris (sens des changements) :
- **Draven, Kai'Sa, Rek'Sai, Fiora** : poser les nouvelles unités **à la base**, pas en renfort sur un champ déjà tenu. C'est la leçon la plus forte (+4 à +8 points par cran) : une unité à la base peut attaquer n'importe quel champ au tour suivant et n'est pas prise dans un combat perdu.
- **Vex, Kennen, Draven** : jouer une unité vaut plus qu'on ne le pensait, surtout le champion (Vex Apathetic +4).
- **Diana** : ne pas jeter Retreat, Ride the Wind et Gust dans un affrontement seulement parce que c'est possible (−3 points).
- **Fiora** : garder Sacrifice et Punch First pour un combat qui change vraiment de camp.
- **Tous** : pendant un affrontement, passer plus souvent. Un sort qui ne change pas le résultat du combat est un sort perdu.

## Joueur avancé (simulations sans information cachée)
| Essai | Mesure | Gardé ? |
|---|---|---|
| Juger la position avec des poids appris au lieu de poids écrits à la main | 62,5 % ± 6,8 | oui |
| Regarder un tour de plus / aller jusqu'à la fin de la partie | 45,6 % ± 5,5 / 29,7 % ± 7,9 | non |
| Se méfier davantage des petites différences (bruit) | 53,5 % ± 6,1 ; trop méfiant : 44,9 % ; pas du tout : 39,6 % ± 6,9 | réglage du milieu |
| Azir finissait son tour sans attaquer un champ libre : la suite imaginée gâchait ses cartes | étudier chaque coup de deux façons, continuer le tour ou s'arrêter là : 52,6 % ± 5,0 | oui |
| Nouveau joueur simple dans les simulations | 54,4 % ± 5,0 | oui |
| Poids réappris avec ce joueur | 51,6 % ± 4,3 | oui |
| Mulligan par la table plutôt que par simulation en début de partie | 50,3 % ± 5,0 : égal, mais plus rapide et facile à suivre pour vous | oui |
| Trois fois plus de simulations par coup | 58,1 % ± 7,6 | utile, mais 5 fois plus lent |
| Poids réappris sur 4 100 parties entre joueurs avancés | 53,7 % ± 4,3 | oui |
| Encore une fois, sur 7 100 parties | 52,9 % ± 4,3 | oui, puis joueurs gelés |

Contrôle : l'avancé bat le simple **87,9 % ± 4,0** (256 parties), alors que le simple est lui-même bien plus fort qu'au début.

Contrôle final : **92,2 % ± 3,3** contre le joueur simple (256 parties).

## Decks
| Essai | Mesure | Gardé ? |
|---|---|---|
| Plans de side, joueurs simples | 50,1 → 54,2 % (66 000 parties) | – |
| Les mêmes, joueurs avancés | 51,7 → 51,7 % (1 320 parties de chaque côté) : aucun gain | seulement les plans qui gagnent aussi ici |
| Kai'Sa : 2 Temporal Breach → Ferrous Forerunner + Unchecked Power | 65,8 → 69,9 %, +4,1 ± 3,0 | oui |
| Kai'Sa : Get Excited! + Bellows Breath → les deux mêmes cartes | 65,8 → 69,8 %, +4,0 ± 3,0 | oui, équivalent |

## Relecture par le joueur (partie 1, Azir – Kai'Sa)
| Remarque | Mesure | Conclusion |
|---|---|---|
| Tour 3 : Discipline jouée sur un champ sans adversaire | 84 des 588 Discipline d'Azir (14 %) sont dans ce cas. Interdire ce coup (option `util=1`) : +1,7 ± 4,0 points pour Azir (350 parties) | Vrai défaut, effet trop petit pour être prouvé. Règle conseillée : garder le sort |
| Tour 3, cette position précise | jouer 21,3 %, passer 22,7 %, écart 1,3 ± 5,5 (150 mondes) | non tranché |
| Tour 4 : Plundering Poro contre la recrue plutôt que Rockfall Path | attaquer 82 %, Rockfall 92 %, écart 10 ± 9 (100 mondes) | Rockfall semble meilleur |
| Protéger aussi les jetons avec Discipline (joueur simple) | 50,1 ± 0,6 (12 800 paires) | aucun gain, non gardé |

Outil : `python3 -m tools.rejuger` finit une partie de nombreuses fois depuis une position, avec chaque option.

## Joueur de la deuxième série (réflexion à plusieurs coups)
Chaque essai joue contre le joueur du premier tableau (`mc:n=6,rep=2`), mêmes decks, côtés échangés.
| Essai | Mesure | Gardé ? |
|---|---|---|
| Prévoir 3 à 5 coups avec aussi peu de simulations | 46,2 ± 7,7 deux fois | non : trop de bruit |
| Deux fois plus de simulations, 4 coups prévus (les deux joueurs), exploration prudente | 56,2 ± 5,0 | oui |
| La même chose avec la règle « pas de sort de force sans adversaire » | 53,9 ± 4,3 puis 52,4 ± 3,1 (1 024 parties) | règle gardée, effet non prouvé |
| Évaluation réapprise sur 8 400 parties | prédit mieux le vainqueur, mais 52,5 ± 4,3 en jeu | non |
| Moins de hasard dans les suites imaginées / moins de prudence | 49,2 et 50,5 ± 3,1 | non |
| Réfléchir plus longtemps quand deux coups sont presque égaux | 55,1 ± 4,3 | oui |
| **Tout ce qui est gardé, sur 1 024 parties neuves** | **54,9 ± 3,0** | joueur figé : `mc:n=12,rep=2,deep=4,plus=4,util=1` |

Vitesse : `tools/compiler.py` fabrique une copie compilée, 1,6 fois plus rapide. 6 400 parties comparées : toutes identiques.

## Relecture par le joueur (deuxième série, `parties/relire2/`)
Chaque position est rejouée jusqu'à la fin, avec chaque choix, dans les mêmes mondes (`python3 -m tools.position`).
| Remarque | Mesure | Suite |
|---|---|---|
| Partie 2, tour 6 : unité d'Azir condamnée au combat -> Hidden Blade sur **sa propre** unité pour piocher 2 | passer 20,0 %, viser le Bird 10,0 %, viser son Sand Soldier **46,5 %** : +26,5 ± 8,3 (200 mondes) | règle ajoutée ; contre une unité majeure, la tuer reste préféré |
| Partie 1, tour 7 : Rampage sur Plundering Poro au lieu de Thousand-Tailed Watcher | Poro 36,5 %, Watcher **55,0 %** : +18,5 ± 8,4 (200 mondes) | règle ajoutée : à coût égal, hors combat, ne pas tuer la petite unité si une bien plus importante mourrait aussi |
| Partie 1, tour 13 : Pit Rookie à la base plutôt qu'à Frozen Fortress | 28,0 contre 27,3 % : +0,7 ± 5,2 (300 mondes) | non tranché, pas de règle |
| Les deux règles, tous decks | 50,4 ± 3,1 (1 024 parties) | gain moyen non prouvé : ces situations sont rares |

Le cas « unité condamnée, Hidden Blade disponible, et pourtant je passe » arrivait dans environ 6 % des parties d'Azir.
Les récits indiquent maintenant les cartes regardées et recyclées.
