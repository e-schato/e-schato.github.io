"""Références bibliques : lecture des balises <ref type="bible"> de la TEI (references.py, construire.references_bibliques)."""
import sys
from pathlib import Path

import pytest
from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import construire as K  # noqa: E402
import references as R  # noqa: E402

CORPUS = Path(__file__).resolve().parents[2] / "corpus-libelles" / "tei"


@pytest.mark.parametrize("cref, lieu, livre", [
    ("Is 42", "Isaïe 42", "Is"), ("1Co 6,15", "1 Corinthiens 6, 15", "1Co"), ("Ps 119", "Psaume 119", "Ps"), ("3R 17", "3 Rois 17", "Rois"),
    ("1S 13", "1 Samuel 13", "Rois"), ("2Par 22", "2 Paralipomènes 22", "Par"), ("4Esd 10", "4 Esdras 10", "Esd"), ("2M 7", "2 Maccabées 7", "Mac"),
    ("Ne 8", "Esdras et Néhémie 8", "Esd"), ("1P 2,17", "1 Pierre 2, 17", "1P"), ("3Jn 1", "3 Jean 1", "3Jn"), ("Mi 4", "Michée 4", "Mi"),
])
def test_lire(cref, lieu, livre):
    r = R.lire(cref)
    assert (r.lieu, r.livre) == (lieu, livre)


@pytest.mark.parametrize("cref", ["", None, "Isaie 42", "Is", "5R 3", "Co 6", "Is 42a"])
def test_sigle_inconnu(cref):
    with pytest.raises(ValueError):
        R.lire(cref)


@pytest.mark.parametrize("imprime, normalise, passage, attendu", [
    ("Eſaie 42.", "Ésaïe 42.", "Eſaie 42.", "Ésaïe 42."),
    ("contenues au ſixieſme chap. de l'Euangile S.Iean.Et par", "contenues au sixième chapitre de l'Évangile S. Jean. Et par", "ſixieſme chap. de l'Euangile S.Iean", "sixième chapitre de l'Évangile S. Jean"),
    ("voir en Ieremie 44. & en Oſée 2. Voila", "voir en Jérémie 44. et en Osée 2. Voilà", "Oſée 2.", "Osée 2."),
    ("3. Eſd.6.3. 1.Eſd.6.13.", "3. Esd.6.3. 1.Esd.6.13.", "3. Eſd.6.", "3. Esd.6."),
    ("Rom.4. & 15. que", "Rom. 4. et 15. que", "15", "15"),
])
def test_reporter(imprime, normalise, passage, attendu):
    d = imprime.index(passage)
    a, b = R.reporter(imprime, normalise, d, d + len(passage))
    assert normalise[a:b] == attendu


def tei(corps: str):
    return etree.fromstring(f'<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body><div><pb n="3"/>{corps}</div></body></text></TEI>')


def seg(n, orig, reg):
    return f'<seg xml:id="s{n}"><orig>{orig}</orig><reg>{reg}</reg></seg>'


def test_reference_en_marge_sur_deux_phrases():
    root = tei(f"<p>{seg(1, 'Texte', 'Texte')}<note><p>"
               + seg(2, '<lb/><ref type="bible" cRef="Rm 13" xml:id="a" next="#b">Rom.</ref>', "Rom.") + " "
               + seg(3, '<ref type="bible" xml:id="b" prev="#a">13.</ref> &amp; <ref type="bible" cRef="Rm 14">14</ref>.', "13. et 14.") + "</p></note></p>")
    a, b = K.references_bibliques(root)
    assert (a["lieu"], a["marge"], a["id"], a["page"], a["extrait"], a["imprime"]) == ("Romains 13", True, "s2", "3", "Rom. 13. et 14.", "Rom. 13.")
    assert (a["extrait"][a["debut"]:a["fin"]], b["extrait"][b["debut"]:b["fin"]], b["id"]) == ("Rom. 13.", "14", "s3")


def test_mot_coupe_dans_la_reference():
    root = tei(f"<p>{seg(1, 'au <ref type=%sbible%s cRef=%sRm 1%s>premier chapitre aux Ro¬<lb/>mains</ref>, dit' % ((chr(34),) * 4), 'au premier chapitre aux Romains, dit')}</p>")
    r, = K.references_bibliques(root)
    assert r["imprime"] == "premier chapitre aux Romains" and r["extrait"][r["debut"]:r["fin"]] == "premier chapitre aux Romains" and not r["marge"]


def test_la_balise_ne_change_pas_le_texte_affiche():
    avec = tei(f"<p>{seg(1, 'voir <ref type=%sbible%s cRef=%sIs 42%s>Eſaie<lb/>42.</ref> Voila' % ((chr(34),) * 4), 'voir Ésaïe 42. Voilà')}</p>")
    sans = tei(f"<p>{seg(1, 'voir Eſaie<lb/>42. Voila', 'voir Ésaïe 42. Voilà')}</p>")
    assert K.Rendu().corps(avec) == K.Rendu().corps(sans)
    assert K.phrases(avec) == K.phrases(sans)


@pytest.mark.skipif(not CORPUS.exists(), reason="corpus absent")
def test_toutes_les_balises_du_corpus_se_lisent():
    n = 0
    for f in CORPUS.glob("*.xml"):
        t = f.read_bytes()
        if b'type="bible"' not in t:
            continue
        root = etree.fromstring(t)
        L = K.references_bibliques(root)
        assert len(L) == t.count(b'cRef="'), f.name
        for r in L:
            assert r["extrait"][r["debut"]:r["fin"]].strip(), (f.name, r["imprime"])
        n += len(L)
    assert n > 1000
