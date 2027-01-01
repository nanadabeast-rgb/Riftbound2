# Nuit de Draven (1er au 2 janvier 2027)

Toutes les parties sont jouées par le programme, sans appel à un modèle d'IA. Chaque joueur ignore la main et les pioches de l'autre.

## Pourcentages de victoire de Draven (935 parties entre deux joueurs forts, règle des runes corrigée)

| Contre | Total | En commençant | En second |
|---|---|---|---|
| Rek'Sai | 77 % ± 5 | 85 % | 70 % |
| Diana | 57 % ± 6 | 72 % | 43 % |
| Vex | 46 % ± 6 | 57 % | 34 % |
| Fiora | 42 % ± 6 | 56 % | 28 % |

Par ordre de jeu, la marge est de 7 à 9 points. Commencer vaut entre 15 et 29 points de victoire.

## Ce qui fait gagner

- Tenir un champ 4 fois ou plus : 71 à 93 % selon l'adversaire. Deux fois ou moins contre Fiora ou Vex : moins de 15 %.
- Empêcher l'adversaire de tenir : Fiora et Vex perdent presque toujours quand elles marquent deux fois ou moins en tenant.
- Gagner 3 combats ou plus : 62 % (Fiora) à 74 % (Vex).
- Finir avant le tour 16.
- Contre Fiora, choisir Black Rose Sanctum (51 %, contre 41 % et 33 %) et ne pas garder Edge of Night en main de départ.

Tous les chiffres sont dans `chiffres.txt`. Ces liens ne prouvent pas une cause : un joueur qui gagne tient aussi plus souvent ses champs.

## Ce qui n'a pas marché

- Les réglages appris par adversaire aident le joueur rapide (+1 à +3 points), mais pas le joueur fort : −2 ± 5,5 points sur 468 parties jouées avec et sans.
- La recherche automatique d'erreurs donne surtout de fausses alertes. Sur les 24 plus gros écarts trouvés, rejoués par un joueur qui réfléchit, l'écart moyen est de 4 points au lieu de 40.
  Erreurs confirmées : cacher Evelynn au tour 2 contre Fiora ; jouer Long Sword dans un affrontement perdu ; finir le tour sans jouer Gust quand il libère un champ contre Vex.

## Side

| Contre | Retirer | Mettre | Gain (joueur rapide) |
|---|---|---|---|
| Fiora | 2 Edge of Night | Ferrous Forerunner, Bedeviling Stranger | +4,9 ± 1,6 |
| Rek'Sai | 2 Spinning Axe, Long Sword, Kha'Zix | 2 Gust, Reckless Innovator, Ferrous Forerunner | +5,8 ± 1,1 |
| Vex, Diana | rien | rien | aucun plan utile trouvé |

Contre Fiora, entre deux joueurs forts et sur les mêmes 233 parties : 42 % → 52 % (+10 ± 8).
Contre Rek'Sai, même contrôle : 77 % → 82 % (+5 ± 7) : même sens que le joueur rapide, mais pas prouvé seul.
Ne pas retirer Edge of Night de la liste de base : −1,9 ± 1,6 contre Vex, rien de net contre Diana, Azir, Kennen et Kai'Sa.
Détail dans `side-controle.txt`.

## Fichiers

- `fortes.jsonl.gz` : 935 parties, nouvelle règle. `fortes-sans-reglages.jsonl.gz` : 468 parties de contrôle.
- `fortes-ancienne-regle.jsonl.gz` : 400 parties jouées avant la correction des runes, non comptées dans le tableau.
- `side-rapides.jsonl.gz` : 40 000 parties rapides avec des échanges au hasard.
- `fortes-side-fiora.jsonl.gz` : 233 parties fortes avec le side contre Fiora.
- `fortes-side-reksai.jsonl.gz` : 233 parties fortes avec le side contre Rek'Sai.
