#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fabrique traduction_colab.ipynb : un seul fichier à déposer sur Google Colab.
Il contient les scripts, les textes anglais et la progression déjà faite (PAS le jeu).
"""
import base64, glob, io, json, os, zipfile
ICI = os.path.dirname(os.path.abspath(__file__))
config = json.load(open(os.path.join(ICI, "config.json"), encoding="utf-8"))
config.update(appareil="cuda", taille_lot=256, modele="/content/modele", dossier_travail="/content/mod/travail")
for cle in ("jeu_dossier", "data_win_original", "utmt", "python"):
    config.pop(cle, None)                    # chemins de ton PC : inutiles là-bas

memoire = io.BytesIO()
with zipfile.ZipFile(memoire, "w", zipfile.ZIP_DEFLATED) as z:
    for f in ("2_traduire.py", "textcodes.py", "temperature.py"):
        z.write(os.path.join(ICI, f), f)
    z.writestr("config.json", json.dumps(config, ensure_ascii=False, indent=1))
    z.write(os.path.join(ICI, "travail", "textes.json"), "travail/textes.json")
    for f in glob.glob(os.path.join(ICI, "travail", "progression", "*.json")):
        if not os.path.basename(f).startswith("prototype"):
            z.write(f, "travail/progression/" + os.path.basename(f))
paquet = base64.b64encode(memoire.getvalue()).decode()

code = f'''# Traduction Undertale 22 fois, sur la carte graphique de Google Colab
import base64, io, os, shutil, subprocess, zipfile
if shutil.which("nvidia-smi") is None:
    raise SystemExit("PAS DE CARTE GRAPHIQUE : menu Exécution > Modifier le type d'exécution > GPU T4, puis relance.")
PAQUET = "{paquet}"
if not os.path.exists("/content/mod/2_traduire.py"):
    zipfile.ZipFile(io.BytesIO(base64.b64decode(PAQUET))).extractall("/content/mod")
def lancer(commande):
    p = subprocess.Popen(commande, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd="/content/mod")
    for ligne in p.stdout:
        print(ligne, end="", flush=True)
    if p.wait() != 0:
        raise SystemExit("Une commande a échoué : copie les dernières lignes ci-dessus et envoie-les.")
print("1/3 Installation du traducteur...")
lancer(["pip", "install", "-q", "ctranslate2==4.9.2", "sentencepiece"])
if not os.path.exists("/content/modele/model.bin"):
    print("2/3 Téléchargement du modèle NLLB (quelques minutes)...")
    lancer(["ct2-transformers-converter", "--model", "facebook/nllb-200-distilled-600M", "--force",
            "--quantization", "int8_float16", "--output_dir", "/content/modele",
            "--copy_files", "sentencepiece.bpe.model"])
print("3/3 Traduction (garde cet onglet ouvert)...")
lancer(["python", "-u", "2_traduire.py"])
shutil.make_archive("/content/resultat_colab", "zip", "/content/mod/travail")
from google.colab import files
files.download("/content/resultat_colab.zip")
print("FINI : le fichier resultat_colab.zip se télécharge.")
'''
carnet = {"nbformat": 4, "nbformat_minor": 0,
          "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"},
                       "kernelspec": {"name": "python3", "display_name": "Python 3"}},
          "cells": [{"cell_type": "code", "metadata": {"cellView": "form"}, "execution_count": None,
                     "outputs": [], "source": "#@title Clique sur le bouton lecture à gauche\n" + code}]}
sortie = os.path.join(ICI, "traduction_colab.ipynb")
json.dump(carnet, open(sortie, "w", encoding="utf-8"), ensure_ascii=False)
print(f"{sortie} ({os.path.getsize(sortie) // 1024} Ko)")
