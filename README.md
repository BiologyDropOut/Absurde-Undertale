# Undertale traduit 22 fois

Un mod pour **Undertale** : tous les textes du jeu (dialogues, menus, objets, combats) sont passés
**22 fois** dans un traducteur automatique, à travers des langues très différentes
(japonais, amharique, zoulou, mongol...), avant de revenir en français. Résultat : un jeu burlesque et absurde.

> « La police a tué sept personnes. » (c'était : *With the power of seven human souls, our king...*)

## Installation (Windows)

Il te faut **Undertale** installé (Steam ou GOG, version anglaise). Ce mod ne contient pas le jeu.

1. Télécharge le fichier `.zip` de la dernière version dans l'onglet **Releases** de cette page, puis fais **clic droit > Extraire tout**.
2. **Ferme Undertale** s'il est ouvert.
3. Double-clique sur **`INSTALLER.bat`**, puis réponds `O` quand il te demande de confirmer le dossier du jeu.
4. Attends 1 à 3 minutes. Il télécharge un outil (environ 60 Mo), vérifie son empreinte, puis modifie le jeu.
5. Lance Undertale normalement.

Si Windows affiche « Windows a protégé votre ordinateur », clique sur **Informations complémentaires > Exécuter quand même** :
le fichier est un simple script, que tu peux ouvrir avec le Bloc-notes avant de l'exécuter.

### Revenir au jeu d'origine

Double-clique sur **`DESINSTALLER.bat`**. L'installation sauvegarde ton `data.win` d'origine sous le nom `data.win.original`
dans le dossier du jeu, et c'est lui que le désinstalleur remet en place. Tu peux aussi le recopier à la main.

## Ce qui est traduit, et ce qui ne l'est pas

- Traduit : dialogues, descriptions d'objets, noms de monstres et de lieux, textes de combat, menus.
- Les noms des personnages sont déformés de la même façon partout (Flowey devient « Flow », Papyrus « Pepyros »...).
- **Resté en anglais** : les textes dessinés dans des images (boutons FIGHT / ACT / ITEM / MERCY, logos, panneaux)
  et les commandes de combat (Check, Spare, Flee).
- **Les accents sont retirés** : la police d'Undertale n'a pas de lettres accentuées.
- Les textes courts (1 à 3 mots) passent par moins de langues (8, ou 4 pour un mot seul) : sinon un nom d'objet
  devient une phrase qui ne rentre plus dans le menu.

## Comment ça marche

Le jeu garde ses textes dans `data.win`, dans une grande table `clé -> texte`. Le dossier `donnees/` contient
**uniquement les textes traduits, rangés par clé** (pas le texte anglais d'origine). L'installeur télécharge
[UndertaleModTool](https://github.com/UnderminersTeam/UndertaleModTool) (licence GPL-3.0) et remplace chaque texte du jeu
par sa version traduite. Le jeu lui-même n'est ni inclus ni distribué.

Le dossier `outils/` contient les scripts Python qui ont produit la traduction (traducteur hors ligne
[NLLB-200](https://huggingface.co/facebook/nllb-200-distilled-600M) de Meta, sous licence CC-BY-NC 4.0 : usage non commercial).
Ils servent à refaire une autre version avec une autre graine aléatoire ou un autre nombre de traductions (`config.example.json`) ;
tu n'en as pas besoin pour jouer.

## Bugs connus

Le mod est en cours de test, il reste des défauts :

- **Blocages (soft lock) ou plantages possibles.** Deux causes ont été corrigées (code `/*` et changement de boîte `/` au milieu d'un texte), mais d'autres textes mal découpés peuvent encore figer ou faire planter le jeu, surtout dans les combats à plusieurs monstres. Si ça t'arrive, note le monstre, l'action et le message d'erreur, et ouvre un ticket (*Issue*).
- **Textes qui n'ont aucun sens.** C'est voulu, mais certaines traductions sont vides, tournent en boucle ou perdent des puces (`* `) au début des lignes (une vingtaine de textes).
- **Mise en page.** Les phrases trop longues sont coupées et finissent par « ... » ; certaines peuvent aussi déborder de la boîte.
- **Pas d'accents.** La police du jeu n'en a pas, ils sont retirés (« é » devient « e »).
- **Installeur Windows peu testé.** Il a été écrit sous Linux et n'a pas été éprouvé sur beaucoup de machines.
- **Images non traduites.** Les textes dessinés dans les images (boutons FIGHT / ACT / ITEM / MERCY, etc.) restent en anglais.

## Avertissements

- Projet de fans, **non officiel**, sans lien avec Toby Fox ni les éditeurs d'Undertale.
- Il faut posséder le jeu. N'envoie jamais de fichier du jeu (`data.win`, etc.) sur ce dépôt.
- Les traductions sont automatiques, volontairement absurdes, et peuvent contenir des contresens, des mots étranges ou des phrases
  qui n'ont aucun sens. Spoilers possibles : ce sont les vrais textes du jeu, déformés.
- Testé sur Undertale 1.08. L'installeur s'arrête sans rien modifier si le `data.win` ne ressemble pas à Undertale.

## Licence

Scripts : licence MIT (voir `LICENSE`). Les textes du jeu d'origine restent la propriété de leurs auteurs.
