"""Références bibliques des textes : « Matth. 24 », « 1. Cor. 6. v. 15 », « au septiesme chapitre de Daniel ».

    trouver("Matth. 24. Dan.7")  ->  [Ref(livre="Mt", chapitre=24, …), Ref(livre="Dn", chapitre=7, …)]

On cherche dans la forme pliée (index_recherche.plier : minuscules, sans accents, u = v, i = j), donc dans l'imprimé comme dans
le texte normalisé. Une référence n'est retenue que si le livre a bien ce chapitre (numérotation de la Vulgate, la plus longue des
deux pour les psaumes). Prudence : les abréviations qui servent aussi au droit ou aux auteurs anciens (Tit., Num., Philip., Reg.)
demandent un contexte biblique ; un second nombre sans « v. » (« Gen. 6. 7 ») peut être un verset ou un chapitre : seul le
premier compte."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from index_recherche import _plier_car

# code : nom affiché, partie, nombre de chapitres, formes abrégées ou entières (pliées ; expressions régulières)
AT, NT = "Ancien Testament", "Nouveau Testament"
LIVRES = {
    "Gn": ("Genèse", AT, 50, r"gen(?:es(?:is|e)?)?"),
    "Ex": ("Exode", AT, 40, r"exo?(?:d(?:e|i|us|o)?)?"),
    "Lv": ("Lévitique", AT, 27, r"leui?(?:t(?:i(?:c(?:i|us|o)?|que)?)?)?"),
    "Nb": ("Nombres", AT, 36, r"num(?:er(?:i|orum)?)?|nomb(?:res?)?"),
    "Dt": ("Deutéronome", AT, 34, r"deu(?:t(?:er(?:o(?:n(?:om(?:e|ii?|io|ium)?)?)?)?)?)?"),
    "Jos": ("Josué", AT, 24, r"ios(?:ue)?"),
    "Jg": ("Juges", AT, 21, r"iudic(?:um)?|iuges|iug"),
    "Rt": ("Ruth", AT, 4, r"ruth"),
    "Rois": ("Samuel et Rois", AT, 31, r"sam(?:u(?:el(?:is)?)?)?|reg(?:um?|u)?|ro[iy]s"),
    "Par": ("Paralipomènes (Chroniques)", AT, 36, r"par(?:a(?:l(?:i(?:p(?:om(?:enon)?)?)?)?)?)?|chron(?:i(?:q(?:ues?)?)?)?"),
    "Esd": ("Esdras et Néhémie", AT, 16, r"esd(?:r(?:as?|ae)?)?|nehe?m(?:ie|iae)?"),
    "Tb": ("Tobie", AT, 14, r"tob(?:ie?|iae|ias)?"),
    "Jdt": ("Judith", AT, 16, r"iudith"),
    "Est": ("Esther", AT, 16, r"esth?(?:er)?"),
    "Jb": ("Job", AT, 42, r"iob"),
    "Ps": ("Psaumes", AT, 151, r"ps(?:al(?:m(?:e|us|o|i)?)?|eau?(?:l)?me|aumes?|al?mes?)?|pseaumes?|pseaulmes?"),
    "Pr": ("Proverbes", AT, 31, r"prou(?:er(?:b(?:es?|iorum)?)?)?|parab(?:oles)?"),
    "Qo": ("Ecclésiaste", AT, 12, r"eccl?es?iastes?|eccle|ecclesiastae|eccles"),
    "Ct": ("Cantique des cantiques", AT, 8, r"cant(?:ic(?:orum|um|o)?|ique)?"),
    "Sg": ("Sagesse", AT, 19, r"sap(?:ien(?:t(?:iae|ie)?)?)?|sagesse"),
    "Si": ("Ecclésiastique", AT, 51, r"eccl?es?iastic(?:us|i|que|o)?|eccl?es?iastique|eccli"),
    "Is": ("Isaïe", AT, 66, r"is(?:a(?:i(?:e|ae|as|ah)?|y[e]?)?)?|es(?:a(?:i(?:e|as|ae)?|y[e]?)?)"),
    "Jr": ("Jérémie", AT, 52, r"h?ier(?:e(?:m(?:i(?:e|ae|as)?)?)?)?"),
    "Lm": ("Lamentations", AT, 5, r"(?:la|thr?e)(?:me?n(?:t(?:at(?:ions?)?)?)?|n(?:or(?:um)?)?)|lam"),
    "Ba": ("Baruch", AT, 6, r"bar(?:uch?)?"),
    "Ez": ("Ézéchiel", AT, 48, r"eze(?:ch?(?:i(?:el(?:is)?)?)?)?|ezec"),
    "Dn": ("Daniel", AT, 14, r"dan(?:i(?:el(?:is)?)?)?"),
    "Os": ("Osée", AT, 14, r"os(?:ee?|eae)?"),
    "Jl": ("Joël", AT, 4, r"ioel(?:is)?"),
    "Am": ("Amos", AT, 9, r"amos"),
    "Jon": ("Jonas", AT, 4, r"ion(?:as?|ae)"),
    "Mi": ("Michée", AT, 7, r"mich(?:e(?:e|ae|as)?)?"),
    "Na": ("Nahum", AT, 3, r"nahum"),
    "Ha": ("Habacuc", AT, 3, r"h?abac(?:uc)?"),
    "So": ("Sophonie", AT, 3, r"sophon(?:ie|iae)?"),
    "Ag": ("Aggée", AT, 2, r"agg(?:ee|aei|e)"),
    "Za": ("Zacharie", AT, 14, r"zach?(?:a(?:r(?:ie?|iae)?)?)?"),
    "Ml": ("Malachie", AT, 4, r"malac(?:h(?:ie?|iae)?)?"),
    "Mac": ("Maccabées", AT, 16, r"mach?(?:ab(?:ee?s?|aeorum|e)?|h)?|macc?h?ab(?:ees|eorum)?|macha"),
    "Mt": ("Matthieu", NT, 28, r"mat(?:t(?:h(?:ae(?:us|i|um|o)?|ieu|i|e(?:us|i)?|aeum)?|ieu)?|h(?:ieu|aei|eus|i|ae)?|h)?"),
    "Mc": ("Marc", NT, 16, r"marc(?:us|i|um)?|mar"),
    "Lc": ("Luc", NT, 24, r"luc(?:ae?|as|am)?"),
    "Jn": ("Jean", NT, 21, r"ioa?(?:n(?:n(?:es|is|em|e)?|es|is)?|h(?:an(?:nis|nes)?)?)?|ieh?an|iea"),
    "Ac": ("Actes", NT, 28, r"act(?:es?|orum|uum|or|a|is)?"),
    "Rm": ("Romains", NT, 16, r"rom(?:a(?:i(?:ns)?|n(?:os|o)?)?)?"),
    "1Co": ("1 Corinthiens", NT, 16, None),
    "2Co": ("2 Corinthiens", NT, 13, None),
    "Co": ("Corinthiens", NT, 16, r"cor(?:i(?:n(?:t(?:h(?:ios?|iens)?|iens)?)?)?)?"),
    "Ga": ("Galates", NT, 6, r"gal(?:a(?:t(?:as?|hes|es)?)?)?"),
    "Ep": ("Éphésiens", NT, 6, r"eph(?:es?(?:ios?|iens)?)?"),
    "Ph": ("Philippiens", NT, 4, r"phi(?:l(?:i(?:p(?:p(?:ens(?:es)?|iens)?|iens|i)?)?)?)?"),
    "Col": ("Colossiens", NT, 4, r"col(?:o(?:s(?:s(?:ens(?:es)?|iens)?|iens)?)?)?"),
    "1Th": ("1 Thessaloniciens", NT, 5, None),
    "2Th": ("2 Thessaloniciens", NT, 3, None),
    "Th": ("Thessaloniciens", NT, 5, r"thes(?:s(?:a(?:l(?:o(?:n(?:iciens|icenses|ic)?)?)?)?)?|al(?:oniciens|on)?)?"),
    "1Tm": ("1 Timothée", NT, 6, None),
    "2Tm": ("2 Timothée", NT, 4, None),
    "Tm": ("Timothée", NT, 6, r"tim(?:o(?:t(?:h(?:ee|eum|e)?)?)?)?"),
    "Tt": ("Tite", NT, 3, r"tit(?:e|um)?"),
    "He": ("Hébreux", NT, 13, r"h?ebr?(?:e(?:ux|os)|ae(?:os)?|i(?:eux)?)?"),
    "Jc": ("Jacques", NT, 5, r"iac(?:q(?:ues)?|ob(?:i|us)?)?|iaques"),
    "1P": ("1 Pierre", NT, 5, None),
    "2P": ("2 Pierre", NT, 3, None),
    "P": ("Pierre", NT, 5, r"pet(?:r(?:i|us)?)?|pier(?:re)?"),
    "1Jn": ("1 Jean", NT, 5, None),
    "2Jn": ("2 Jean", NT, 1, None),
    "3Jn": ("3 Jean", NT, 1, None),
    "Jude": ("Jude", NT, 1, r"iude|iudae"),
    "Ap": ("Apocalypse", NT, 22, r"apoc?(?:a(?:l(?:[iy]p(?:se?|sis|s)?)?)?)?|apoca|reuelations?"),
}
ORDRE = {code: i for i, code in enumerate(LIVRES)}
# livres en plusieurs parties : numéro -> code, ou None quand la ligne du tableau les réunit
NUMEROTES = {"Co": "12", "Th": "12", "Tm": "12", "P": "12", "Jn": "123", "Rois": "1234", "Par": "12", "Esd": "1234", "Mac": "12"}
# sans numéro devant, l'abréviation ne suffit pas : trop de sens possibles
NUMERO_OBLIGE = {"Rois", "Par", "Esd", "Mac", "Co", "Th", "Tm", "P"}
CHAP_ROIS = {("Sam", 1): 31, ("Sam", 2): 24, ("R", 1): 31, ("R", 2): 25, ("R", 3): 22, ("R", 4): 25}
# formes trop courtes ou trop courantes en droit, chez les historiens ou en français : il faut un appui biblique (voir _appui)
FAIBLES = {"num", "tit", "tite", "tim", "ex", "exo", "is", "es", "esa", "ios", "iob", "act", "acte", "actes", "gal", "col", "phi", "phil", "phili", "philip", "philipi", "philipp", "par",
           "mar", "marc", "luc", "io", "ioa", "ioan", "ioann", "ioannes", "ioannis", "iean", "iehan", "iea", "iac", "iacq", "iacques", "iaques", "iacob", "iacobi", "iacobus", "iude", "bar", "reg", "rois", "roys", "mat", "leu", "deu",
           "os", "esther", "est", "ruth", "prou", "cant", "sap", "sagesse", "nombre", "nombres", "nomb", "eccle", "eccles", "eccl", "daniel", "ion", "ionas", "mich", "michee", "lam",
           "pierre", "pier", "pet", "petri", "petrus", "iuges", "iug", "iudic", "rom", "romain", "romains", "romano", "romanos", "heb", "hebr", "hier", "ier", "iere", "ps", "chron", "chroniques", "chroniq", "chronique", "gen", "dan", "sam", "cor", "eph", "zac", "ap",
           "apo", "matthieu", "mathieu", "marcus", "marci", "lucas", "lucae", "luca", "cantique", "prouerbes", "zacharie", "samuel", "esdras", "tobie", "iudith", "iosue", "baruch", "parab"}

ROMAIN = r"(?:(?:c{1,3}|x?c)?(?:l?x{1,4}|xl|l)?(?:i?u|ix|u?i{1,4})?)"
NOMBRE = rf"(?:\d{{1,3}}|{ROMAIN})"
UNITES = {"premier": 1, "second": 2, "deuxiesme": 2, "deuxieme": 2, "troisiesme": 3, "troisieme": 3, "tiers": 3, "quatriesme": 4, "quatrieme": 4, "quatre": 4,
          "cinquiesme": 5, "cinquieme": 5, "cinq": 5, "sixiesme": 6, "sixieme": 6, "six": 6, "septiesme": 7, "septieme": 7, "sept": 7, "huictiesme": 8, "huitiesme": 8,
          "huitieme": 8, "huit": 8, "neufiesme": 9, "neufuiesme": 9, "neuuiesme": 9, "neuuieme": 9, "neuf": 9, "dixiesme": 10, "dixieme": 10, "dix": 10,
          "onziesme": 11, "onzieme": 11, "onze": 11, "douziesme": 12, "douzieme": 12, "douze": 12, "treziesme": 13, "treizieme": 13, "treize": 13,
          "quatorziesme": 14, "quatorzieme": 14, "quatorze": 14, "quinziesme": 15, "quinzieme": 15, "quinze": 15, "seiziesme": 16, "seizieme": 16, "seize": 16,
          "uingtiesme": 20, "uingtieme": 20, "uingt": 20, "trentiesme": 30, "trentieme": 30, "trente": 30, "quarantiesme": 40, "quarantieme": 40, "quarante": 40,
          "cinquantiesme": 50, "cinquantieme": 50, "cinquante": 50, "unieme": 1, "uniesme": 1, "un": 1}
MOT_NOMBRE = "|".join(sorted(UNITES, key=len, reverse=True))
EN_LETTRES = rf"(?:{MOT_NOMBRE})(?:[ -](?:et )?(?:{MOT_NOMBRE}))?"
NUM_LIVRE = {"i": 1, "ii": 2, "iii": 3, "iiii": 4, "iu": 4, "prima": 1, "primo": 1, "primi": 1, "secunda": 2, "secundo": 2, "secundi": 2, "tertio": 3, "tertii": 3, "quarto": 4,
             "premier": 1, "premiere": 1, "second": 2, "seconde": 2, "deuxieme": 2, "deuxiesme": 2, "troisieme": 3, "troisiesme": 3, "tiers": 3, "quatrieme": 4, "quatriesme": 4}

_formes = {code: v[3] for code, v in LIVRES.items() if v[3]}
_NOMS = "|".join(f"(?P<{c}>{f})" for c, f in sorted(_formes.items(), key=lambda x: -len(x[1])))
_LIVRE = rf"(?P<nom>{_NOMS})(?![a-z])"
_NUMERO = rf"(?:(?P<num>[1-4]|{'|'.join(sorted(NUM_LIVRE, key=len, reverse=True))})(?![a-z0-9])[.,]? ?(?:(?:epi[a-z]*|liure|lib|chap)[.]? ?)?(?:(?:de|du|des|aux|au|ad|d'|a|s|sainct|saint|b)[. ] ?){{0,3}})?"
_CHAP = r"(?:chapitres?|chap|chapi|chapit|cha|capite|capit|capitulo|cap|ca|ch|c)(?![a-z])"
# « 1. Cor. 6. v. 15 », « Matth. xxiiii. », « Daniel, chapitre 7 », « Psaume 109 »
ABREGE = re.compile(rf"(?<![a-z0-9]){_NUMERO}{_LIVRE}[.,:]? ?(?:(?:au|a|en|et|ps|psal)[. ] ?)?(?P<ch>{_CHAP}[.,]? ?)?(?P<n>{NOMBRE})(?![a-z0-9])(?P<reste>[.,:;]?(?: ?(?:ch|chap|cap|c)(?![a-z])[.]?)?)")
# « au 24. chapitre de S. Matthieu », « au septiesme de Daniel », « au vingt-quatriesme chap. de S. Matth. »
PROSE = re.compile(rf"(?<![a-z0-9])(?:au|aux|en|le|du|sur le|ou|et|dans le|ch|chap|chapitre|chapitres|psaume|cap|capite)[. ] ?(?P<n>{NOMBRE}|{EN_LETTRES})(?![a-z0-9])[.,]? ?(?:e |me |iesme )?"
                   rf"(?P<ch>{_CHAP}[.,]? ?)?(?:(?:du|de la|de l'|de l |de|des|d'|en|aux|ad|a la|a|au|liure|lib|prophete|sainct|saint|s|l'|la|l|epistre|epitre|epist|euangile|selon|m)[. ']? ?){{1,6}}"
                   rf"(?P<num>[1-4]|{'|'.join(sorted(NUM_LIVRE, key=len, reverse=True))})?[.]? ?(?:(?:liure|epistre|epitre|lib)[.]? )?(?:(?:aux|des|du|de|ad|d'|a)[. ] ?)?{_LIVRE}")
VERSET = re.compile(r"[.,:; ]{0,3}(?:u|uer|uers|uerset|uersets|uerf)[.]? ?(\d{1,3})")
SUITE = re.compile(rf"[.,; ]{{0,3}}et ?[.]? ?(?:{_CHAP}[.]? ?)?(\d{{1,3}})(?![a-z0-9])")
# droit, histoire, renvois : ce qui précède dit que le nom n'est pas celui d'un livre biblique
CONTRE = re.compile(r"(?:\bff|\bl|\blib|\bcod|\bdigest|\bglos|\bbar(?:t(?:ol)?)?|\bbald|\bq|\bdist|\bpanor|\bextra|\btit|\bconsil|\bsess|\bregle)[. ]{1,2}$|(?:\broi|\broy|\bpape|\bconte|\bcomte|\bduc|\bmaistre|\bmessire|\bsieur|\brue|\bcapitaine|\bfrere) $")
APRES = re.compile(r"^[.,: ]{0,2}(?:ff|dig|iour|iours|de may|de iuin|de iuillet|aoust|septembre|octobre|nouembre|decembre|ianuier|feurier|mars|auril|mil|cens|cent|ans|liures|escus|sols|hommes|cheuaux|soldats|du mois|de ce mois|iesme|homme|personnes|lieues|enseignes|compagnies|uaisseaux)\b")
SAINT = re.compile(r"(?:\bs|\bst|\bsainct|\bsaint|\bapostre|\beuangeliste|\beuangile|\bprophete|\bprofete|\bpsalmiste|\bepistre|\bepist|\bad|\baux|\bliure de|\ben|\bselon|\bapud|\bin|\bdict|\bdit)[. ]{1,2}(?:de |du |des |aux |ad |a )?$")
BIBLE_AUTOUR = re.compile(r"(?<![a-z])(?:escriture|euangile|prophete|apostre|epistre|scriptur|s\. ?paul|sainct paul|saint paul|moyse|dauid|psalm|seigneur dit|dieu dit|commande)")
# note réduite à une référence : « Rom. 13. », « c Luc xxij. », « Iean 9. v. 3 »
NOTE_SEULE = re.compile(rf"(?:[a-z*][.)]? )?{_NUMERO}(?!num|tit|par|bar|col|mar[ .])(?:{'|'.join(f for f in _formes.values())})[.,]? ?(?:{_CHAP}[.,]? ?)?{NOMBRE}[., ]{{0,2}}(?:(?:u|uers|et|c|a|b|d|e|f)[. ]{{0,2}})?(?:\d{{1,3}})?[., ]*")


@dataclass(frozen=True)
class Ref:
    livre: str        # code (clé de LIVRES)
    partie: str       # « 1 », « 3 »… pour les livres réunis sur une ligne (Rois, Maccabées) ; sinon ""
    chapitre: int
    verset: int       # 0 : pas dit
    debut: int        # place dans le texte donné
    fin: int

    @property
    def lieu(self) -> str:
        """« 1 Corinthiens 6, 15 »."""
        nom = LIVRES[self.livre][0]
        if self.partie:
            nom = f"{self.partie[1:]} {({'S': 'Samuel', 'R': 'Rois', 'P': 'Paralipomènes', 'E': 'Esdras', 'M': 'Maccabées'})[self.partie[0]]}"
        elif self.livre == "Ps":
            nom = "Psaume"
        return f"{nom} {self.chapitre}" + (f", {self.verset}" if self.verset else "")


def plier_carte(s: str) -> tuple[str, list[int]]:
    plie, carte = [], []
    for i, c in enumerate(s):
        for p in ("'" if c in "’'" else _plier_car(c)):
            plie.append(" " if p.isspace() else p)
            carte.append(i)
    return "".join(plie), carte


def nombre(s: str) -> int:
    """« 24 », « xxiiii » (plié : u = v), « vingt-quatriesme » -> 24 ; 0 si ce n'est pas un nombre."""
    s = s.strip(" .,")
    if s.isdigit():
        return int(s)
    if s and set(s) <= set("iuxlc"):
        v = [{"i": 1, "u": 5, "x": 10, "l": 50, "c": 100}[c] for c in s]
        return sum(-a if any(b > a for b in v[k + 1:k + 2]) else a for k, a in enumerate(v))
    mots = [m for m in re.split(r"[ -]", s) if m != "et"]
    return sum(UNITES[m] for m in mots) if mots and all(m in UNITES for m in mots) else 0


def _livre(m) -> tuple[str, str] | None:
    """(code, partie) du livre nommé, ou None si le numéro manque ou ne va pas."""
    code = next(c for c in _formes if m.group(c))
    num = m.group("num")
    n = int(num) if num and num.isdigit() else NUM_LIVRE.get(num or "", 0)
    if code == "Rois":
        if not n or (m.group("nom").startswith("sam") and n > 2):
            return None
        return code, ("S" if m.group("nom").startswith("sam") else "R") + str(n)
    if code in ("Par", "Mac", "Esd"):
        if m.group("nom").startswith("neh"):
            return code, ""
        return (code, {"Par": "P", "Mac": "M", "Esd": "E"}[code] + str(n)) if n and str(n) in NUMEROTES[code] else None
    if code in NUMEROTES:
        if n and str(n) in NUMEROTES[code]:
            return f"{n}{code}", ""
        if code in NUMERO_OBLIGE:
            return (code, "") if code in ("Co", "Th", "Tm") and not n else None
    return code, ""


def _maximum(code: str, partie: str) -> int:
    if partie[:1] in ("S", "R"):
        return CHAP_ROIS[("Sam" if partie[0] == "S" else "R", int(partie[1]))]
    return LIVRES[code][2]


def trouver(texte: str, note: bool = False, biblique: bool = False) -> list[Ref]:
    """Références d'un passage. note : passage pris en marge, où une note réduite à « Rom. 13. » se suffit ; biblique : note d'un
    livre qui cite sûrement la Bible en marge (voir du_livre), ses abréviations courtes sont donc sûres."""
    p, carte = plier_carte(texte)
    biblique = note and (biblique or bool(NOTE_SEULE.fullmatch(p.strip())))
    refs: list[Ref] = []
    pris: list[tuple[int, int]] = []

    def essayer(m, sur: bool) -> None:
        # le numéro lu devant le livre peut être la fin de la référence d'avant (« Rom. 8. 1. Cor. 3 ») : c'est bien le numéro du livre
        l = _livre(m)
        n = nombre(m.group("n"))
        if l and l[0] == "Qo" and 12 < n <= 51:  # « Eccle. 44 » : l'Ecclésiaste n'a que douze chapitres
            l = ("Si", "")
        if not l or not n or n > _maximum(*l):
            return
        nom = m.group("nom")
        # « Io.1. Mar.1 » : le 1 est le chapitre de Jean, Marc n'a pas de numéro
        numerote = l[0] not in _formes or bool(l[1])
        debut = m.start() if numerote or m.re is PROSE else m.start("nom")
        if any(a < m.end() and debut < b for a, b in pris):
            return
        avant = p[max(0, debut - 40):debut]
        debut_nom = p[max(0, m.start("nom") - 25):m.start("nom")]
        if re.search(r"(?:hist|histoire|historiae)[. ]{1,2}$", avant):  # « Socrate, hist. Eccles. cha. 5 »
            return
        if CONTRE.search(avant) and not SAINT.search(debut_nom):
            return
        if "^" in texte[carte[m.start("nom")]:carte[m.start("n")]]:  # appel de note : « sainct Luc.^3 »
            return
        if l[0].endswith("Jn") and (m.re is PROSE or (m.group("num") or "").isalpha()) and not (SAINT.search(debut_nom) or "epi" in m.group(0)):  # « troisiesme fils de Jean 1. Comte de Dreux »
            return
        if APRES.search(p[m.end("n"):m.end("n") + 25]) and not m.group("ch"):
            return
        if nom in ("tit", "tite") and not re.search(r"\bad[. ]$|\ba $", debut_nom):
            return
        romain = not m.group("n").isdigit()
        if romain and len(m.group("n")) == 1 and not m.group("ch") and not (note and len(nom) > 4 and m.group("n") in "iux"):
            return
        appui = sur or bool(m.group("ch")) or bool(m.group("num")) or bool(SAINT.search(debut_nom)) or bool(VERSET.match(p, m.end("n")))
        abrege = p[m.end("nom"):m.end("nom") + 1] == "."
        majuscule = texte[carte[m.start("nom")]].isupper()
        if not majuscule:
            return
        if nom in FAIBLES and not appui and not (abrege and BIBLE_AUTOUR.search(p)):
            return
        # « le Roi Jean 2 », « Philippe 2 », « Pierre 3 » : un nom entier sans point ni chapitre n'est pas une référence
        v = VERSET.match(p, m.end("n")) if m.re is ABREGE else None
        pris.append((debut, v.end() if v else m.end()))
        code, partie = l
        if code in ("Co", "Th", "Tm") and (e := re.match(r"[. ]{0,3}(?:chap[a-z]*[. ]{1,2})?(?:de|en) (?:la |sa )?(premiere|seconde|deuxies?me) epi", p[m.end():])):
            code = ("1" if e.group(1) == "premiere" else "2") + code  # « aux Corinthiens 13. chap. de la premiere Epistre »
        a, b = carte[debut], carte[(v.end() if v else m.end()) - 1] + 1
        refs.append(Ref(code, partie, n, int(v.group(1)) if v else 0, a, b))
        if m.re is ABREGE and not v and not romain:  # « Hierem. 7. & 22. » : d'autres chapitres
            fin = m.end("n")
            while s := SUITE.match(p, fin):
                k = int(s.group(1))
                if not n < k <= _maximum(code, partie) or re.match(r"[. ]{0,2}(?:" + _NOMS_SIMPLES + r")(?![a-z])", p[s.end():]):
                    break
                refs.append(Ref(code, partie, k, 0, carte[s.start(1)], carte[s.end(1) - 1] + 1))
                pris.append((s.start(), s.end()))
                fin = s.end()

    def passe(sur: bool) -> None:
        for rx in (ABREGE, PROSE):
            for m in _tous(rx, p):
                essayer(m, sur)
    passe(biblique)
    if refs and not biblique:  # une référence sûre à côté rend sûres les abréviations courtes
        passe(True)
    return sorted(refs, key=lambda r: r.debut)


def du_livre(passages: list[tuple[str, bool]]) -> list[list[Ref]]:
    """Références de tous les passages (texte, pris en marge) d'un même livre."""
    un = [trouver(t, note) for t, note in passages]
    if sum(len(r) for r, (_, note) in zip(un, passages) if note) >= 3:  # il cite la Bible en marge
        un = [trouver(t, note, True) if note else r for r, (t, note) in zip(un, passages)]
    return un


_NOMS_SIMPLES = "|".join(f for f in _formes.values())


def _tous(rx, p: str):
    """Toutes les correspondances, même quand la précédente a échoué plus loin (finditer sauterait la seconde)."""
    pos = 0
    while m := rx.search(p, pos):
        yield m
        pos = m.start() + 1
