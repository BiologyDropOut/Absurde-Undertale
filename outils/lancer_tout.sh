#!/bin/bash
# Traduit tout le jeu puis installe le mod. Si on le coupe, relancer la même commande :
#     bash lancer_tout.sh
# La progression s'affiche dans travail/journal.txt. L'ordinateur est empêché de se mettre en veille.
cd "$(dirname "$0")"
PY="$(python3 -c "import json;print(json.load(open('config.json'))['python'])")"
exec systemd-inhibit --what=sleep:idle --why="Traduction Undertale" \
    bash -c '"$0" -u 2_traduire.py && "$0" -u 3_injecter.py && echo FINI' "$PY" >> travail/journal.txt 2>&1
