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
