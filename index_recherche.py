"""Index de recherche du site : statique, découpé pour ne charger que ce que la question demande.

    static/recherche/livres.js     titres, années, nombre de phrases de chaque texte
    static/recherche/m-<xx>.js     les mots qui commencent par ces deux lettres, et les phrases où ils sont
    static/recherche/v-<xx>.js     les mots d'emploi proche (voisins.py) : « mot proche proche… », séparés par « ! »
    static/recherche/t-<n>.js      les phrases du n-ième texte (chargées seulement pour les textes affichés)

Des scripts plutôt que du JSON : la recherche marche aussi quand le site est ouvert en local (fetch est refusé sur file://).
Dans m-<xx>.js, un mot = « plié forme n positions », séparés par une espace, les mots par « ! ». Positions : numéros de phrases
croissants, codés par différence ; chaque valeur est 3 × différence + (1 normalisé, 2 diplomatique, 3 les deux) - 1, écrite en base 45
avec des caractères imprimables (voir coder() ici et decoder() dans static/recherche.js)."""
from __future__ import annotations

import functools
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

# mêmes équivalences que EQUIV dans static/commun.js (tests/test_recherche.py compare les deux)
EQUIV = {"ſ": "s", "v": "u", "j": "i", "w": "uu", "æ": "ae", "œ": "oe", "ß": "ss", "ꝰ": "us", "&": "et", "^": "", "¬": ""}
CHIFFRES = [chr(c) for c in range(35, 126) if c != 92]  # 90 signes : ni espace, ni !, ni guillemet, ni \
MOT = re.compile(r"[^\W_]+")


@functools.lru_cache(maxsize=None)
def _plier_car(c: str) -> str:
    c = c.lower()
    c = EQUIV.get(c, c)
    return "".join(x for x in unicodedata.normalize("NFD", c) if not unicodedata.category(x).startswith("M"))


def plier(s: str) -> str:
    """Forme de recherche : minuscules, sans accents ni tildes, ſ = s, u = v, i = j, æ = ae, œ = oe, w = vv, & = et."""
    return "".join(map(_plier_car, s))


def mots(s: str) -> list[tuple[str, str]]:
    """(mot plié, mot tel qu'écrit) ; l'apostrophe et le trait d'union séparent (« l'Église » : l, eglise)."""
    plie, carte = [], []
    for i, c in enumerate(s):
        for p in _plier_car(c):
            plie.append(p)
            carte.append(i)
    return [(m.group(0), s[carte[m.start()]:carte[m.end() - 1] + 1]) for m in MOT.finditer("".join(plie))]


def coder(positions: list[tuple[int, int]]) -> str:
    out, avant = [], 0
    for p, masque in positions:
        v = (p - avant) * 3 + masque - 1
        avant = p
        while v >= 45:
            out.append(CHIFFRES[v % 45 + 45])
            v //= 45
        out.append(CHIFFRES[v])
    return "".join(out)


def cle(mot: str) -> str:
    """Morceau de l'index où se trouve un mot : ses deux premières lettres, en caractères sûrs pour un nom de fichier."""
    return "-".join(c if c.isascii() and c.isalnum() else f"{ord(c):x}" for c in mot[:2])


def ecrire(dossier: Path, textes: list[dict], voisins: dict[str, list[tuple[str, float]]] | None = None) -> str:
    """textes : corpus, id, titre, annee, auteur, phrases [(xml:id, page, normalisé, imprimé)]. Rend la version de l'index."""
    dossier.mkdir(parents=True, exist_ok=True)
    occ: dict[str, dict[int, int]] = defaultdict(dict)
    formes: dict[int, dict[str, Counter]] = {1: defaultdict(Counter), 2: defaultdict(Counter)}
    livres, debut, fichiers = [], 0, {}
    for i, t in enumerate(textes):
        lignes = []
        for k, (sid, page, reg, orig) in enumerate(t["phrases"]):
            for masque, texte in ((1, reg), (2, orig)):
                for plie, forme in mots(texte):
                    d = occ[plie]
                    d[debut + k] = d.get(debut + k, 0) | masque
                    formes[masque][plie][forme] += 1
            lignes.append([sid, page, reg] if reg == orig else [sid, page, reg, orig])
        livres.append([t["corpus"], t["id"], t["titre"], str(t["annee"] or ""), t.get("auteur", ""), debut])
        debut += len(lignes)
        fichiers[f"t-{i}.js"] = f"REC.texte({i},{_js(lignes)});\n"
    morceaux, proches = defaultdict(list), defaultdict(list)

    def montree(plie: str) -> str:  # forme montrée : la plus fréquente, de préférence normalisée
        f = formes[1].get(plie) or formes[2][plie]
        forme = min(f, key=lambda w: (-f[w], w))
        return plie if re.search(r"[\s!]", forme) else forme
    for plie, v in sorted((voisins or {}).items()):
        proches[cle(plie)].append(" ".join([plie] + [montree(x) for x, _ in v]))
    for k, m in proches.items():
        fichiers[f"v-{k}.js"] = f"REC.voisins({_js(k)},{_js('!'.join(m))});\n"
    for plie in sorted(occ):
        forme = montree(plie)
        morceaux[cle(plie)].append(f"{plie} {forme} {len(occ[plie])} {coder(sorted(occ[plie].items()))}")
    for k, m in morceaux.items():
        fichiers[f"m-{k}.js"] = f"REC.mots({_js(k)},{_js('!'.join(m))});\n"
    version = hashlib.sha1("".join(fichiers[f] for f in sorted(fichiers)).encode()).hexdigest()[:10]
    fichiers["livres.js"] = (f"window.REC_LIVRES={{version:{_js(version)},phrases:{debut},cles:{_js(' '.join(sorted(morceaux)))},voisins:{_js(' '.join(sorted(proches)))},livres:{_js(livres)}}};\n")
    for nom, contenu in fichiers.items():
        (dossier / nom).write_text(contenu, encoding="utf-8")
    return version


def _js(x) -> str:
    # U+2028/2029 : fins de ligne pour JavaScript ; « </ » : jamais de balise fermante dans un script
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("\u2028", " ").replace("\u2029", " ").replace("</", "<\\/")
