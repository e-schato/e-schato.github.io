"""Références bibliques (references.py) : exemples pris dans les textes."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import references as R  # noqa: E402


def lieux(texte, note=False, biblique=False):
    return [r.lieu for r in R.trouver(texte, note, biblique)]


@pytest.mark.parametrize("texte, attendu", [
    ("1. Cor. 12 v. 25.  1. Cor. 6. v. 15.", ["1 Corinthiens 12, 25", "1 Corinthiens 6, 15"]),
    ("Pſal.119.  3.Reg.19.  Rom.7.  Heb.11.", ["Psaume 119", "3 Rois 19", "Romains 7", "Hébreux 11"]),
    ("a Philipi.ij.  b Eſaye xiiij.  Eccleſiaſtique x.", ["Philippiens 2", "Isaïe 14", "Ecclésiastique 10"]),
    ("Hierem. 7. & 22.", ["Jérémie 7", "Jérémie 22"]),
    ("1. Rois 2. & 3.", ["1 Rois 2", "1 Rois 3"]),
    ("Io.1. Mar.1. Matth.3", ["Jean 1", "Marc 1", "Matthieu 3"]),       # le 1 est le chapitre de Jean, pas un numéro de Marc
    ("Eccle.44", ["Ecclésiastique 44"]), ("Eccle.8", ["Ecclésiaste 8"]),  # l'Ecclésiaste n'a que douze chapitres
    ("Rom. 13.", ["Romains 13"]), ("Heb.9. v.24.", ["Hébreux 9, 24"]),
])
def test_en_marge(texte, attendu):
    assert lieux(texte, note=True) == attendu


@pytest.mark.parametrize("texte, attendu", [
    ("au premier chapitre de l'epiſtre aux Romains", ["Romains 1"]),
    ("contenues au ſixieſme chap. de l'Euangile S.Iean", ["Jean 6"]),
    ("lequel eſcriuant ſur ce paſſage du 19. chap. d'Eſaie, Ie bailleray", ["Isaïe 19"]),
    ("au 2.chap.de la ſeconde aux Theſſ. baille cinq marques de l'Antechriſt", ["2 Thessaloniciens 2"]),
    ("Item, au premier des Rois, chap.4. Iuda & Iſrael", ["1 Rois 4"]),
    ("S. Paul aux Corinthiens 13. chap. de la premiere Epiſtre.", ["1 Corinthiens 13"]),
    ("Au III.Liure des Roys Chap.X. Les Mignons", ["3 Rois 10"]),
    ("le texte de l'Euangile ſainct Luc cha. 21. ou Ieſus parlãt à ſes diſciples", ["Luc 21"]),
    ("contre la Majeſté du Roy. ECCLESIASTE, 8.V. 4. Selon la parole du Roy", ["Ecclésiaste 8, 4"]),
])
def test_dans_le_texte(texte, attendu):
    assert lieux(texte) == attendu


@pytest.mark.parametrize("texte", [
    "le Roy Iean 2. & ſuiuent", "le Pape Iehan 22. diſtraite", "Philippe 2. Roy d'Eſpagne", "lib. 3. tit. 6. l. 1.", "q. 40.num. 19. cum multis",
    "ſainct Luc.^3 Guillaume Lindan", "l'autre fut pere de Marie troiſieſme de Iean 1. Comte de Dreux", "Socrate, liu. 6. hiſt. Eccleſ. cha.5.",
    "ils eſtoient au nombre de 20. hommes", "rue ſainct Iacques. 1589", "aux Hebrieux 20 fois", "Matth. 32.", "le duc d'Albe 12 Mars",
    "ſix marcs 12 onces", "le premier iour de Iuin 1560",
])
def test_ce_qui_n_en_est_pas(texte):
    assert lieux(texte) == [] and lieux(texte, note=True) == []


def test_un_livre_qui_cite_la_bible_en_marge():
    # « Luc 10. &.15. auec les Peres » seul ne suffit pas ; dans un livre plein de références sûres, si
    notes = [("1. Cor. 7.", True), ("Geneſ. 41.", True), ("2. Mac. 7.", True), ("Voy Luc. 4 & S. Aug.", True), ("Voy Luc. 4 & S. Aug.", False)]
    assert [[r.lieu for r in l] for l in R.du_livre(notes)][3:] == [["Luc 4"], []]
    assert [r.lieu for r in R.du_livre(notes[3:])[0]] == []


def test_place_dans_le_texte():
    t = "cõme on peut voir en Ieremie 44. & en Oſée 2. Voila"
    assert [t[r.debut:r.fin].strip(" .") for r in R.trouver(t)] == ["Ieremie 44", "Oſée 2"]


def test_nombres():
    assert [R.nombre(x) for x in ("24", "xxiiii", "xl", "cxix", "ix", "uingt-quatriesme", "vingt", "abc", "")] == [24, 24, 40, 119, 9, 24, 0, 0, 0]


def test_tous_les_livres_ont_un_nom():
    assert len(R.LIVRES) == len({v[0] for v in R.LIVRES.values()})
    for nom in ("Genèse 3", "Exode 22", "Cantique 4", "Apocalypse 13", "Zacharie 13", "Malachie 4", "Actes 9"):
        assert lieux(nom, note=True), nom
