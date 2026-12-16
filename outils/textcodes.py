# -*- coding: utf-8 -*-
r"""
Protection des codes de contrôle d'Undertale.

Les textes du jeu contiennent des "codes" que le jeu interprète, un peu comme des balises HTML :
    &  ou #  retour à la ligne            /      fin de la boîte de dialogue (attend une touche)
    %        fin du dialogue              ^1     petite pause (^1 à ^9)
    \E2      expression du visage n°2      \Y \W  couleur jaune / blanche
    \[C]     nom du joueur (variable)      \TS    voix du personnage    ... etc.

Le traducteur ne doit JAMAIS voir ces codes (il les abîmerait). On découpe donc chaque texte en :
  - des "unités" à traduire (phrases sans aucun code) ;
  - un "squelette" qui garde tous les codes à leur place.
Après traduction, on recolle les unités traduites dans le squelette, on recoupe les lignes pour
qu'elles tiennent dans la boîte, et on vérifie qu'aucun code n'a disparu.
"""
import re, unicodedata

# Un code = l'une de ces formes (ordre important : les plus longues d'abord)
CODE = re.compile(r'\\\[[A-Za-z0-9]\]'      # variables : \[C] \[G] \[I] \[1] \[2]
                  r'|\\[TF][A-Za-z0-9]'     # voix / visage : \TS \T0 \F1 ...
                  r'|\\[EMz][0-9]'          # expressions : \E0..\E9  \M0..\M9  \z4
                  r'|\\S[+\-]'              # sons
                  r'|\\[A-Za-z]'            # couleurs et autres : \Y \W \R \B \C ...
                  r'|\^[0-9]'               # pauses
                  r'|[&#/%]')               # saut de ligne (& ou #), fin de boîte, fin
PAUSE = re.compile(r'\^[0-9]')
COULEUR = re.compile(r'\\[WYRBXGOLp]')
VARIABLE = re.compile(r'\\\[[A-Za-z0-9]\]')
MISE_EN_PAGE = re.compile(r'\S {3,}\S|^ {3,}\S')   # texte aligné en colonnes (menus, Oui / Non)

# Largeurs des boîtes de dialogue (mesurées sur les textes originaux)
LARGEUR_AVEC_VISAGE = 25
LARGEUR_SANS_VISAGE = 30
LIGNES_PAR_BOITE = 3

def est_doux(c):
    """Les codes "doux" peuvent bouger dans la phrase ; les autres coupent la phrase en deux."""
    return c in "&#" or PAUSE.fullmatch(c) or COULEUR.fullmatch(c) or VARIABLE.fullmatch(c)

def liste_codes(texte):
    """Tous les codes d'un texte (sauf les sauts de ligne, qu'on a le droit de déplacer)."""
    return [c for c in CODE.findall(texte) if c not in "&#"]

def visible(s):
    """Texte tel qu'affiché à l'écran (sans les codes) : sert à mesurer la largeur des lignes."""
    return CODE.sub("", s)

# ---------------------------------------------------------------------------------------------
class Unite:
    """Un morceau de phrase à traduire, avec ce qu'il faut pour le remettre en forme."""
    def __init__(self):
        self.puce = False        # commençait par "* " (style dialogue)
        self.avant = ""          # espaces avant le texte (ex : "   * Spare")
        self.saut = "&"          # caractère de saut de ligne utilisé (& ou #)
        self.retrait = ""        # espaces au début des lignes suivantes (ex : "&  ")
        self.largeur = 12        # largeur de la ligne la plus longue de l'original
        self.nb_lignes = 1       # nombre de lignes de l'original
        self.fixe = None         # largeur imposée (textes en colonnes : on complète avec des espaces)
        self.pauses = []         # pauses ^n dans l'ordre
        self.couleurs = []       # (code_couleur, mot coloré, code_retour)
        self.variables = {}      # jeton -> \[C]
        self.texte = ""          # le texte propre à traduire
        self.casse = "normal"    # "MAJ" (Papyrus), "min" (Sans) ou "normal"

def decouper(valeur):
    """Transforme un texte du jeu en (squelette, unités).
    Le squelette est une liste où chaque élément est soit un code (str), soit un entier = n° d'unité."""
    jetons = []                  # ('code', c) ou ('txt', t)
    pos = 0
    for m in CODE.finditer(valeur):
        if m.start() > pos:
            jetons.append(("txt", valeur[pos:m.start()]))
        jetons.append(("code", m.group()))
        pos = m.end()
    if pos < len(valeur):
        jetons.append(("txt", valeur[pos:]))

    squelette, unites = [], []
    courante = None
    def fermer():
        nonlocal courante
        if courante is not None:
            # Les sauts de ligne et espaces tout à la fin ne se traduisent pas : on les garde
            # dans le squelette (sinon "Question ?& &   Oui   Non" perdrait ses lignes).
            fin = []
            while courante and ((courante[-1][0] == "code" and courante[-1][1] in "&#")
                                or (courante[-1][0] == "txt" and not courante[-1][1].strip())):
                fin.insert(0, courante.pop()[1])
            u = construire_unite(courante) if courante else None
            if u is None:        # pas de lettres : on recopie tel quel
                for k, x in courante:
                    squelette.append(x)
            else:
                squelette.append(len(unites))
                unites.append(u)
            squelette.extend(fin)
        courante = None

    for k, x in jetons:
        if k == "txt" and MISE_EN_PAGE.search(x):
            # Texte en colonnes : chaque mot (ou groupe de mots) devient une unité de largeur fixe
            fermer()
            # (le mot peut déborder sur les espaces qui le suivent, pour garder les colonnes alignées)
            parts = [m for m in re.split(r"( {3,})", x) if m]
            i = 0
            while i < len(parts):
                morceau = parts[i]
                if morceau.isspace() or not re.search(r"[A-Za-z]", morceau):
                    squelette.append(morceau); i += 1
                    continue
                espaces = parts[i + 1] if i + 1 < len(parts) and parts[i + 1].isspace() else ""
                u = construire_unite([("txt", morceau)])
                u.fixe = len(morceau) + len(espaces)
                squelette.append(len(unites)); unites.append(u)
                i += 2 if espaces else 1
            continue
        if k == "txt":
            # "&* " = nouveau paragraphe -> nouvelle unité
            if courante and x.lstrip(" ").startswith("* ") and courante[-1][0] == "code" and courante[-1][1] in "&#":
                saut = courante.pop()[1]
                fermer()
                squelette.append(saut)
            if courante is None:
                courante = []
            courante.append((k, x))
        else:
            if courante is not None and est_doux(x):
                courante.append((k, x))
            else:
                fermer()
                squelette.append(x)
    fermer()
    return squelette, unites

def construire_unite(jetons):
    while jetons and jetons[-1][0] == "code" and jetons[-1][1] in "&#":
        jetons = jetons[:-1]
    u = Unite()
    morceaux, lignes, retraits = [], [""], []
    couleur_ouverte = None
    n_var = 0
    apres_saut = False
    for k, x in jetons:
        if k == "txt":
            if apres_saut:
                retraits.append(x[:len(x) - len(x.lstrip(" "))])
                apres_saut = False
            morceaux.append(x); lignes[-1] += x
            if couleur_ouverte:
                couleur_ouverte[1] += x
        elif x in "&#":
            u.saut = x
            morceaux.append(" "); lignes.append("")
            apres_saut = True
        elif PAUSE.fullmatch(x):
            u.pauses.append(x)
        elif VARIABLE.fullmatch(x):
            n_var += 1
            jeton = str(7700 + n_var)          # un nombre que le traducteur recopie tel quel
            u.variables[jeton] = x
            morceaux.append(" " + jeton + " "); lignes[-1] += x
        elif COULEUR.fullmatch(x):
            if couleur_ouverte is None and x != "\\W":
                couleur_ouverte = [x, ""]
            elif couleur_ouverte is not None:
                u.couleurs.append((couleur_ouverte[0], couleur_ouverte[1].strip(), x))
                couleur_ouverte = None
            else:
                u.couleurs.append((None, "", x))   # code couleur isolé
    if couleur_ouverte is not None:
        u.couleurs.append((couleur_ouverte[0], couleur_ouverte[1].strip(), None))
    brut = "".join(morceaux)
    texte = re.sub(r"\s+", " ", brut).strip()
    if not re.search(r"[A-Za-z]", texte):
        return None
    u.avant = brut[:len(brut) - len(brut.lstrip(" "))]
    if texte.startswith("* "):
        u.puce = True
        texte = texte[2:].strip()
    u.retrait = max(set(retraits), key=retraits.count) if retraits else ("  " if u.puce else "")
    u.texte = texte
    lettres = [c for c in texte if c.isalpha()]
    if len(lettres) > 1 and all(c.isupper() for c in lettres):
        u.casse = "MAJ"
    elif lettres and all(c.islower() for c in lettres):
        u.casse = "min"
    u.largeur = max([len(visible(l).rstrip()) for l in lignes] + [12])
    u.nb_lignes = len(lignes)
    return u

# ---------------------------------------------------------------------------------------------
def retirer_accents(s):
    """é -> e, ç -> c, œ -> oe... et enlève les caractères que la police n'a pas."""
    remplace = {"œ": "oe", "Œ": "OE", "æ": "ae", "Æ": "AE", "«": '"', "»": '"', "“": '"', "”": '"',
                "’": "'", "‘": "'", "…": "...", "–": "-", "—": "-", " ": " ", " ": " "}
    s = "".join(remplace.get(c, c) for c in s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return "".join(c if 32 <= ord(c) < 127 else "" for c in s)

def chiffres_ascii(s):
    """Le traducteur écrit parfois les chiffres en hindi ou en arabe : on les remet en 0-9."""
    return "".join(str(unicodedata.digit(c)) if c.isdigit() and not c.isascii() else c for c in s)

def recoller_nombres(t):
    """Le traducteur écrit parfois 8800 sous la forme "8 800" ou "8.800" : on recolle."""
    return re.sub(r"(?<=\d)[ \u00a0\u202f.,'](?=\d{3}\b)", "", t)

def nettoyer(t):
    """Petites retouches des tics du traducteur (tirets de dialogue, espaces en trop...)."""
    t = recoller_nombres(chiffres_ascii(t)).strip()
    t = unicodedata.normalize("NFC", t)
    t = "".join(c for c in t if unicodedata.category(c)[0] not in "SC" and unicodedata.category(c) != "Mn"
                or c in "$%+<=>^|~")                # emojis et symboles invisibles
    t = t.strip()
    t = re.sub(r"^[-–—]\s*", "", t)                 # "- Bonjour" -> "Bonjour"
    t = re.sub(r"(\w)- (\w)", r"\1-\2", t)          # "Qu'est- ce" -> "Qu'est-ce"
    t = re.sub(r"\s+([,.])", r"\1", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()

def appliquer_casse(t, casse):
    morceaux = re.split(r"(" + CODE.pattern + r")", t)
    if casse == "MAJ":
        return "".join(m if CODE.fullmatch(m or "-") else m.upper() for m in morceaux)
    if casse == "min":
        return "".join(m if CODE.fullmatch(m or "-") else m.lower() for m in morceaux)
    return t

def preparer(u, traduction, glossaire=None):
    """Remet les couleurs, variables, pauses et la casse dans une unité traduite. Renvoie une chaîne."""
    t = nettoyer(traduction)
    for jeton, var in u.variables.items():            # \[C] à la place du nombre
        t = t.replace(jeton, var, 1) if jeton in t else t + " " + var
    for (c1, mot, c2) in u.couleurs:                  # recolorer le nom s'il apparaît
        if not mot:
            t = t + (c2 or "")
            continue
        cible = (glossaire or {}).get(mot.title(), (glossaire or {}).get(mot, mot))
        i = t.lower().find(cible.lower()) if cible else -1
        if i >= 0:
            t = t[:i] + c1 + t[i:i + len(cible)] + (c2 or "") + t[i + len(cible):]
        else:
            t = t + " " + c1 + cible + (c2 or "")
    t = appliquer_casse(t, u.casse)
    if u.pauses:                                      # pauses après la ponctuation, dans l'ordre
        reste, sortie = list(u.pauses), ""
        for i, ch in enumerate(t):
            sortie += ch
            if reste and ch in ",.!?;:" and (i + 1 == len(t) or t[i + 1] == " "):
                sortie += reste.pop(0)
        t = sortie + "".join(reste)
    return t

def couper_lignes(texte, largeur, retrait):
    lignes, cur = [], ""
    for m in texte.split():
        limite = largeur - (len(retrait) if lignes else 0)
        if not cur:
            cur = m
        elif len(visible(cur)) + 1 + len(visible(m)) <= limite:
            cur += " " + m
        else:
            lignes.append(cur); cur = m
    if cur:
        lignes.append(cur)
    return lignes

def raccourcir(lignes, n):
    """Garde n lignes et termine par "..." (quand on n'a pas le droit d'ajouter une boîte)."""
    lignes = lignes[:n]
    if lignes:
        lignes[-1] = lignes[-1].rstrip(".,;:!? ") + "..."
    return lignes

def recoller(valeur, squelette, unites, traductions, glossaire=None):
    """Reconstruit le texte final du jeu à partir du squelette et des traductions.
    - Dialogue avec "* " : 3 lignes par boîte, 25 caractères (avec visage) ou 30 (sans).
      Si ça déborde, on ouvre une boîte de plus (en répétant le visage).
    - Autres textes (bulles, menus) : même nombre de lignes et même largeur que l'original ;
      on raccourcit si ça déborde (ou on ajoute une bulle si le texte en avait déjà plusieurs)."""
    visage = bool(re.search(r"\\[EF][0-9]", valeur))
    dialogue = "* " in valeur
    # Le jeu ne sait changer de boîte avec "/" que si le texte suivant existe dans le code du jeu :
    # un "/" ajouté au milieu d'un texte qui n'en avait pas plante le jeu. On n'ajoute donc de
    # boîte que si l'original en avait déjà une au milieu (le "/" final ne compte pas).
    peut_ajouter = "/" in re.sub(r"/[%^*\"]*$", "", valeur)
    boites_orig = [len(re.findall(r"[&#]", b)) + 1 for b in valeur.split("/")]
    n_boite = 0
    sortie, prefixe_boite, lignes_utilisees = "", "", 0
    for el in squelette:
        if isinstance(el, int):
            u = unites[el]
            t = preparer(u, traductions[el], glossaire)
            if "/" not in u.texte:
                t = t.replace("/", " ")      # un "/" dans le texte changerait de boîte et planterait le jeu
            if "%" not in u.texte:
                t = t.replace("%", " pour cent")   # un "%" dans le texte (hors fin de texte) planterait le jeu
            if u.fixe is not None:                    # colonne : on garde la largeur exacte
                debut = u.avant + ("* " if u.puce else "")
                mot = ""
                for m in visible(t).split():
                    essai = (mot + " " + m).strip()
                    if len(debut) + len(essai) > u.fixe - 1:
                        break
                    mot = essai
                mot = mot.rstrip(".,;:- ")
                if not mot:                           # rien ne tient : on garde le mot anglais
                    mot = u.texte
                t = (debut + mot).ljust(u.fixe)
                sortie += t
                continue
            if dialogue and u.puce:
                largeur = max(u.largeur, LARGEUR_AVEC_VISAGE if visage else LARGEUR_SANS_VISAGE)
                budget = max(LIGNES_PAR_BOITE, boites_orig[min(n_boite, len(boites_orig) - 1)])
            else:
                largeur = u.largeur
                budget = max(u.nb_lignes, 1)
            prefixe = "* " if u.puce else ""
            lignes = couper_lignes(t, largeur - len(prefixe), u.retrait)
            if not lignes:
                lignes = [""]
            if "\\C" in valeur:
                # Menu à choix (Oui / Non) : le curseur est placé sur des lignes précises,
                # donc la question garde exactement le même nombre de lignes.
                if len(lignes) > u.nb_lignes:
                    lignes = raccourcir(lignes, u.nb_lignes)
                while len(lignes) < u.nb_lignes:
                    lignes.append("")
                texte_u = u.avant + prefixe + lignes[0] + "".join(u.saut + (u.retrait if l else "") + l for l in lignes[1:])
                sortie += texte_u
                lignes_utilisees += len(lignes)
            elif dialogue and u.puce:
                # Remplir la boîte en cours, puis ouvrir des boîtes supplémentaires si besoin
                morceaux = []
                place = budget - lignes_utilisees
                if place <= 0 and peut_ajouter:
                    morceaux.append(None); place = budget
                while lignes:
                    if place <= 0:
                        if peut_ajouter:
                            morceaux.append(None); place = budget
                        else:
                            break
                    morceaux.append(lignes.pop(0)); place -= 1
                texte_u, premiere, n = "", True, 0
                for m in morceaux:
                    if m is None:                     # nouvelle boîte
                        if not texte_u and sortie[-1:] in ("&", "#"):
                            sortie = sortie[:-1]      # pas de saut de ligne juste avant une nouvelle boîte
                        texte_u += "/" + prefixe_boite
                        lignes_utilisees, premiere, n = 0, True, 0
                        continue
                    if premiere:
                        texte_u += u.avant + prefixe + m
                        premiere = False
                    else:
                        texte_u += u.saut + u.retrait + m
                    lignes_utilisees += 1
                sortie += texte_u
            else:
                if len(lignes) > budget and not peut_ajouter:
                    lignes = raccourcir(lignes, budget)
                groupes = [lignes[i:i + budget] for i in range(0, len(lignes), budget)]
                textes = [u.avant + prefixe + g[0] + "".join(u.saut + u.retrait + l for l in g[1:]) for g in groupes]
                sortie += ("/" + prefixe_boite).join(textes)
                lignes_utilisees += len(groupes[-1])
        else:
            sortie += el
            if el == "/":
                prefixe_boite, lignes_utilisees = "", 0
                n_boite += 1
            elif re.fullmatch(r"\\[EFTM][A-Za-z0-9]", el):
                prefixe_boite += el
    # "/" suivi de "*" = code spécial des boutiques (le jeu se bloque ailleurs, "soft lock").
    # On glisse un \W (blanc, sans effet visible) entre les deux, sauf si l'original l'avait déjà.
    if "/*" not in valeur:
        sortie = re.sub(r"/(?=\*)", lambda m: "/\\W", sortie)
    return sortie

def verifier(original, final):
    """Renvoie la liste des codes de l'original absents du texte final (vide = tout va bien).
    Les / et codes de visage en plus sont normaux (boîtes ajoutées)."""
    manquants = liste_codes(original)
    for c in liste_codes(final):
        if c in manquants:
            manquants.remove(c)
    return manquants
