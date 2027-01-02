"""Tests du rendu HTML : un test par demande sur ce qui s'affiche dans chaque vue.

Lancer :  ../chaine/.venv/bin/python -m pytest -q tests
La vue normalisée masque ce qui porte la classe « diplo », « fw » ou « pb-orig » (cf. static/style.css)."""
import sys
from pathlib import Path

from lxml import etree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import re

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
    # 2026-12-30 : « e-Schato: Eschatologie dans les textes du XVIe siècle » ; le logo écrit le nom en deux morceaux
    from construire import gabarit
    h = gabarit("Essai", "", "<p>x</p>")
    assert h.count('<span class="e">e-</span>Schato') == 2
    assert "présence de l'Apocalypse" not in h and "e-schato</" not in h
    assert "</span>: Eschatologie dans les textes du XVIe siècle" in h


# ---------------------------------------------------------------- recherche (2026-12-10)

def test_phrases_pour_la_recherche():
    from construire import phrases
    root = ET.fromstring(
        f'<TEI xmlns="{TEI}"><text><body><pb n="1"/><p><seg xml:id="s1"><orig>il ſe fortifie¬<fw type="runningTitle">'
        f'<lb/>HISTOIRE</fw><pb n="2"/><lb/>roit au Roy</orig><reg>il se fortifierait au Roi</reg></seg></p>'
        f'<p><seg xml:id="s2"><orig><pb n="3"/>Dieu</orig><reg>Dieu</reg></seg><pb n="4" type="duplicate"/>'
        f'<seg xml:id="s3"><orig>fin</orig><reg>fin</reg></seg></p></body></text></TEI>')
    s1, s2, s3 = phrases(root)
    # titre courant exclu, césure recollée ; la page est celle du premier mot
    assert s1 == ("s1", "1", "il se fortifierait au Roi", "il ſe fortifieroit au Roy")
    assert s2[1] == "3" and s3[1] == "3"  # la page photographiée deux fois ne compte pas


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
    """2026-12-12 : un livre corrigé par les outils seuls est publié « non contrôlé », même si une personne y a tranché
    quelques phrases (respStmt) ; il ne passe à « oui » que si elle a relu toute la normalisation (normalization/@resp)."""
    def controle(norme="", status=""):
        r = '<respStmt xml:id="relecture-norm"><resp/><name/></respStmt>'
        c = (f'<encodingDesc><editorialDecl><correction status="{status or "low"}"><p/></correction>'
             f'<normalization{f' resp="#{norme}"' if norme else ""}><p/></normalization></editorialDecl></encodingDesc>')
        return construire.metadonnees(ET.fromstring(f'<TEI xmlns="{TEI}"><teiHeader><fileDesc><titleStmt><title>T</title>{r}</titleStmt></fileDesc>{c}'
                                                    '</teiHeader><text><body/></text></TEI>'), Path("x.xml"))["controle"]
    assert controle() == controle(status="medium") == controle("relecture-norm", status="medium") == "non"
    assert controle(status="high") == "en partie" and controle("relecture-norm", status="high") == "oui"


def test_manchette_dans_un_paragraphe():
    # 2026-12-28 : une manchette au milieu d'un paragraphe ne doit pas le fermer (<p> dans <p>)
    h = rendu('<p><seg><orig>Le texte</orig></seg><note><p><seg><orig>Matt. 5.</orig></seg></p></note></p>')
    assert "Matt. 5." in h and "note imprimée" not in h and h.count("<p") == 1


def test_une_note_marginale_ne_coupe_pas_le_texte():
    # 2026-12-31 : « [note : », la note et « ] » prenaient chacun une ligne, et cinq lignes de blanc pour un simple « VII. »
    h = rendu('<div><p>Un.</p><note><p><seg><orig>VII.</orig><reg>VII.</reg></seg></p></note><p>Deux.</p></div>')
    assert '<span class="note" title="Note"><span class="note-lab">[note :</span>' in h and "longue" not in h
    longue = rendu(f'<note><p><seg><orig>{"mot " * 50}</orig><reg>{"mot " * 50}</reg></seg></p></note>')
    assert 'class="note longue"' in longue
    css = (Path(construire.__file__).parent / "static" / "style.css").read_text(encoding="utf-8")
    regle = css.split(".edition .note {")[1].split("}")[0]
    assert "float: right" in regle and "clear: right" in regle
    assert "clip-path" in css.split(".note-lab {")[1].split("}")[0]  # hors de l'écran, mais copié et lu à voix haute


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


def test_notice_et_controle():
    """La notice détaillée de l'en-tête, et l'état du contrôle en trois degrés."""
    def lire(status, resp):
        return construire.metadonnees(ET.fromstring(f'''<TEI xmlns="{TEI}"><teiHeader><fileDesc><titleStmt><title>T</title>
<author><persName>Ronsard</persName> (1524-1585)</author></titleStmt>
<sourceDesc><bibl type="edition"><title>T</title><publisher>Buon.</publisher><pubPlace cert="low">Paris</pubPlace><date when="1563">1563</date>
<idno type="OCLC">5</idno></bibl><msDesc><msIdentifier><settlement>Chicago</settlement><repository>Newberry</repository></msIdentifier></msDesc>
<listBibl type="reproductions"><head>Autres</head><bibl cert="medium"><ref target="https://gallica.bnf.fr/x">Gallica</ref></bibl></listBibl></sourceDesc>
</fileDesc><encodingDesc><editorialDecl><correction status="{status}"><p/></correction><normalization{resp}><p/></normalization></editorialDecl></encodingDesc></teiHeader>
<text><body><pb n="1"/><pb n="1" type="duplicate"/></body></text></TEI>'''), Path("x.xml"))
    m = lire("high", ' resp="#relecture-norm"')
    assert (m["auteurs"], m["lieu"], m["exemplaire"], m["pages"], m["controle"]) == (["Ronsard (1524-1585)"], "Paris ?", "Chicago, Newberry", 1, "oui")
    assert lire("high", "")["controle"] == "en partie"
    assert lire("medium", "")["controle"] == "non"
    h = construire.notice(m)
    assert "Paris ?, Buon, 1563" in h and 'href="https://gallica.bnf.fr/x"' in h and "(à vérifier)" in h


def test_page_en_double_montree_une_fois():
    r = construire.Rendu()
    r.corps(ET.fromstring(f'<TEI xmlns="{TEI}"><text><body><p>a<pb n="1"/>b<pb n="1" type="duplicate"/>c</p></body></text></TEI>'))
    assert [p["n"] for p in r.pages] == ["1"]


def test_un_seul_corpus(tmp_path):
    """Demande de Lorenzo, 2026-12-30 : libelles et sermons ne sont plus distingués. Un seul corpus au menu et à l'accueil, et les adresses déjà en ligne
    (libelles/…, sermons/…) y mènent ; aucun lien de l'accueil ne mène à une page absente."""
    import re
    from test_accueil_et_referencement import TEI as EXEMPLE
    (tmp_path / "tei").mkdir()
    (tmp_path / "tei" / "ustc-12.xml").write_text(EXEMPLE, encoding="utf-8")
    s = tmp_path / "site"
    construire.construire([tmp_path / "tei"], s)
    accueil = (s / "index.html").read_text(encoding="utf-8")
    menu, corps = accueil.split("<nav>")[1].split("</nav>")
    assert re.findall(r'href="([^"]+)"[^>]*>([^<]+)</a>', menu)[:2] == [("corpus/index.html", "Corpus"), ("recherche.html", "Rechercher")]
    assert "Libelles" not in menu and "Sermons" not in accueil and 'href="corpus/index.html"' in corps
    page = (s / "corpus" / "index.html").read_text(encoding="utf-8")
    assert '<a href="../corpus/index.html" aria-current="true">' in page and page.count("aria-current") == 1
    for lien in re.findall(r'href="(?!https?:)([^"?#]+)', accueil):
        assert (s / lien).exists(), lien
    for ancien, nouveau in (("libelles/ustc-12.html", "corpus/ustc-12.html"), ("libelles/index.html", "corpus/index.html"), ("sermons/index.html", "corpus/index.html")):
        assert f'location.replace("../{nouveau}" + location.search + location.hash)' in (s / ancien).read_text(encoding="utf-8")
    plan = (s / "sitemap.xml").read_text(encoding="utf-8")
    assert "corpus/ustc-12.html" in plan and "libelles" not in plan
    assert accueil.index('class="moities"') < accueil.index('class="accroche"') < accueil.index('class="corpus"') < accueil.index("presentation")


def test_pas_de_site_vide(tmp_path):
    """Un dépôt de textes introuvable ou vide n'efface pas le site déjà construit."""
    import pytest
    (tmp_path / "s").mkdir()
    (tmp_path / "s" / "index.html").write_text("ancien", encoding="utf-8")
    with pytest.raises(SystemExit):
        construire.construire([tmp_path / "rien"], tmp_path / "s")
    assert (tmp_path / "s" / "index.html").read_text(encoding="utf-8") == "ancien"


def test_tableau_du_corpus(tmp_path):
    """Langue et lieu ont leur colonne ; la date est courte (JJ.MM.AAAA) et se trie dans l'ordre du calendrier."""
    m = {k: "" for k in ("id", "ustc", "lieu", "imprimeur", "maj_le")} | {"titre": "T", "annee": "1563", "auteurs": [], "langues": ["français", "latin"], "pages": 12, "controle": "non",
                                                                        "publie_le": "2026-12-03", "lieu": "Lyon"}
    h = construire.page_catalogue([m])
    tete = re.findall(r"<th [^>]*>([^<]+)</th>", h)
    assert tete == ["Année", "Titre", "Lieu", "Langue", "USTC", "Pages", "Contrôlé", "Publié le"]
    assert '<td>Lyon</td><td>français, latin</td>' in h and 'data-val="2026-12-03">03.12.2026</td>' in h and '<tr data-pages="12">' in h


def test_dialogue_celui_qui_parle_n_est_pas_un_titre():
    """Églogue de Valancier, 2027-01-01 : « TENOT. » et « PEROT. » comptaient pour 29 des 35 sections du plan."""
    corps = (f'<div>{seg(1, "INTERLOCUTEURS, TENOT ET PEROT.", "head")}<sp>{seg(2, "TENOT.", "speaker")}<lg>{seg(3, "Le beau soleil", "l")}</lg></sp>'
             f'<sp>{seg(4, "PEROT.", "speaker")}<lg>{seg(5, "Ha, mon Tenot", "l")}</lg></sp></div><div>{seg(6, "ODE", "head")}{seg(7, "Muses,")}</div>')
    assert plan(corps) == [("s1", "INTERLOCUTEURS, TENOT ET PEROT."), ("s6", "ODE")]
    h = rendu(corps)
    assert h.count('<div class="replique"><p class="locuteur">') == 2 and h.count("<h2") == 2


# --- résumé et plan au-dessus du texte (demande du 2026-12-30)
def seg(i, reg, balise="p"):
    return f'<{balise}><seg xml:id="s{i}"><orig>x</orig><reg>{reg}</reg></seg></{balise}>'


def plan(body: str):
    return construire.plan_du_texte(ET.fromstring(f'<TEI xmlns="{TEI}"><text><body>{body}</body></text></TEI>'))


def test_plan_titres_de_section():
    assert plan(f'<div type="titlePage">{seg(0, "ÉDIT", "head")}</div><div>{seg(1, "ÉDIT DU ROI.", "head")}{seg(2, "Henri, par la grâce de Dieu.")}</div>'
                f'<div>{seg(3, "EXTRAIT.", "head")}{seg(4, "Texte.")}</div>') == [("s1", "ÉDIT DU ROI."), ("s3", "EXTRAIT.")]


def test_plan_numero_d_article_suivi_de_ses_premiers_mots():
    # Édit de 1576 : soixante-trois titres « I. », « II. »… ne diraient rien
    corps = f'<div>{seg(1, "I.", "head")}{seg(2, "Premièrement, que la mémoire")}{seg(3, "de toutes choses.")}</div>'
    assert plan(corps) == [("s1", "I. Premièrement, que la mémoire")]


def test_plan_sans_les_titres_repetes():
    """Articles répondus par le roi, 2027-01-02 : 17 « Réponse » sur 18 sections."""
    corps = f'<div>{seg(1, "AU ROI.", "head")}{seg(2, "Sire,")}</div>' + "".join(
        f'<div>{seg(10 * k, t, "head")}{seg(10 * k + 1, f"Permis {k}.")}</div>' for k, t in enumerate(("Réponse.", "RÉPONSE.", "Réponse", "Autre lettre.", "Autre lettre."), 1))
    assert [t for _, t in plan(corps)] == ["AU ROI.", "Autre lettre.", "Autre lettre."]
    numeros = "".join(f'<div>{seg(10 * k, n, "head")}{seg(10 * k + 1, f"Que {n} soit gardé.")}</div>' for k, n in enumerate(("I.", "II.", "III.", "IIII."), 1))
    assert len(plan(numeros)) == 4


def test_plan_titres_qui_se_suivent_reunis():
    # Douze abus (1573) : « Du sage… » et « I. » sont deux lignes d'un même titre ; une manchette entre eux ne les sépare pas
    corps = f'<div>{seg(1, "DU SAGE.", "head")}<note>{seg(9, "Matth.")}</note></div><div>{seg(2, "I.", "head")}{seg(3, "Premièrement,")}</div>'
    assert plan(corps) == [("s1", "DU SAGE. I.")]


def test_resume_et_plan_dans_la_notice():
    """2026-12-30 : résumé puis plan, à la suite d'Exemplaire, Autres reproductions et Répertoires."""
    m = {"resume": "Édit <du> roi."}
    h = construire.resume(m)
    assert h == "Édit &lt;du&gt; roi."  # 2026-12-31 : plus de mention « Résumé automatique, non relu »
    assert construire.resume({"resume": "dit : « deux Religions »."}) == "dit\u00a0: «\u00a0deux Religions\u00a0»."
    assert construire.resume({"resume": ""}) == ""
    p = construire.plan_replie([("s1", "I. Un"), ("s2", "II. Deux")])
    assert 'href="#s2"' in p and "2 sections" in p  # « 65 titres » : on pensait au titre du livre
    assert construire.plan_replie([("s1", "Un seul titre")]) == ""
    assert construire.plan_replie([("s1", "ÉDIT DU ROI"), ("s2", "¶ EXTRAIT DU Privilège.")]) == ""  # le privilège ne fait pas un plan
    n = {**m, "auteurs": [], "langues": ["français"], "lieu": "", "imprimeur": "", "date": "", "etendue": "8 p.", "ustc": "", "oclc": "",
         "exemplaire": "Paris, BnF", "reproductions": [{"texte": "Gallica", "url": "", "sur": True}], "repertoires": [{"texte": "Répertoire", "url": "", "sur": True}]}
    rubriques = re.findall(r"<dt>(.*?)</dt>", construire.notice(n, [("s1", "I. Un"), ("s2", "II. Deux")]))
    assert rubriques[-5:] == ["Exemplaire", "Autres reproductions", "Répertoires", "Résumé", "Plan"]
    assert "Résumé" not in construire.notice({**n, "resume": ""}) and "Plan" not in construire.notice(n)


def test_notice_a_droite_du_texte():
    """2026-12-30 : notice ouverte dans la marge de droite, fac-similé dessous ; elle ne repousse pas le texte. La barre d'outils reste collée
    en haut pendant la lecture : elle doit être dans le même bloc que le texte."""
    m = {"id": "x", "titre": "T", "annee": "1573", "ustc": "", "oclc": "", "numerisation": "", "source": "", "publie_le": "", "maj_le": "", "controle": "non",
         "auteurs": [], "langues": ["français"], "lieu": "", "imprimeur": "", "date": "", "etendue": "8 p.", "exemplaire": "", "reproductions": [],
         "repertoires": [], "resume": ""}
    page = ET.HTML(construire.page_texte("corpus", m, "<p>texte</p>", []))
    section = page.find(".//section")
    assert [e.get("class") for e in section if e.get("class")] == ["tete", "notice", "corps", "facsimile"]
    corps = section.find("div[@class='corps']")
    assert [e.get("class").split()[0] for e in corps] == ["outils", "edition"]
    assert "min-content, .00001fr" in CSS  # sans « min-content », le fac-similé recouvre le bas de la notice


def test_ascenseur_visible():
    """2026-12-30 : macOS cache l'ascenseur ; on ne voyait pas que la liste du plan se fait défiler. Vaut pour toute liste qui défile."""
    listes = re.findall(r"^([^{}\n]+?) \{[^}]*overflow(?:-[xy])?: auto", CSS, re.M)
    assert len(listes) >= 3
    barre = re.search(r":is\((.*?)\)::-webkit-scrollbar-thumb", CSS)[1].split(", ")
    assert set(listes) <= set(barre)


def test_date_et_auteur_absents_de_la_page_de_titre():
    """2027-01-01 : entre crochets partout où le site les montre ; les données (tri, filtres, moteurs) gardent la forme nue."""
    import crochets
    import referencement
    auteur = lambda nom: f"<author><persName>{nom}</persName></author>"  # noqa: E731
    sup = '<supplied reason="absent-page-de-titre">{}</supplied>'.format
    m = construire.metadonnees(ET.fromstring(f'''<TEI xmlns="{TEI}"><teiHeader><fileDesc><titleStmt><title>T</title>{auteur("Touchard, Jean")}{auteur("Bodin, Jean (1530-1596)")}</titleStmt>
<sourceDesc><bibl type="edition">{auteur(sup("Touchard, Jean"))}{auteur("Bodin, Jean (1530-1596)")}<title>T</title><pubPlace>Paris</pubPlace><date when="1589">{sup("1589")}</date></bibl></sourceDesc>
</fileDesc></teiHeader><text><body/></text></TEI>'''), Path("x.xml"))
    assert (m["annee"], m["auteurs"]) == ("1589", ["Touchard, Jean", "Bodin, Jean (1530-1596)"])
    assert (crochets.annee(m), crochets.auteurs(m), m["date"]) == ("[1589]", ["[Touchard, Jean]", "Bodin, Jean (1530-1596)"], "[1589]")
    for page in (construire.page_catalogue([m]), construire.notice(m), construire.page_texte("corpus", m, "", [])):
        assert "[Touchard, Jean]" in page and "[1589]" in page and "[Bodin" not in page
    assert 'data-val="1589">[1589]</td>' in construire.page_catalogue([m])  # le tri lit l'année nue
    assert "([Touchard, Jean]; Bodin, Jean). Paris, [1589]" in referencement.description_texte(m)
    assert referencement.texte("corpus", m)["author"][0]["name"] == "Touchard, Jean"
    sans = {**m, "annee": "", "annee_restituee": False}
    assert crochets.annee(sans) == ""


def test_filtre_par_annee_avec_crochets():
    js = (Path(construire.__file__).parent / "static" / "recherche.js").read_text(encoding="utf-8")
    assert r'+l.annee.replace(/\D/g, "")' in js


def test_gravure_au_milieu_d_une_phrase():
    """Histoire au vrai du meurtre, 2027-01-02 : la légende se lit devant la phrase dans la vue normalisée, à sa place dans l'autre."""
    h = rendu('<p><seg xml:id="d_s1"><orig><lb/>priſonnier, &amp;<pb n="59"/><figure><head><seg xml:id="d_s2"><orig>REPRESENTATION</orig><reg>REPRÉSENTATION</reg></seg></head></figure>'
              '<pb n="60"/><lb/>que ſ\'il</orig><reg>prisonnier, et que s\'il</reg></seg></p>')
    debut, phrase = h.split('<span class="seg" id="d_s1">')
    assert 'class="legende pb-norm"' in debut and "REPRÉSENTATION" in debut and 'class="legende"' in phrase
    assert h.count('id="d_s2"') == 1 and "prisonnier, et que s&#x27;il</span>" in phrase


def test_lieu_absent_de_la_page_de_titre():
    """Édit de 1563, 2027-01-02 : [Orléans], demandé par Lorenzo."""
    m = construire.metadonnees(ET.fromstring(f'''<TEI xmlns="{TEI}"><teiHeader><fileDesc><titleStmt><title>T</title></titleStmt><sourceDesc><bibl type="edition"><title>T</title>
<pubPlace><supplied reason="absent-page-de-titre">Orléans</supplied></pubPlace><publisher>Par Eloy Gibier</publisher><date when="1563">1563</date><idno type="USTC">2868</idno></bibl></sourceDesc></fileDesc></teiHeader><text><body/></text></TEI>'''), Path("x.xml"))
    assert m["lieu"] == "[Orléans]" and "[Orléans], Par Eloy Gibier, 1563" in construire.notice(m)
    assert '<td data-val="Orléans">[Orléans]</td>' in construire.page_catalogue([m])  # trié à O, pas avant A
