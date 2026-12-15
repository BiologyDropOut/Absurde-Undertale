#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ÉTAPE 3 : remettre les textes traduits dans le jeu.

1. Pour chaque texte : on recolle la traduction dans son "squelette" de codes, on recoupe les
   lignes, on retire les accents (la police du jeu n'en a pas) et on VÉRIFIE que tous les codes
   d'origine sont là. S'il en manque, on les rajoute à la fin ; si ça ne suffit pas, on garde
   le texte anglais (et on le signale dans le rapport).
2. UndertaleModTool fabrique un nouveau data.win à partir de l'original (jamais modifié).
3. On installe : l'original du jeu est sauvegardé une seule fois sous le nom data.win.original,
   puis remplacé par la version traduite. Pour revenir en arrière : bash desinstaller.sh

Utilisation :
    python 3_injecter.py --prototype     # installe la version prototype (20 textes)
    python 3_injecter.py                 # installe la version complète
    python 3_injecter.py --sans-installer   # fabrique le fichier sans toucher au jeu
"""
import argparse, json, os, re, shutil, subprocess, sys
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
from textcodes import decouper, recoller, verifier, retirer_accents, liste_codes

CONFIG = json.load(open(os.path.join(ICI, "config.json"), encoding="utf-8"))
TRAVAIL = CONFIG["dossier_travail"]

GARDES = {m.lower() for m in CONFIG["mots_gardes_en_anglais"]}

def est_commande(texte):
    return texte.strip(" *.").lower() in GARDES

def texte_final(original, traductions, glossaire):
    sq, us = decouper(original)
    if not us or all(est_commande(u.texte) for u in us):
        return original, []
    trads = [u.texte if est_commande(u.texte) else traductions.get(str(i), u.texte) for i, u in enumerate(us)]
    final = recoller(original, sq, us, trads, glossaire)
    if CONFIG["retirer_accents"]:
        final = retirer_accents(final)
    manquants = verifier(original, final)
    if manquants:
        # On rajoute les codes manquants juste avant la fin (/ ou %)
        m = re.search(r"[/%]*\s*$", final)
        final = final[:m.start()] + "".join(manquants) + final[m.start():]
        manquants = verifier(original, final)
    return final, manquants

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prototype", action="store_true")
    ap.add_argument("--sans-installer", action="store_true")
    args = ap.parse_args()
    nom = "prototype" if args.prototype else "complet"

    textes = json.load(open(os.path.join(TRAVAIL, "textes.json"), encoding="utf-8"))
    donnees = json.load(open(os.path.join(TRAVAIL, f"traductions_{nom}.json"), encoding="utf-8"))
    glossaire = donnees["glossaire"]

    remplacements, rapport, gardes = {}, [], 0
    for cle, trads in donnees["traductions"].items():
        original = textes[cle]
        if re.match(r"instructions_.*_key$", cle):
            continue
        final, manquants = texte_final(original, trads, glossaire)
        if manquants:
            gardes += 1
            rapport.append(f"[GARDÉ EN ANGLAIS] {cle} : codes manquants {manquants}")
            continue
        if final != original:
            remplacements[cle] = final
        rapport.append(f"{cle}\n  EN : {original}\n  FR : {final}")

    f_remp = os.path.join(TRAVAIL, "remplacements.json")
    json.dump(remplacements, open(f_remp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(TRAVAIL, f"rapport_{nom}.txt"), "w", encoding="utf-8").write("\n".join(rapport) + "\n")
    print(f"{len(remplacements)} textes prêts, {gardes} gardés en anglais (voir rapport_{nom}.txt)")

    sortie = os.path.join(TRAVAIL, f"data_{nom}.win")
    print("Fabrication du nouveau data.win avec UndertaleModTool (1 à 3 minutes)...")
    env = dict(os.environ, UT_REMPLACEMENTS=f_remp)
    subprocess.run([CONFIG["utmt"], "load", CONFIG["data_win_original"], "-s",
                    os.path.join(ICI, "remplacer_textes.csx"), "-o", sortie, "-f"],
                   env=env, stdin=subprocess.DEVNULL, check=True)
    if not os.path.exists(sortie) or os.path.getmtime(sortie) < os.path.getmtime(f_remp):
        sys.exit("ERREUR : le nouveau data.win n'a pas été fabriqué (voir les messages ci-dessus).")
    print(f"Fichier fabriqué : {sortie}")
    if args.sans_installer:
        return

    jeu = CONFIG["jeu_dossier"]
    data_jeu = os.path.join(jeu, "data.win")
    sauvegarde = os.path.join(jeu, "data.win.original")
    if not os.path.exists(sauvegarde):
        shutil.copy2(data_jeu, sauvegarde)       # sauvegarde de l'original, faite une seule fois
        print(f"Original sauvegardé : {sauvegarde}")
    shutil.copy2(sortie, data_jeu)
    print(f"Mod installé dans {jeu}")
    print("Pour jouer :      cd \"" + jeu + "\" && wine UNDERTALE.exe")
    print("Pour désinstaller : bash " + os.path.join(ICI, "desinstaller.sh"))

if __name__ == "__main__":
    main()
