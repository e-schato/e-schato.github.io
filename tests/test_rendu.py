"""Tests du rendu HTML : un test par demande sur ce qui s'affiche dans chaque vue.

Lancer :  ../chaine/.venv/bin/python -m pytest -q tests
La vue normalisée masque ce qui porte la classe « diplo », « fw » ou « pb-orig » (cf. static/style.css)."""
import sys
from pathlib import Path

from lxml import etree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import construire  # noqa: E402
from construire import Rendu  # noqa: E402

TEI = "http://www.tei-c.org/ns/1.0"
CSS = (Path(__file__).resolve().parent.parent / "static" / "style.css").read_text(encoding="utf-8")


def rendu(body: str) -> str:
    root = ET.fromstring(f'<TEI xmlns="{TEI}"><text><body><div>{body}</div></body></text></TEI>')
    return Rendu().corps(root)


def test_artefact_de_numerisation_invisible():
    # 2026-12-10, Mélusine : tampons BSB, codes-barres
    assert "Bayer" not in rendu('<p><lb/>Texte.<fw type="digitisation-artefact"><lb/>Bayer Staatsbibliothek</fw></p>')


def test_numero_de_page_invisible():
    assert "17" not in rendu('<p><lb/>Texte.<milestone unit="page" n="17"/></p>')


def test_signature_et_titre_courant_en_diplomatique_seulement():
    h = rendu('<p><lb/>Texte.<fw type="quiremarks"><lb/>A ij</fw></p>')
    assert 'class="fw"' in h and "A ij" in h
    assert ".mode-reg .fw { display: none; }" in CSS


def test_note_manuscrite_ornement_en_diplomatique_seulement():
    # 2026-12-10 : la vue normalisée n'affiche que le texte
    h = rendu('<note type="handwritten"><lb/>Kn. 399.</note><figure/>')
    assert h.count("diplo") == 2
    assert ".mode-reg .diplo { display: none; }" in CSS


def test_note_imprimee_partout():
    assert "diplo" not in rendu('<note><lb/>Note en marge.</note>')


def test_paragraphe_style_en_italique():
    # 2026-12-10, ustc-10933 : MainZone-PStyled (« Signé, sur le repli. »)
    assert 'class="styled"' in rendu('<p rend="styled"><lb/>Signé, ſur le repli.</p>')
    assert ".styled { font-style: italic; }" in CSS


def test_nom_du_projet():
    # 2026-12-10 : projet renommé e-schato ; le logo écrit le nom en deux morceaux (« e- » + « schato »)
    from construire import gabarit
    h = gabarit("Essai", "", "<p>x</p>")
    assert "scato" not in h.replace("schato", "")
    assert h.count('<span class="e">e-</span>schato') == 2


# ---------------------------------------------------------------- recherche (2026-12-10)

def test_phrases_pour_la_recherche():
    from construire import phrases
    root = ET.fromstring(
        f'<TEI xmlns="{TEI}"><text><body><p><seg xml:id="s1"><orig>il ſe fortifie¬<fw type="runningTitle">'
        f'<lb/>HISTOIRE</fw><pb n="2"/><lb/>roit au Roy</orig><reg>il se fortifierait au Roi</reg></seg></p>'
        f'</body></text></TEI>')
    ((sid, reg, orig),) = phrases(root)
    assert sid == "s1" and reg == "il se fortifierait au Roi"
    assert orig == "il ſe fortifieroit au Roy"  # titre courant exclu, césure recollée


def test_plier_graphies_anciennes():
    from construire import plier
    assert plier("ROY") == plier("roy") == "roy"
    assert plier("Vniuerſel") == plier("universel")
    assert plier("Déclaration") == "declaration"
    assert plier("mandẽment") == "mandement"


def test_plier_identique_en_javascript():
    # la recherche se fait dans le navigateur : plier() de recherche.js doit suivre celui de construire.py
    js = (Path(__file__).resolve().parent.parent / "static" / "recherche.js").read_text(encoding="utf-8")
    for paire in ('"ſ": "s"', '"v": "u"', '"j": "i"', '"æ": "ae"', '"œ": "oe"'):
        assert paire in js


def test_page_recherche_et_lien_du_bandeau(tmp_path):
    from construire import construire
    corpus = tmp_path / "tei"
    corpus.mkdir()
    (corpus / "ustc-1.xml").write_text(
        f'<TEI xmlns="{TEI}"><teiHeader><fileDesc><titleStmt><title>Essai</title></titleStmt></fileDesc></teiHeader>'
        f'<text><body><p><seg xml:id="s1"><orig>Roy</orig><reg>Roi</reg></seg></p></body></text></TEI>',
        encoding="utf-8")
    construire({"libelles": corpus}, tmp_path / "site")
    assert (tmp_path / "site" / "recherche.html").exists()
    idx = (tmp_path / "site" / "static" / "recherche-index.js").read_text(encoding="utf-8")
    assert idx.startswith("window.INDEX_RECHERCHE = ") and '"s1","Roi","Roy"' in idx
    assert 'href="recherche.html">Rechercher</a>' in (tmp_path / "site" / "index.html").read_text(encoding="utf-8")


def test_tampon_jamais_affiche():
    # 2026-12-10, Mélusine : tampon « Bayer Staatsbibliothek » = StampZone (guide LADaS), invisible dans les deux vues
    h = rendu('<p><lb/>Texte.<stamp><lb/>Bayer Staatsbibliothek</stamp></p>')
    assert "Bayer" not in h and "cachet" not in h


def test_date_de_publication():
    # 2026-12-10 : date de publication dans le catalogue (première publication ; reprise en infobulle)
    from pathlib import Path as P
    from construire import date_fr, metadonnees
    root = ET.fromstring(f'''<TEI xmlns="{TEI}"><teiHeader><revisionDesc>
<change when="2026-12-01">Génération automatique du TEI</change>
<change when="2026-12-03">Publication dans le corpus e-schato sous l'identifiant eschato-0001</change>
<change when="2026-12-03">Republication dans le corpus e-schato sous l'identifiant eschato-0001</change>
<change when="2026-12-09">Republication dans le corpus e-schato sous l'identifiant eschato-0001</change>
</revisionDesc></teiHeader><text><body/></text></TEI>''')
    m = metadonnees(root, P("eschato-0001.xml"))
    assert (m["publie_le"], m["maj_le"]) == ("2026-12-03", "2026-12-09")
    assert date_fr("2026-12-03") == "3 décembre 2026"


def test_saut_de_page_en_fin_de_segment_apres_lui():
    # 2026-12-10 : « p. 2 » affiché avant « AVEC PRIVILÈGE. » (dernier segment de la page de titre)
    h = rendu('<ab><seg><orig><lb/>AVEC PRIVILEGE.<pb n="2"/><fw type="runningTitle">EXTRAICT</fw></orig>'
              '<reg>AVEC PRIVILÈGE.</reg></seg></ab>')
    assert h.index("PRIVILÈGE") < h.index("pb-norm")
    h = rendu('<p><seg><orig><lb/>Le Roy<pb n="2"/><lb/>veut.</orig><reg>Le Roi veut.</reg></seg></p>')
    assert h.index("pb-norm") < h.index("Le Roi veut")


def test_totaux_du_catalogue():
    from construire import totaux
    assert totaux([{"pages": 8}, {"pages": 1200}]) == "2\u00a0documents · 1\u202f208\u00a0pages"
    assert totaux([{"pages": 1}]) == "1\u00a0document · 1\u00a0page"


def test_document_pre_traite_par_claude_non_controle():
    """2026-12-12 : un livre relu par Claude seul est publié « non contrôlé », même s'il porte quelques
    décisions humaines ; il ne passe à « oui » que quand plus aucun choix de Claude n'y reste."""
    src = (Path(__file__).parents[1] / "construire.py").read_text(encoding="utf-8")
    assert '"relu_claude": any(r.get(XML_ID) == "relecture-claude"' in src
    assert src.index('if m["relu_claude"]') < src.index('if m["norm_relue"]')


def test_manchette_dans_un_paragraphe():
    # 2026-12-28 : une manchette au milieu d'un paragraphe ne doit pas le fermer (<p> dans <p>)
    h = rendu('<p><seg><orig>Le texte</orig></seg><note><p><seg><orig>Matt. 5.</orig></seg></p></note></p>')
    assert "Matt. 5." in h and "note imprimée" not in h and h.count("<p") == 1


def test_liste_un_article_par_ligne():
    # 2026-12-28, Arrest translaté : 26 articles de péage affichés d'un seul tenant
    h = rendu('<list><item><seg xml:id="a"><orig><lb/>Pour charge d\'huile cinq de¬<lb/>niers, &amp; la<lb/>tierce,</orig>'
              '<reg>Pour charge</reg></seg></item><item><seg xml:id="b"><orig><lb/>Pour cent</orig><reg>Pour cent</reg></seg></item></list>')
    assert '<div class="liste"><div class="item">' in h and h.count('<div class="item">') == 2
    assert 'title="Pour charge d&#x27;huile cinq deniers, &amp; la tierce, (' in h  # infobulle : lignes séparées, mot recollé


def test_legende_d_une_image_dans_les_deux_vues():
    # 2026-12-29, médailles de 1572 : « Endroict » et « Reuers » (GraphicZone-Head) sont du texte imprimé
    h = rendu('<figure><head><seg xml:id="s1"><orig><lb/>Reuers</orig><reg>Revers</reg></seg></head></figure>')
    assert '<div class="legende">' in h and "Reuers" in h and "Revers" in h
    assert h.index("legende") < h.index("❦") and h.count("diplo") == 1
    assert "legende" not in rendu("<figure/>")


def test_guillemet_repete_en_tete_de_ligne():
    # 2026-12-29, bsb10177424 : « „ » en tête de chaque ligne d'une citation, y compris au milieu d'un mot coupé
    from construire import recoller
    assert recoller("„ ſert à Dieu fidel¬ „ lement & de „ cœur") == "ſert à Dieu fidellement & de cœur"
    assert recoller("fortifie¬ roit") == "fortifieroit"
    assert recoller("ſi eſt- ce que le vingt- „ deux") == "ſi eſt-ce que le vingt-deux"  # trait d'union gardé (2026-12-29)


def test_citation_detachee_et_date():
    # 2026-12-29 : <quote> (MainZone-PQuoted) et <dateline> n'étaient pas des blocs, leur texte se collait au suivant
    h = rendu('<p><seg xml:id="a"><orig>dit le Poëte</orig><reg>dit le Poète</reg></seg></p>'
              '<quote><seg xml:id="b"><orig>Μὴ μνησικακεῖν</orig><reg>Μὴ μνησικακεῖν</reg></seg></quote>'
              '<dateline><seg xml:id="c"><orig>A Paris</orig><reg>À Paris</reg></seg></dateline>')
    assert '<blockquote class="citation">' in h and '<p class="date">' in h


def test_lettre_superieure_et_appel_de_note():
    # 2026-12-29, Les douze reigles : « croix^b » s'affichait avec son accent circonflexe
    h = rendu('<p><seg xml:id="a"><orig>ſa Ma^té porte la croix^b. Car^1</orig><reg>sa Majesté porte la croix^b. Car^1</reg></seg></p>')
    assert "Ma<sup>té</sup> porte la croix<sup>b</sup>. Car<sup>1</sup>" in h and "Majesté porte la croix<sup>b</sup>." in h


def test_pages_absentes_signalees_dans_les_deux_vues():
    # 2026-12-29, demande de l'utilisateur : <gap> pour les pages manquantes de l'exemplaire numérisé
    h = rendu('<p><seg xml:id="a"><orig>au duc de<gap reason="missing" unit="page" quantity="2"/><pb n="24"/>Guiſe</orig>'
              '<reg>au duc de Guise</reg></seg></p><gap reason="missing" unit="page" quantity="1"/>'
              '<gap reason="cropped" unit="line" quantity="5" cert="low"/><gap reason="missing" unit="page"/>')
    assert h.count("[2 pages manquantes]") == 2 and "manque pb-orig" in h and "manque pb-norm" in h  # une par vue
    assert "[1 page manquante]" in h and "[environ 5 lignes manquantes]" in h and "[pages manquantes]" in h
    assert "manquante" not in rendu('<p>mot<gap reason="illegible"/></p>')


def test_tampon_entre_deux_blocs_invisible():
    # 2026-12-29 : schéma tei_all, <stamp> au niveau des blocs est rangé dans une <note type="stamp">
    assert "note" not in rendu('<p>Texte</p><note type="stamp"><stamp>BIBLIOTHECA</stamp></note>')


def test_mot_coupe_sans_tiret_recolle_dans_la_recherche():
    # 2026-12-29 : <lb break="no"/> = mot coupé en fin de ligne sans tiret imprimé
    from construire import texte_de
    seg = ET.fromstring(f'<orig xmlns="{TEI}">ſem<lb break="no"/>blable à<lb/>luy</orig>')
    assert texte_de(seg) == "ſemblable à luy"


def test_entete_depuis_2026_12_29():
    """La numérisation a son propre <bibl>, dans l'exemplaire ; les fichiers publiés avant gardent l'ancienne forme."""
    neuf = """<bibl type="edition"><title>T</title><date when="1589">1589</date><idno type="USTC">12</idno>
<ref target="https://www.ustc.ac.uk/editions/12">USTC</ref></bibl><msDesc><additional><surrogates><bibl xml:id="numerisation">
<distributor>Internet Archive</distributor><ref target="https://archive.org/details/x">IA</ref></bibl></surrogates></additional></msDesc>"""
    ancien = """<bibl><title>T</title><date when="1589">1589</date><idno type="USTC">12</idno><distributor>Internet Archive</distributor>
<ref target="https://archive.org/details/x">Numérisation utilisée</ref></bibl>"""
    for source in (neuf, ancien):
        m = construire.metadonnees(ET.fromstring(
            f'<TEI xmlns="{TEI}"><teiHeader><fileDesc><sourceDesc>{source}</sourceDesc></fileDesc></teiHeader><text><body/></text></TEI>'), Path("ustc-12.xml"))
        assert (m["titre"], m["annee"], m["ustc"], m["source"], m["numerisation"]) == ("T", "1589", "12", "Internet Archive", "https://archive.org/details/x")
