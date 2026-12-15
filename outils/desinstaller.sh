#!/bin/bash
# Désinstalle le mod : remet le data.win d'origine du jeu.
# Utilisation :  bash desinstaller.sh
ICI="$(cd "$(dirname "$0")" && pwd)"
JEU="$(python3 -c "import json;print(json.load(open('$ICI/config.json'))['jeu_dossier'])")"
if [ -f "$JEU/data.win.original" ]; then
    cp "$JEU/data.win.original" "$JEU/data.win"
    echo "Le jeu est revenu en version originale."
else
    echo "Aucune sauvegarde trouvée : le mod n'a jamais été installé (rien à faire)."
fi
