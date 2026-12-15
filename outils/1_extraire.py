#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ÉTAPE 1 : extraire tous les textes anglais du jeu.

Comment ça marche (en version PHP) :
  Undertale range ses textes dans un grand tableau associatif, un peu comme
      $textes = ["item_name_1" => "Monster Candy", "obj_torielhouse_12" => "* Bonjour.../", ...];
  Ce tableau est construit par un script du jeu nommé "textdata_en", caché dans data.win.
  On demande à UndertaleModTool de "décompiler" ce script (le retransformer en texte lisible),
  puis on lit chaque ligne  ds_map_add(global.text_data_en, "clé", "valeur");

Résultat : travail/textes.json  ->  {"clé": "texte anglais", ...}
"""
import json, os, re, subprocess, sys

ICI = os.path.dirname(os.path.abspath(__file__))
CONFIG = json.load(open(os.path.join(ICI, "config.json"), encoding="utf-8"))
TRAVAIL = CONFIG["dossier_travail"]
os.makedirs(TRAVAIL, exist_ok=True)

def main():
    dossier_dump = os.path.join(TRAVAIL, "decompile")
    fichier_gml = os.path.join(dossier_dump, "CodeEntries", "gml_Script_textdata_en.gml")
    if not os.path.exists(fichier_gml):
        print("Décompilation du script de textes avec UndertaleModTool (1 à 5 minutes)...")
        subprocess.run([CONFIG["utmt"], "dump", CONFIG["data_win_original"], "-o", dossier_dump,
                        "-c", "gml_Script_textdata_en"], stdin=subprocess.DEVNULL, check=True)

    # Chaque ligne ressemble à : ds_map_add(global.text_data_en, "cle", "valeur");
    motif = re.compile(r'^ds_map_add\(global\.text_data_en, "([^"]*)", (.*)\);$')
    textes = {}
    for ligne in open(fichier_gml, encoding="utf-8"):
        m = motif.match(ligne.rstrip("\n"))
        if not m:
            continue
        cle, valeur = m.groups()
        # La valeur est entourée de "..." ou de '...' (GameMaker 1 n'a pas de caractère d'échappement)
        if len(valeur) >= 2 and valeur[0] == valeur[-1] and valeur[0] in "\"'":
            valeur = valeur[1:-1]
        else:
            continue  # valeur calculée (rare) : on n'y touche pas
        textes[cle] = valeur

    sortie = os.path.join(TRAVAIL, "textes.json")
    json.dump(textes, open(sortie, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(textes)} textes extraits -> {sortie}")

if __name__ == "__main__":
    main()
