"""Références bibliques : ce que veulent dire les balises <ref type="bible" cRef="1Co 6,15"> de la TEI.

    lire("1Co 6,15")  ->  Ref(livre="1Co", partie="", chapitre=6, verset=15)      .lieu  ->  « 1 Corinthiens 6, 15 »

Les balises sont posées à la publication des textes ; l'en-tête de la TEI (<refsDecl>) dit comment lire cRef. Jusqu'au 2026-12-30, le
site cherchait lui-même les références dans le texte."""
from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from index_recherche import _plier_car

# sigle : nom affiché, partie ; dans l'ordre du canon de la Vulgate
AT, NT = "Ancien Testament", "Nouveau Testament"
LIVRES = {
    "Gn": ("Genèse", AT), "Ex": ("Exode", AT), "Lv": ("Lévitique", AT), "Nb": ("Nombres", AT),
    "Dt": ("Deutéronome", AT), "Jos": ("Josué", AT), "Jg": ("Juges", AT), "Rt": ("Ruth", AT),
    "Rois": ("Samuel et Rois", AT), "Par": ("Paralipomènes (Chroniques)", AT), "Esd": ("Esdras et Néhémie", AT), "Tb": ("Tobie", AT),
    "Jdt": ("Judith", AT), "Est": ("Esther", AT), "Jb": ("Job", AT), "Ps": ("Psaumes", AT),
    "Pr": ("Proverbes", AT), "Qo": ("Ecclésiaste", AT), "Ct": ("Cantique des cantiques", AT), "Sg": ("Sagesse", AT),
    "Si": ("Ecclésiastique", AT), "Is": ("Isaïe", AT), "Jr": ("Jérémie", AT), "Lm": ("Lamentations", AT),
    "Ba": ("Baruch", AT), "Ez": ("Ézéchiel", AT), "Dn": ("Daniel", AT), "Os": ("Osée", AT),
    "Jl": ("Joël", AT), "Am": ("Amos", AT), "Jon": ("Jonas", AT), "Mi": ("Michée", AT),
    "Na": ("Nahum", AT), "Ha": ("Habacuc", AT), "So": ("Sophonie", AT), "Ag": ("Aggée", AT),
    "Za": ("Zacharie", AT), "Ml": ("Malachie", AT), "Mac": ("Maccabées", AT),
    "Mt": ("Matthieu", NT), "Mc": ("Marc", NT), "Lc": ("Luc", NT), "Jn": ("Jean", NT),
    "Ac": ("Actes", NT), "Rm": ("Romains", NT), "1Co": ("1 Corinthiens", NT), "2Co": ("2 Corinthiens", NT),
    "Ga": ("Galates", NT), "Ep": ("Éphésiens", NT), "Ph": ("Philippiens", NT), "Col": ("Colossiens", NT),
    "1Th": ("1 Thessaloniciens", NT), "2Th": ("2 Thessaloniciens", NT), "1Tm": ("1 Timothée", NT), "2Tm": ("2 Timothée", NT),
    "Tt": ("Tite", NT), "He": ("Hébreux", NT), "Jc": ("Jacques", NT), "1P": ("1 Pierre", NT),
    "2P": ("2 Pierre", NT), "1Jn": ("1 Jean", NT), "2Jn": ("2 Jean", NT), "3Jn": ("3 Jean", NT),
    "Jude": ("Jude", NT), "Ap": ("Apocalypse", NT),
}
# livres réunis sur une ligne : sigle -> (code de la ligne, lettre de la partie, nom)
REUNIS = {"S": ("Rois", "S", "Samuel"), "R": ("Rois", "R", "Rois"), "Par": ("Par", "P", "Paralipomènes"), "Esd": ("Esd", "E", "Esdras"), "M": ("Mac", "M", "Maccabées")}
CREF = re.compile(r"([1-4]?)([A-Za-z]+) (\d+)(?:,(\d+))?")


@dataclass(frozen=True)
class Ref:
    livre: str        # code (clé de LIVRES)
    partie: str       # « S1 », « R3 »… pour les livres réunis sur une ligne ; sinon ""
    chapitre: int
    verset: int       # 0 : pas dit

    @property
    def lieu(self) -> str:
        """« 1 Corinthiens 6, 15 »."""
        nom = "Psaume" if self.livre == "Ps" else LIVRES[self.livre][0]
        if self.partie:
            nom = f"{self.partie[1:]} {next(n for _, l, n in REUNIS.values() if l == self.partie[0])}"
        return f"{nom} {self.chapitre}" + (f", {self.verset}" if self.verset else "")


def lire(cref: str) -> Ref:
    """La référence dite par l'attribut cRef ; ValueError si le sigle n'est pas connu."""
    m = CREF.fullmatch(cref or "")
    if not m:
        raise ValueError(f"cRef illisible : {cref!r}")
    num, sigle, chapitre, verset = m[1], m[2], int(m[3]), int(m[4] or 0)
    if num and sigle in REUNIS:
        code, lettre, _ = REUNIS[sigle]
        return Ref(code, lettre + num, chapitre, verset)
    code = "Esd" if sigle == "Ne" else num + sigle
    if code not in LIVRES:
        raise ValueError(f"livre inconnu : {cref!r}")
    return Ref(code, "", chapitre, verset)


def plier_carte(s: str) -> tuple[str, list[int]]:
    """Forme pliée (index_recherche.plier) et, pour chacun de ses signes, sa place dans s."""
    plie, carte = [], []
    for i, c in enumerate(s):
        for p in ("'" if c in "’'" else _plier_car(c)):
            plie.append(" " if p.isspace() else p)
            carte.append(i)
    return "".join(plie), carte


def reporter(imprime: str, normalise: str, debut: int, fin: int) -> tuple[int, int]:
    """Place, dans la phrase normalisée, du passage debut-fin de la phrase imprimée (« Eſaie 42. » → « Ésaïe 42. »)."""
    if imprime == normalise:
        return debut, fin
    a, ca = plier_carte(imprime)
    b, cb = plier_carte(normalise)
    x = [k for k, i in enumerate(ca) if debut <= i < fin and a[k] != " "]
    communs = [bloc.b + k - bloc.a for bloc in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
               for k in range(bloc.a, bloc.a + bloc.size) if x and x[0] <= k <= x[-1] and a[k] != " "]
    if not communs:
        return 0, 0
    d, f = cb[communs[0]], cb[communs[-1]] + 1
    while d > 0 and not normalise[d - 1].isspace() and normalise[d - 1] not in "([,;.":
        d -= 1
    while f < len(normalise) and normalise[f].isalnum() and normalise[f - 1].isalnum():  # « chap » → « chapitre »
        f += 1
    if normalise[f - 1] != "." and imprime[fin - 1] == "." and normalise[f:f + 1] == ".":
        f += 1
    return d, f
