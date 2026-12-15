#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ÉTAPE 2 : faire passer chaque texte dans une chaîne de N traductions (22 par défaut).

  anglais -> langue au hasard -> langue au hasard -> ... -> français

- Le traducteur est NLLB (de Meta), il tourne sur ton ordinateur, sans Internet.
- L'ordre des langues est tiré au hasard avec une "graine" fixe (config.json) : même graine
  = même résultat, comme un mt_rand() après mt_srand(42) en PHP.
- La progression est sauvegardée après chaque langue : si tu coupes (Ctrl+C), relance la même
  commande et ça repart où ça s'était arrêté.

Utilisation :
    python 2_traduire.py --prototype 20     # essai sur 20 textes variés (quelques minutes)
    python 2_traduire.py                    # tout le jeu (plusieurs heures)
"""
import argparse, json, os, random, re, sys, time
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
from temperature import Regulateur
from textcodes import decouper, CODE, nettoyer, chiffres_ascii, recoller_nombres

CONFIG = json.load(open(os.environ.get("UT_CONFIG", os.path.join(ICI, "config.json")), encoding="utf-8"))
TRAVAIL = CONFIG["dossier_travail"]

# Textes choisis pour le prototype : un peu de tout (dialogues, menus, objets, combats...)
PROTOTYPE = ["SCR_TEXT_291", "SCR_TEXT_293", "SCR_TEXT_294", "obj_papyrus8_516",
             "obj_lastsans_trigger_634", "item_name_1", "item_desc_1_0", "SCR_TEXT_246",
             "monstername_1", "roomname_ruins1", "SCR_TEXT_634"]

# Noms propres à déformer de la même façon partout
LIEUX = ["Ruins", "Underground", "Determination"]
PERSONNAGES = ["Flowey", "Toriel", "Sans", "Papyrus", "Undyne", "Alphys", "Asgore", "Mettaton",
               "Napstablook", "Frisk", "Chara", "Asriel", "Muffet", "Temmie", "Gerson", "Grillby",
               "Burgerpants", "Monster Kid", "Mad Dummy", "Froggit", "Whimsun", "Moldsmal",
               "Snowdrake", "Lesser Dog", "Greater Dog", "Doggo", "Dogamy", "Dogaressa", "Shyren",
               "Aaron", "Woshua", "Tsunderplane", "Vulkin", "Pyrope", "Madjick", "Knight Knight",
               "Snowdin", "Waterfall", "Hotland", "New Home"]

class Traducteur:
    """Le modèle NLLB. Il se recharge avec moins de cœurs si le processeur chauffe trop."""
    def __init__(self):
        self.regulateur = Regulateur(CONFIG)
        self._charger()

    def _charger(self):
        import ctranslate2
        self.threads = self.regulateur.threads
        appareil = CONFIG.get("appareil", "cpu")        # "cuda" = carte graphique
        self.modele = ctranslate2.Translator(CONFIG["modele"], device=appareil, inter_threads=1,
                                             intra_threads=self.threads,
                                             compute_type="int8" if appareil == "cpu" else "int8_float16")

    def translate_batch(self, *args, **kwargs):
        if self.regulateur.threads != self.threads:
            del self.modele                      # libère la mémoire avant de recharger
            self._charger()
        return self.modele.translate_batch(*args, **kwargs)

def charger_modele():
    import sentencepiece as spm
    sp = spm.SentencePieceProcessor(model_file=os.path.join(CONFIG["modele"], "sentencepiece.bpe.model"))
    return Traducteur(), sp

def traduire_lot(tr, sp, textes, source, cible):
    """Traduit une liste de phrases d'une langue à une autre (par paquets, plus rapide)."""
    resultats = [None] * len(textes)
    ordre = sorted(range(len(textes)), key=lambda i: len(textes[i]))   # paquets de tailles proches
    taille = CONFIG["taille_lot"]
    for d in range(0, len(ordre), taille):
        idx = ordre[d:d + taille]
        jetons = [[source] + sp.encode(textes[i] or ".", out_type=str)[:250] + ["</s>"] for i in idx]
        sortie = tr.translate_batch(jetons, target_prefix=[[cible]] * len(idx), beam_size=1,
                                    max_decoding_length=300, repetition_penalty=1.2)
        for i, r in zip(idx, sortie):
            resultats[i] = sp.decode(r.hypotheses[0][1:])
    return resultats

def chaine_langues(graine, n=None):
    """Tire l'ordre des langues. Deux langues de suite sont toujours différentes.
    La dernière est toujours la langue finale (français)."""
    rng = random.Random(graine)
    n = n or CONFIG["nombre_traductions"]
    langues = [l for l in CONFIG["langues"] if l != CONFIG["langue_finale"]]
    chaine = []
    while len(chaine) < n - 1:
        l = rng.choice(langues)
        if not chaine or chaine[-1] != l:
            chaine.append(l)
    return chaine + [CONFIG["langue_finale"]]

def est_court(texte):
    return len(texte.split()) <= CONFIG["mots_texte_court"]

def chaine_noms(graine):
    """Chaîne pour les noms : langues à alphabet différent, le nom y est "transcrit" à l'oreille."""
    rng = random.Random(graine)
    langues = list(CONFIG["langues_noms"])
    rng.shuffle(langues)
    return langues[:CONFIG["traductions_noms"] - 1] + [CONFIG["langue_finale"]]

def extraire_nom(phrase, original):
    """Dans "Je m'appelle Floy.", récupère "Floy". Si on n'y arrive pas, on garde le nom d'origine."""
    p = nettoyer(phrase)
    m = re.search(r"(?:appelle|appelles|appelons|nom est|nom c'est|suis|est|C'est|c'est)\s+(.+?)\s*[.!?]*$", p)
    if not m:
        return original
    nom = m.group(1).strip(" \"'«»“”.!?,")
    nom = re.sub(r"^(le|la|les|l'|un|une|M\.|Mme)\s*", "", nom, flags=re.IGNORECASE)
    if not nom or len(nom.split()) > len(original.split()) + 1 or not re.search(r"[A-Za-zÀ-ÿ]", nom):
        return original
    return nom[0].upper() + nom[1:]

def est_rate(original, traduit):
    """Un résultat est raté s'il est vide, s'il répète le même mot en boucle,
    ou s'il est devenu beaucoup trop long (le traducteur a inventé une histoire)."""
    t = traduit.strip()
    n_orig, n_trad = len(original.split()), len(t.split())
    if n_trad > 2 * n_orig + 4:
        return True
    if len(re.sub(r"[\W\d_]", "", t)) == 0:
        return True
    mots = re.findall(r"\w+", t.lower())
    if len(mots) >= 6:
        plus_frequent = max(mots.count(m) for m in set(mots))
        if plus_frequent >= max(4, len(mots) // 2):
            return True
    for m in re.finditer(r"(\b\w+\b)(?:\W+\1\b){3,}", t.lower()):
        return True
    return False

def sauver(fichier, etat):
    """Sauvegarde "atomique" : même coupé en plein milieu, le fichier reste lisible."""
    with open(fichier + ".tmp", "w", encoding="utf-8") as f:
        json.dump(etat, f, ensure_ascii=False)
    os.replace(fichier + ".tmp", fichier)

def faire_chaine(tr, sp, textes, chaine, fichier_progression, etiquette=""):
    """Fait passer tous les textes dans la chaîne, en sauvegardant après chaque langue."""
    etat = {"etape": 0, "langue": "eng_Latn", "textes": textes, "chaine": chaine, "entree": textes}
    if os.path.exists(fichier_progression):
        ancien = json.load(open(fichier_progression, encoding="utf-8"))
        # On ne reprend que si c'est exactement le même travail (mêmes textes, mêmes langues)
        if ancien.get("chaine") == chaine and ancien.get("entree") == textes:
            etat = ancien
            print(f"{etiquette}Reprise à l'étape {etat['etape']}/{len(chaine)}")
    debut = time.time()
    while etat["etape"] < len(chaine):
        cible = chaine[etat["etape"]]
        t0 = time.time()
        # Par paquets de 640 phrases, avec sauvegarde après chaque paquet
        partiel = etat.get("partiel", {})
        ordre = sorted(range(len(etat["textes"])), key=lambda i: len(etat["textes"][i]))
        reste = [i for i in ordre if str(i) not in partiel]
        paquet = CONFIG["taille_lot"] * 10
        for d in range(0, len(reste), paquet):
            idx = reste[d:d + paquet]
            for i, x in zip(idx, traduire_lot(tr, sp, [etat["textes"][i] for i in idx], etat["langue"], cible)):
                partiel[str(i)] = x
            etat["partiel"] = partiel
            sauver(fichier_progression, etat)
        etat["textes"] = [partiel[str(i)] for i in range(len(etat["textes"]))]
        etat["partiel"] = {}
        etat["langue"] = cible
        etat["etape"] += 1
        sauver(fichier_progression, etat)
        duree = time.time() - t0
        restant = duree * (len(chaine) - etat["etape"])
        print(f"{etiquette}Étape {etat['etape']}/{len(chaine)} ({cible}) : {duree:.0f} s"
              f" — reste environ {restant/60:.0f} min", flush=True)
    return etat["textes"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prototype", type=int, default=0, help="ne traiter que N textes variés")
    args = ap.parse_args()

    textes = json.load(open(os.path.join(TRAVAIL, "textes.json"), encoding="utf-8"))
    if args.prototype:
        cles = choisir_prototype(textes, args.prototype)
        nom = "prototype"
    else:
        cles = list(textes)
        nom = "complet"

    # 1) Découper chaque texte : squelette (codes) + unités (phrases à traduire)
    unites = []                      # (clé, n° unité dans le texte, texte à traduire)
    for cle in cles:
        sq, us = decouper(textes[cle])
        for i, u in enumerate(us):
            unites.append((cle, i, u.texte))

    # 2) Les noms propres : on les remplace par un numéro pendant la traduction,
    #    et on traduit chaque nom à part (une seule fois) pour qu'il soit déformé pareil partout.
    personnes = set(PERSONNAGES) | {textes[k] for k in textes
                    if re.match(r"monstername_\d+$", k) and re.search(r"[A-Za-z]{3}", textes[k])}
    objets = set(LIEUX) | {textes[k] for k in textes
                 if re.match(r"item_name_\d+$", k) and re.search(r"[A-Za-z]{3}", textes[k])}
    objets -= personnes
    noms = sorted(personnes | objets, key=lambda n: (-len(n), n))
    a_traduire, remplacements = [], []
    for cle, i, t in unites:
        rep = {}
        for n_nom, nom_propre in enumerate(noms):
            motif = re.compile(r"\b" + re.escape(nom_propre) + r"\b", re.IGNORECASE)
            if motif.search(t) and t.strip().lower() != nom_propre.lower():
                jeton = str(8800 + n_nom)          # un nombre à 4 chiffres, recopié par le traducteur
                t = motif.sub(jeton, t)
                rep[jeton] = nom_propre
        a_traduire.append(t)
        remplacements.append(rep)

    tr, sp = charger_modele()
    os.makedirs(os.path.join(TRAVAIL, "progression"), exist_ok=True)
    graine = CONFIG["graine"]
    chaine = chaine_langues(graine)
    chaine_courte = chaine_langues(graine, CONFIG["traductions_textes_courts"])
    print("Chaîne de langues :", " -> ".join(["eng_Latn"] + chaine))
    print("Textes courts     :", " -> ".join(["eng_Latn"] + chaine_courte))

    # Noms de personnages : on les fait passer dans une petite phrase "My name is Flowey."
    # à travers des langues à alphabet différent, puis on récupère le nom déformé ("Floy").
    glossaire = {}
    liste_p = sorted(personnes, key=lambda n: (-len(n), n))
    ch_noms = chaine_noms(graine)
    print("Noms              :", " -> ".join(["eng_Latn"] + ch_noms))
    phrases = faire_chaine(tr, sp, [f"My name is {n}." for n in liste_p], ch_noms,
                           os.path.join(TRAVAIL, "progression", f"noms_{graine}.json"), "[noms] ")
    for n, ph in zip(liste_p, phrases):
        glossaire[n] = n if CONFIG["garder_noms_intacts"] else extraire_nom(ph, n)
    # Objets et lieux : traduits normalement par la chaîne courte
    liste_o = sorted(objets, key=lambda n: (-len(n), n))
    trad_o = traiter(tr, sp, list(liste_o), liste_o, chaine_courte, graine, f"objets_{graine}", "[objets] ")
    for n, nt in zip(liste_o, trad_o):
        nt = nettoyer(nt).strip(".!?,;: ")
        glossaire[n] = n if (CONFIG["garder_noms_intacts"] or not nt or est_rate(n, nt)) else nt

    # Les phrases : chaîne longue, sauf les textes courts
    chaine_mot = chaine_langues(graine, CONFIG["traductions_mot_seul"])
    mots = [j for j, (c, i, t) in enumerate(unites) if len(t.split()) == 1]
    longs = [j for j, (c, i, t) in enumerate(unites) if not est_court(t)]
    courts = [j for j, (c, i, t) in enumerate(unites) if est_court(t) and j not in set(mots)]
    print(f"{len(longs)} phrases (chaîne de {len(chaine)}) + {len(courts)} textes courts "
          f"(chaîne de {len(chaine_courte)}) + {len(mots)} mots seuls (chaîne de {len(chaine_mot)}).")
    resultats = [None] * len(unites)
    for groupe, ch, etiquette in ((mots, chaine_mot, "mots"), (courts, chaine_courte, "courts"),
                                  (longs, chaine, "longs")):
        if not groupe:
            continue
        r = traiter(tr, sp, [a_traduire[j] for j in groupe], [unites[j][2] for j in groupe], ch, graine,
                    f"{nom}_{etiquette}_{graine}", f"[{etiquette}] ")
        for j, x in zip(groupe, r):
            resultats[j] = x

    # Un texte qui EST un nom (ex : l'objet "Monster Candy") prend la version du glossaire,
    # pour que le nom soit identique partout.
    par_nom = {n.lower(): n for n in noms}
    for j, (c, i, t) in enumerate(unites):
        if t.strip().lower() in par_nom:
            resultats[j] = glossaire[par_nom[t.strip().lower()]]

    # On remet les noms déformés à la place des numéros
    sortie = {}
    for (cle, i, t), r, rep in zip(unites, resultats, remplacements):
        r = recoller_nombres(chiffres_ascii(r))
        for jeton, nom_propre in rep.items():
            remplace = glossaire.get(nom_propre, nom_propre)
            if nom_propre.isupper() or (t and t.isupper()):
                remplace = remplace.upper()
            if re.search(jeton, r):
                r = re.sub(jeton, remplace, r)
            else:
                r = r + " " + remplace        # le nom a disparu : on le remet à la fin
        # Restes de numéros abîmés (ex : "893" au lieu de 8893) : on enlève les nombres
        # qui n'existaient pas dans le texte anglais.
        if True:
            nombres_orig = set(re.findall(r"\d+", t))
            r = re.sub(r"\b\d{2,}\b", lambda m: m.group() if m.group() in nombres_orig else "", r)
            r = re.sub(r"\s+", " ", r).strip()
        sortie.setdefault(cle, {})[str(i)] = r
    fichier = os.path.join(TRAVAIL, f"traductions_{nom}.json")
    json.dump({"chaine": chaine, "chaine_courte": chaine_courte, "glossaire": glossaire,
               "traductions": sortie}, open(fichier, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Terminé -> {fichier}")

def traiter(tr, sp, textes, originaux, chaine, graine, nom_fichier, etiquette):
    """Chaîne de traductions + nouvel essai (autre ordre de langues) pour les résultats ratés."""
    prog = os.path.join(TRAVAIL, "progression")
    resultats = faire_chaine(tr, sp, textes, chaine, os.path.join(prog, nom_fichier + ".json"), etiquette)
    for essai in range(1, 4):
        rates = [j for j, r in enumerate(resultats) if est_rate(originaux[j], chiffres_ascii(r))]
        if not rates:
            break
        print(f"{etiquette}{len(rates)} résultats ratés : nouvel essai avec d'autres langues ({essai}/3)")
        autre = chaine_langues(graine + 1000 * essai, len(chaine))
        refaits = faire_chaine(tr, sp, [textes[j] for j in rates], autre,
                               os.path.join(prog, f"{nom_fichier}_essai{essai}.json"), etiquette)
        for j, r in zip(rates, refaits):
            if essai == 3 and est_rate(originaux[j], r):
                # 3 échecs : on garde le début du résultat le plus court
                r = " ".join(min(r, resultats[j], key=len).split()[:2 * len(originaux[j].split()) + 2])
            resultats[j] = r
    return resultats

def choisir_prototype(textes, n):
    """20 textes variés : quelques classiques + un tirage dans chaque catégorie."""
    rng = random.Random(CONFIG["graine"])
    choix = [k for k in PROTOTYPE if k in textes]
    categories = {}
    for k, v in textes.items():
        if not re.search(r"[A-Za-z]{3}", v):
            continue
        cat = re.sub(r"_?\d+$", "", k).split("_")[0]
        categories.setdefault(cat, []).append(k)
    familles = ["obj", "SCR", "scr", "item", "monstername", "shop1", "mett", "credits", "battle"]
    while len(choix) < n:
        for f in familles:
            if f in categories and len(choix) < n:
                k = rng.choice(categories[f])
                if k not in choix:
                    choix.append(k)
    return choix[:n]

if __name__ == "__main__":
    main()
