# Plans de jeu des decks, expliqués par le joueur

Réglages : `data/plans.json`. Code : `riftbound/policy.py` (fonctions `tenue`, `juge`, `baron`, `jeter`, `bonus`, `renfort`).
Joueur avancé : `plan=0` sans plan, `plan=2` plan dans les coups (défaut), `plan=3` plan aussi dans l'évaluation.

## Vex
- Sécuriser un champ et le tenir : la légende fait piocher à chaque champ tenu. Gagner à la longue grâce aux cartes en main.
- Poser vite plusieurs unités sur ce champ et y cacher des cartes. Sans moyen de défendre, développer à la base.
- Bedeviling Stranger : le cacher sur un champ avec 2 unités. Avec lui et l'attaquant cela fait 4 : l'attaquant repart en main.
- Astral Heron sur un champ : pendant le tour adverse, dévoiler une carte cachée, puis jouer Switcheroo ou Rebuke presque gratuitement.
- Pièges : Scuttle Crab + Switcheroo ; Steel Paws + Tornado Warrior caché.

| Mesure | Sans plan | Avec plan (`plan=3`) |
|---|---|---|
| Champs tenus par partie (84 parties) | 2,50 | 3,08 |
| Pioches de la légende | 2,13 | 2,69 |
| Stranger joué caché / posé de la main | 0,55 / 1,10 | 1,18 / 0,50 |
| Victoires, 420 parties | 43,6 % | 46,4 % (+2,9 ± 5,5) |
| Victoires, 372 autres parties (avant la correction de Tideturner) | 43,5 % | 44,9 % (+1,3 ± 5,3) |

Contre Kennen, le plan fait moins bien dans les deux essais (60 -> 43 %, 55 -> 40 %) : à comprendre.

**Nouvelle liste depuis le 30 décembre 2026** : celle d'andurieldani (25e à Las Vegas), envoyée par le joueur. Toutes les mesures ci-dessus
et tout le rapport portent sur l'ancienne liste (bsweitz, `data/anciens.json`). À refaire quand tous les plans seront reçus :
réglages du joueur, mulligan mesuré (retiré : une règle générale le remplace) et plans de side (vidés).

### Partie modèle : Vex - Rek'Sai, 8-3 (1er janvier 2027, `parties/humain/parties.jsonl`, 4e partie)
Jouée par l'utilisateur, qui la donne comme la bonne façon de jouer le deck (matchup facile pour Vex, dit-il).
- Tour 2 : Steel Paws et Tideturner à la base. Tour 4 : elles prennent chacune un champ, puis Vex arrive sur un champ déjà pris, Switcheroo est
  caché sous Vex, une deuxième Steel Paws rejoint l'autre champ et Bedeviling Stranger y est caché (2 unités).
- Tour 6 : deux champs tenus, puis repli sur celui de Vex et développement à la base. Tour 7 : Switcheroo caché gagne le combat.
- Tour 8 : Astral Heron, puis Switcheroo gratuit avec Scuttle Crab pour prendre l'autre champ.
- Seule erreur, reconnue : tour 9, Switcheroo dévoilé en réponse à Hidden Blade (idée : profiter de la réduction du Heron avant sa mort) ;
  le garder pour le combat était meilleur (100 contre 70 %, 200 essais).
- Le simulateur, lui, finissait son tour 4 après Vex. Réglage `dev=4` : avant de finir avec une unité jouable, comparer par des parties entières.
  Il continue alors 15 fois sur 24 au lieu de 5. Parties entières (36 paires, réglage plus lourd) : 16 -> 14 victoires, 3 parties touchées : rien de prouvé.

## Kennen
- Développer beaucoup de petites unités (Hunting Dog, Traveling Merchant, tentacules d'Up from the Deep).
- Mettre Baron Nashor à la défausse (champs, Merchant, Lightning Rush), puis le rejouer avec The Harrowing ou, mieux, Soulgorger.
- Ne jamais jeter Soulgorger si une autre carte peut l'être ; un double (deuxième Illaoi) part d'abord.
- Baron en jeu : cacher Tideturner et Bedeviling Stranger pour le protéger et le déplacer pendant le tour adverse.

| Mesure | Sans plan | Avec plan (`plan=3`) |
|---|---|---|
| Soulgorger ou Harrowing jetés par partie (84 parties) | 0,14 | 0,05 |
| Baron en jeu | 64 % | 67 % |
| Victoires, 420 parties | 57,6 % | 56,4 % (-1,2 ± 5,0) |

Dans la deuxième série (875 parties) : Baron arrivé en jeu, environ 57 % de victoires ; jamais arrivé, 32 %.

## Azir
- Priorité 1 : poser un équipement par tour pour activer la légende (un Sand Soldier par tour) ; 3, 4 ou 5 équipements par partie.
- Cacher Guards!, Hidden Blade, Back Off : pour piocher, ou pour tenir un champ en bonus.
- Prendre des champs tout en gardant une base solide de soldats, et arriver à 6 points avec Arise! en main.
- Dernier tour : conquérir un côté avec soldats et équipements, puis Azir accéléré ou Arise!, et amener les jetons de l'autre côté
  avec l'effet d'attaque d'Azir. Garder Arise! et Azir pour ces tours-là, ne pas les jouer à la légère.
- Attaquer en plusieurs fois, en déplaçant les équipements d'un soldat à l'autre, pour ne pas tout perdre sur un Switcheroo ou un stun.
- Accepter les échanges : un Sand Soldier se refait et l'équipement reste sur le terrain ; l'adversaire perd de vraies cartes.
- Garder Defy pour les sorts qui détruisent les équipements.

Ce que font les joueurs actuels (875 parties de la série 2, relues) :
| Mesure | Résultat |
|---|---|
| Tours avec un équipement joué | 4,4 sur 6,5 |
| Victoires avec 1-2 / 3 / 4 / 5 / 6 / 7+ équipements | 29 / 47 / 43 / 37 / 32 / 32 % |
| À 6 points ou plus : Arise! en main / pas en main | 63 % (162 parties) / 45 % (344) |
| Arise! joué avant 6 points | 607 fois sur 825 |
| Azir joué à 0 point / à 6 ou 7 points | 464 / 41 fois sur 893 |
| Azir accéléré | 179 fois sur 893 |
| Tours avec plusieurs attaques | 0,48 par partie |

À programmer : garder Arise! et Azir pour finir, chercher le tour gagnant à deux champs, attaquer par vagues, réserver Defy.

## Fiora
- Laisser le début de partie à l'adversaire. Canaliser vite : rendre Fiora ou Kayle Mighty (5+) avec équipements, sorts, buffs ou champs.
- Carte la plus importante : Rift Herald, presque obligatoire à chaque partie. Le jouer vite, conquérir et tenir avec lui ;
  son déplacement cherche de grosses unités (Elder Dragon, Mordekaiser).
- S'il meurt, son Deathknell pose Mordekaiser, Elder Dragon ou un autre Rift Herald : en garder un en main.
- Si l'adversaire veut le renvoyer en main (Star-Crossed, Bedeviling Stranger, Rebuke) : répondre avec Sacrifice, piocher 2 et poser une grosse unité.
- Plus la partie est lente, plus Fiora est avantagée.

Ce que font les joueurs actuels (875 parties de la série 2, relues ; Fiora y gagne 62 %) :
| Mesure | Victoires |
|---|---|
| Rift Herald et Elder Dragon ou Mordekaiser posés | 69 % (453 parties) |
| Rift Herald seul / aucun des trois | 55 % (109) / 54 % (76) |
| Rift Herald jamais posé | 55 % (313) |
| Partie de 5 tours de Fiora ou moins / 6 ou 7 / 8 et plus | 43 / 66 / 64 % |

Runes au début des tours 1 à 5 : 2,6 / 4,6 / 6,9 / 9,1 / 10,0. Rift Herald posé au plus tard au tour 4 dans 346 parties sur 875.

À programmer : chercher et garder Rift Herald, garder une grosse unité en main pour son Deathknell, répondre à un renvoi en main avec Sacrifice.

## Kai'Sa
- Début et milieu de partie : jouer peu, tuer les unités adverses avec les sorts pour l'empêcher de marquer et de se développer.
  Hextech Ray quand il veut conquérir un champ ; Falling Star avec Stupefy ou Smoke Screen contre une unité de 4 de Might ou plus.
- Dépenser peu de runes, payer les sorts avec la légende, atteindre vite 8 runes.
- À 8 runes : The Empyrean (pioche 2). Ensuite Thousand-Tailed Watcher ; Watcher + Bellows Breath tue beaucoup d'unités d'un coup.
- Combo principal : Watcher ou Empyrean sur un champ, Temporal Breach caché, attendre l'attaque.
  - l'adversaire vise mon unité avec un sort : Breach dessus, le sort part dans le vide et l'effet d'arrivée se refait ;
  - il renforce la sienne (Punch First, Discipline) : Breach sur elle, elle perd tous ses bonus.
- Time Warp : garder pour clore la partie en tenant un champ une fois de plus. Carte clé de certains matchups.

Ce que font les joueurs actuels (875 parties de la série 2, relues ; Kai'Sa y gagne 66 %) :
| Mesure | Résultat |
|---|---|
| Runes au début des tours 4 et 5 | 8,1 et 9,7 |
| Empyrean joué / jamais joué | 69 % (653) / 57 % (222) |
| Time Warp joué / jamais joué | 78 % (376) / 57 % (499) |
| Time Warp joué à 5 points ou plus | 225 fois sur 429 |
| Hextech Ray pendant le tour adverse | 376 fois sur 757 |
| Temporal Breach caché | 31 fois, pour 508 jouées en tout |
| Temporal Breach pendant le tour adverse / pour esquiver un sort | 16 / 5 fois |
| Temporal Breach sur Empyrean / Watcher | 166 / 76 fois, presque toujours pendant son propre tour |

Cause : dans les règles simples, Temporal Breach n'existe ni comme réponse à un sort ni comme carte de combat (`c_react`, `flip`).
À programmer : cacher Breach sous Watcher ou Empyrean, esquiver, annuler les bonus adverses, Time Warp en fin de partie.

## Diana (le joueur précise qu'il connaît moins ce deck)
- Contrôler la partie avec Gust, Moonfall et Stupefy.
- Début de partie : gagner les affrontements avec Diana, Lunari et piocher des sorts grâce à son effet.
- Fin de partie : comme Kennen, défausser une grosse unité puis la ramener avec Soulgorger : The Empyrean (aussi important que chez Kai'Sa) ou Baron Nashor.
- Complément tiré du guide riftbound.gg (STRATEGIE.md), pas du joueur : Retreat sur The Empyrean pour le rejouer ; payer les sorts d'affrontement
  avec la légende ; protéger ses unités, car elle ne gagne pas par la force brute.

Ce que font les joueurs actuels (875 parties de la série 2, relues ; Diana y gagne 30 %) :
| Mesure | Victoires |
|---|---|
| Baron Nashor arrivé en jeu / jamais | 41 % (500) / 17 % (375) |
| Soulgorger arrivé en jeu / jamais | 34 % (558) / 24 % (317) |
| The Empyrean arrivé en jeu / jamais | 32 % (557) / 28 % (318) |
| Ni Empyrean ni Baron | 8 % (132) |
| Diana, Lunari en jeu au tour 1 / au tour 2 | 22 % (319) / 36 % (395) |

Soulgorger défaussé 102 fois ; Stupefy joué 595 fois pendant son propre tour contre 229 pendant le tour adverse ; effet de Diana : 1,2 fois par partie.
À programmer : même plan de défausse que Kennen, avec The Empyrean en plus ; ne jamais jeter Soulgorger ; sorts de contrôle gardés pour les combats utiles.

## Rek'Sai
- Marquer par doubles conquêtes : 2, 4, 6 puis 8 points. Laisser une unité sur chaque champ pris, vouée à mourir, sans la défendre.
- Pendant ce temps, développer beaucoup de petites unités à la base pour la double conquête du tour suivant.
- À chaque conquête, utiliser la légende : petites unités, ou sorts qui tuent (Falling Star, Cull the Weak).
- Cull the Weak : tuer sa propre unité qui vient de conquérir, elle a déjà rapporté son point.
- Ne pas chercher à tenir un champ : le deck conquiert à chaque tour.

Ce que font les joueurs actuels (875 parties de la série 2, relues ; Rek'Sai y gagne 51 %) :
| Mesure | Résultat |
|---|---|
| Victoires avec 0 / 1 / 2 / 3 tours de double conquête | 36 % (308) / 55 % (407) / 70 % (147) / 92 % (13) |
| Tours de double conquête, par partie | 0,85 sur 6,35 tours |
| Conquêtes / champs tenus, par partie | 4,65 / 2,40 |
| Légende utilisée | 3 449 fois pour 4 071 conquêtes ; une carte jouée 2 361 fois |
| Cull the Weak tue une unité à la base / sur un champ | 299 / 230 fois |
| Victoires en 5 tours ou moins / 6-7 / 8 et plus | 63 / 52 / 30 % |

À vérifier par des essais : les champs tenus donnent environ un tiers des points de Rek'Sai dans ces parties. Ne rien dépenser pour tenir,
mais garder le point quand l'adversaire ne reprend pas le champ.
À programmer : préparer la double conquête, une seule unité par champ si possible, Cull the Weak sur l'unité qui a conquis.

## Draven (deck choisi par le joueur pour son tournoi)
- Développer de bonnes unités et gagner des combats : la légende fait piocher à chaque combat gagné.
- Spinning Axe et Long Sword en réaction pendant un combat ; Gust, Rebuke et Star-Crossed pour gagner le combat en retirant une unité.
- Attaquer avec Cleave et les unités à Assault ; défendre avec Bedeviling Stranger ou Switcheroo cachés. Tenir un champ quand on a de bonnes cartes à cacher, sinon attaquer.
- Contre Rek'Sai : beaucoup d'unités. Contre Fiora et Kai'Sa, aux unités plus grosses : Star-Crossed, Switcheroo, Rebuke.
- Draven, Showboat est très fort en fin de partie. Ferrous Forerunner est une très bonne carte.
- Spinning Axe se détruit si son porteur meurt : la garder pour Kai'Sa ou une unité de 4 de Might ou plus.

Série 2 relue (875 parties, 58 %) : 0 / 1 / 2 / 3 / 4 / 5 combats gagnés = 0 / 21 / 49 / 69 / 76 / 83 % de victoires.
Armes posées sur moins de 4 de Might : 725 sur 1 363. Showboat joué ou non : 58 % dans les deux cas.
À noter : Cleave n'est pas dans la liste actuelle de Draven (ni dans le side).

## Plans programmés (joueur rapide, avec le plan contre sans le plan)
| Deck | Écart en points de victoire |
|---|---|
| Draven | +4,3 ± 1,4 (graines nouvelles, 4 900 parties) |
| Rek'Sai | +3,4 ± 1,5 |
| Kai'Sa | +1,2 ± 0,9 |
| Kennen | +1,0 ± 1,4 |
| Diana | +0,9 ± 1,4 |
| Fiora | -0,1 ± 1,3 |
| Azir | -0,1 ± 1,8 |

Azir, précision du joueur : jouer Arise! dès 3 équipements, idéalement 4 ; garder plutôt Azir, Sovereign pour finir.
Mesure : la règle sur Arise! ne change rien (0,1 ± 1,2). Garder Azir pour la fin coûtait 2,1 points environ dans le même essai
(25,6 % contre 27,8 %, 300 graines) : cette partie de la consigne n'est donc pas activée (réglage `finir`).

Azir, début de partie (consigne du joueur) : chaque tour, d'abord un équipement et un Sand Soldier avec la légende. Avec Hall of Legends :
équipement, soldat, conquête, 1 énergie pour redresser la légende, deuxième soldat. Garder Azir, Sovereign pour plus tard.
- Défaut corrigé : un nouveau soldat volait l'équipement d'un autre au lieu de prendre le libre, et Eye of the Herald comptait pour zéro
  (réglage `soldat`). Gain d'Azir : +3,8 ± 1,5 contre Draven, +1,8 à +2,9 contre les six autres (joueur rapide).
- Garder Azir pour la fin (`finir`) : environ +3 points contre Kai'Sa (activé), rien de net ou un peu moins bien ailleurs.

## Prévoir le tour suivant (consignes du joueur, tous les decks)
- Défausse (Traveling Merchant) : garder The Empyrean tant que ni Soulgorger ni The Harrowing n'est en main, et garder une grosse unité
  jouable au prochain tour (Mega-Mech avec 7 énergies).
- Cacher Bedeviling Stranger seulement avec 2 unités sur place ; ne cacher aucune carte si la rune recyclée empêche la grosse unité du tour suivant.
- Avant de finir le tour, cacher Bedeviling Stranger sur le champ où j'ai déjà 2 unités, surtout pour protéger Vex, Apathetic. Réglage `abri=.1`
  du joueur avancé. Partie 100, tour 3 (60 suites) : Draven attaque 27 % → 0 %, Vex tient au tour 5 73 % → 100 %, victoires 65 % → 67 % (± 16).
  Parties entières de Vex (70 paires) : 26 → 31 victoires, +7 ± 8, 12 parties changées ; encourageant, pas prouvé.
- Toujours dévoiler la carte cachée, quelle qu'elle soit, quand je vais perdre son champ : sinon elle est perdue pour rien. Sur Cull the Weak,
  dévoiler l'unité cachée et sacrifier la moins forte. Cette consigne passe avant toutes les autres (`perdu`, `derniere`, `offrande`, `sauver`).
  Joueur avancé court, 200 parties : 27 cartes perdues pour rien → 10. Joueur rapide, 6 931 paires : 50,2 % ± 0,1.
- Ne jamais reculer la seule unité d'un champ où ma carte est cachée : le champ et la carte seraient perdus pour rien.
- Ne pas dévoiler Stranger quand personne n'attaque son champ : elle sert encore de bluff.
- Bouger avant de poser des unités quand on a un sort de combat en main : l'énergie reste libre.
Mesures (joueur rapide, 11 200 parties par règle) : règle sur les cartes cachées +0,6 ± 0,4, Draven +2,8 ± 1,6 ; défausse 0,0 ± 0,1.
Joueur avancé, toutes les consignes ensemble : -4 ± 9 points sur 80 paires de parties, donc aucun effet prouvé sur les victoires ;
les sorts de force inutiles passent de 15 sur 29 à 2 sur 28, les cartes cachées pour rien de 14 sur 129 à 0 sur 128.
« Bouger avant » appliqué à la lettre par le joueur rapide coûte 3,0 ± 1,8 points à Draven : seul le joueur avancé l'utilise, quand les deux ordres se valent.

## Mulligan (consigne du joueur, tous les decks)
Sans unité jouable au premier tour, changer 2 cartes pour en chercher une (Azir : équipement + légende). S'il y en a une seule, la garder.
Mesure sur 16 800 parties (joueur rapide) : +0,3 ± 0,4 point en moyenne ; Vex +1,2 ± 1,0 ; aucun deck n'y perd nettement.

## Sorts de force (consigne du joueur, tous les decks)
Discipline, Stupefy, Cleave... ne se jouent que s'ils changent quelque chose : combat, unité tuée ou unité sauvée. Jamais juste pour piocher,
jamais sur l'unité adverse. Stupefy : jamais sur sa propre unité ; permise pour préparer une carte jouée juste après (Gust, sort de dégâts).
La pioche est un bonus, pas une raison. Option `util=2` du joueur avancé (Fiora garde l'ancienne règle, car elle renforce ses unités hors combat).

## Carte cachée d'un deck violet (consigne du joueur, tous les decks)
- Contre Kennen, Vex et les autres decks violets : attaquer avec de petites unités et proposer des échanges, pour ne pas tout perdre
  sur Bedeviling Stranger ou Switcheroo.
- Réglage `prudent` : +1,0 ± 0,6 point sur des graines nouvelles (7 000 parties avec, 7 000 sans, joueur rapide).

## Draven contre Rek'Sai
Le joueur juge ce matchup très favorable à Draven. Mesures et explications : parties/draven-bo3-serie2/README.md.

## Draven contre Kennen, Kai'Sa et Fiora (conseils du joueur)
- Kennen : gagner des combats tôt contre ses petites unités ; sans Baron Nashor, Draven est favori.
- Kai'Sa : matchup compliqué ; Star-Crossed et Rebuke importants.
- Fiora : Ferrous Forerunner ; garder Star-Crossed pour Elder Dragon et Mordekaiser ; gérer Rift Herald au plus vite.
Mesures : parties/draven-trois-matchups/BILAN.md.

Reste à faire : mesurer les plans avec le joueur avancé.
