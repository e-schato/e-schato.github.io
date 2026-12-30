"""Index de recherche du site (2026-12-29) : découpé, relu ici comme le fait static/recherche.js."""
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
import index_recherche as ir  # noqa: E402


def decoder(pos):
    """Même calcul que marquer() dans static/recherche.js."""
    out, p, v, poids = [], 0, 0, 1
    for x in pos:
        c = ord(x) - 35
        c -= c > 57
        if c >= 45:
            v += (c - 45) * poids
            poids *= 45
            continue
        v += c * poids
        p += v // 3
        out.append((p, v % 3 + 1))
        v, poids = 0, 1
    return out


def test_positions_aller_et_retour():
    pos = [(0, 3), (1, 1), (2, 2), (50, 3), (51, 1), (4000, 2), (900000, 3)]
    code = ir.coder(pos)
    assert decoder(code) == pos
    assert not re.search(r'[\s!"\\\\]', code)


def test_plier_graphies_anciennes():
    assert ir.plier("ROY") == ir.plier("roy") == "roy"
    assert ir.plier("Vniuerſel") == ir.plier("universel")
    assert ir.plier("Déclaration") == "declaration"
    assert ir.plier("mandẽment") == "mandement"
    assert ir.plier("&") == "et" and ir.plier("VVirtemberg") == ir.plier("Wirtemberg")


def test_plier_identique_en_javascript():
    js = (RACINE / "static" / "commun.js").read_text(encoding="utf-8")
    table = json.loads(re.search(r"const EQUIV = (\{.*?\});", js).group(1))
    assert table == ir.EQUIV


def test_mots_et_leur_forme():
    assert ir.mots("L'Égliſe, Pays-Bas") == [("l", "L"), ("eglise", "Égliſe"), ("pays", "Pays"), ("bas", "Bas")]


def lire(dossier):
    livres = json.loads(re.search(r"livres:(\[.*\])\}", (dossier / "livres.js").read_text(encoding="utf-8")).group(1))
    index = {}
    for f in dossier.glob("m-*.js"):
        k, s = json.loads("[" + f.read_text(encoding="utf-8")[len("REC.mots("):-3] + "]")
        assert f.name == f"m-{k}.js"
        for entree in s.split("!"):
            mot, forme, n, pos = entree.split(" ")
            assert ir.cle(mot) == k
            index[mot] = (forme, int(n), decoder(pos))
    return livres, index


def test_index_complet(tmp_path):
    textes = [{"corpus": "corpus", "id": "a", "titre": "A", "annee": "1563", "auteur": "X",
               "phrases": [("s1", "1", "le Roi de France", "le Roy de France"), ("s2", "2", "Dieu !", "Dieu !")]},
              {"corpus": "corpus", "id": "b", "titre": "B", "annee": "", "phrases": [("s1", "1", "au Roi", "au Roy")]}]
    ir.ecrire(tmp_path, textes)
    livres, index = lire(tmp_path)
    assert [x[5] for x in livres] == [0, 2]  # première phrase de chaque texte
    assert index["roi"] == ("Roi", 2, [(0, 1), (2, 1)]) and index["roy"] == ("Roy", 2, [(0, 2), (2, 2)])
    assert index["dieu"] == ("Dieu", 1, [(1, 3)])
    n, lignes = json.loads("[" + (tmp_path / "t-0.js").read_text(encoding="utf-8")[len("REC.texte("):-3] + "]")
    assert n == 0 and lignes == [["s1", "1", "le Roi de France", "le Roy de France"], ["s2", "2", "Dieu !"]]


def test_balise_fermante_neutralisee(tmp_path):
    ir.ecrire(tmp_path, [{"corpus": "c", "id": "a", "titre": "</script>", "annee": "", "phrases": []}])
    assert "</script>" not in (tmp_path / "livres.js").read_text(encoding="utf-8")


def test_page_recherche_et_lien_du_bandeau(tmp_path):
    from construire import construire
    corpus = tmp_path / "tei"
    corpus.mkdir()
    (corpus / "ustc-1.xml").write_text(
        '<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader><fileDesc><titleStmt><title>Essai</title></titleStmt></fileDesc></teiHeader>'
        '<text><body><p><seg xml:id="s1"><orig>Roy</orig><reg>Roi</reg></seg></p></body></text></TEI>', encoding="utf-8")
    construire([corpus], tmp_path / "site")
    page = (tmp_path / "site" / "recherche.html").read_text(encoding="utf-8")
    js = (RACINE / "static" / "recherche.js").read_text(encoding="utf-8")
    for x in set(re.findall(r'\$\("([\w-]+)"\)', js)) | {"de", "a", "dans", "tri", "debut", "imprime"}:
        assert f'id="{x}"' in page, x  # chaque élément que le script cherche est dans la page
    assert (tmp_path / "site" / "static" / "recherche" / "m-r-o.js").exists()
    accueil = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert 'href="recherche.html">Rechercher</a>' in accueil and 'action="recherche.html"' in accueil


def test_elements_de_la_recherche_dans_un_texte():
    import construire
    m = {k: "" for k in ("id", "titre", "annee", "ustc", "oclc", "numerisation", "source", "publie_le", "maj_le", "imprimeur", "lieu", "date",
                         "etendue", "exemplaire", "resume")} | {"auteurs": [], "langues": ["français"], "reproductions": [], "repertoires": [], "controle": "non"}
    page = construire.page_texte("corpus", m, "", [])
    js = (RACINE / "static" / "texte.js").read_text(encoding="utf-8")
    for x in set(re.findall(r'getElementById\("([\w-]+)"\)', js)) | {f"ici-{k}" for k in ("q", "n", "prec", "suiv", "tous")}:
        if not x.endswith("-"):
            assert f'id="{x}"' in page, x
