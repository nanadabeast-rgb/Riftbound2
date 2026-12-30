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

## En attente
Plans d'Azir, Draven, Diana, Fiora, Kai'Sa et Rek'Sai. Aucun réglage ni série de parties avant de les avoir tous.
