"""Page d'accueil, balises pour les moteurs de recherche, page Explorer, mots proches (demandes du 2026-12-30)."""
import html
import json
import re
import sys
from pathlib import Path

import pytest
from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import construire  # noqa: E402
import referencement  # noqa: E402
import voisins  # noqa: E402

TEI = """<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader><fileDesc><titleStmt><title>Discours &amp; auis</title><author>Languet, Hubert (1518-1581)</author></titleStmt>
<publicationStmt><idno type="e-schato">ustc-12</idno></publicationStmt><sourceDesc><bibl type="edition"><title>Discours &amp; auis</title><pubPlace>Paris</pubPlace>
<publisher>L. Rabier.</publisher><date when="1589">1589</date><idno type="USTC">12</idno></bibl></sourceDesc></fileDesc>
<revisionDesc><change when="2026-12-30">Publication dans le corpus e-Schato</change></revisionDesc></teiHeader><text><body><pb n="3"/><div>
<p><seg xml:id="s1"><orig>Le Seigneur dit au <ref type="bible" cRef="Mt 24">24. chap. de S. Matth.</ref> qu'il viendra.</orig><reg>Le Seigneur dit au 24. chap. de S. Matth. qu'il viendra.</reg></seg></p>
<note><p><seg xml:id="s2"><orig><ref type="bible" cRef="Rm 13">Rom. 13.</ref></orig><reg>Rom. 13.</reg></seg></p></note><note><p><seg xml:id="s3"><orig>Le Conte Mare.</orig><reg>Le Comte Mare.</reg></seg></p></note>
</div></body></text></TEI>"""


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    d = tmp_path_factory.mktemp("site")
    (d / "tei").mkdir()
    (d / "tei" / "ustc-12.xml").write_text(TEI, encoding="utf-8")
    construire.construire([d / "tei"], d / "s")
    return d / "s"


def lire(site, page):
    return (site / page).read_text(encoding="utf-8")


def donnees(page):
    return json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1))


def test_texte_de_presentation_tel_quel(site):
    a = html.unescape(lire(site, "index.html"))
    for bout in ("Que signifie «eschatologie» pour les hommes et les femmes du XVIe siècle? Le mot est aujourd'hui",
                 "la figure de l'Antéchrist: le projet relève ce vocabulaire et ces références, observe sous quelle plume",
                 "libelles puis sermons, au moyen d'une chaîne de traitement ouverte et reproductible."):
        assert bout in a
    assert "à compléter" not in a


def test_github_et_institutions(site):
    a = lire(site, "index.html")
    assert a.count('href="https://github.com/e-schato"') == 3 and "<svg" in a  # menu, bouton, pied de page
    assert 'src="static/logos/unige.png"' in a and (site / "static/logos/unige.png").exists()
    assert '<img src="static/logos/sns.png" alt="Scuola Normale Superiore">' in a and (site / "static/logos/sns.png").exists()
    assert re.search(r'sns\.png"\] \{[^}]*background: #', lire(site, "static/style.css"))  # logo blanc : invisible sans fond
    assert 'href="https://github.com/e-schato"' in lire(site, "corpus/ustc-12.html")


def test_donnees_structurees(site):
    g = donnees(lire(site, "index.html"))["@graph"]
    assert [x["@type"] for x in g] == ["ResearchProject", "WebSite", "Dataset", "Dataset", "Dataset"]
    for d in g[2:]:  # ce que Google Dataset Search demande : nom, description d'au moins 50 signes, licence, auteurs
        assert d["name"] and 50 <= len(d["description"]) <= 5000 and d["license"] and len(d["creator"]) == 2
        assert d["url"].startswith("https://github.com/e-schato/") and d["distribution"][0]["contentUrl"].endswith("main.zip")
    assert g[2]["temporalCoverage"] == "1589/1589"
    t = donnees(lire(site, "corpus/ustc-12.html"))
    assert (t["name"], t["identifier"], t["author"][0]["@type"]) == ("Discours & auis", "USTC 12", "Person")


def test_plan_du_site_et_adresses(site):
    urls = re.findall("<loc>(.*?)</loc>", lire(site, "sitemap.xml"))
    pages = {str(p.relative_to(site)) for p in site.rglob("*.html")} - {"bible.html", "relecture/index.html"}  # ancienne adresse ; page provisoire
    pages = {p for p in pages if not p.startswith(("libelles/", "sermons/"))}  # anciennes adresses
    assert {u.removeprefix(referencement.SITE) for u in urls} == {p.removesuffix("index.html") for p in pages}
    for p in pages:
        assert f'<link rel="canonical" href="{referencement.SITE}{p.removesuffix("index.html")}">' in lire(site, p)
        assert lire(site, p).count('<meta name="description"') == 1
    etree.fromstring(lire(site, "sitemap.xml").encode())
    assert "Sitemap: https://e-schato.github.io/sitemap.xml" in lire(site, "robots.txt")
    assert 'content="Discours &amp; auis (Languet, Hubert). Paris, L. Rabier, 1589.' in lire(site, "corpus/ustc-12.html")


@pytest.mark.skipif(not (construire.ICI / "relecture").is_dir(), reason="page provisoire retirée")
def test_page_provisoire_ni_au_menu_ni_au_plan(site):
    page = lire(site, "relecture/index.html")
    assert '<meta name="robots" content="noindex,nofollow">' in page
    autres = [p for p in site.rglob("*") if p.is_file() and p.suffix in (".html", ".xml", ".txt", ".js") and p.parent.name != "relecture"]
    assert not [p for p in autres if "relecture/" in p.read_text(encoding="utf-8")]
    d = json.loads(re.search(r'<script id="d" type="application/json">(.*?)</script>', page, re.S).group(1))
    assert all(x["img"].startswith("https://") for x in d["ustc"]) and "@" not in json.dumps(d) and "travail/" not in page
    # 2026-12-31 : les réponses déjà données vivent dans le navigateur, sous cette clé et ces identifiants ; une question a son identifiant et de quoi répondre
    assert 'CLE="e-schato-relecture"' in page
    q = d["questions"]
    assert len({x["id"] for x in q}) == len(q) and all(len(x["o"]) > 1 and x["g"] in {p[0] for p in d["parties"]} for x in q)
    # 2027-01-02 : « 0 sur 189 » ne bougeait jamais. Ce qui est déjà reçu ne se compte plus ; la page n'en donne que les identifiants, et le fichier de réponse garde tout
    la = {k: {x["g" if k == "figures" else "id"] for x in d[k]} for k in ("ustc", "cas", "themes", "figures", "questions")}
    assert set(d["recu"]) == set(la) and all(isinstance(i, str) and i in la[k] for k, v in d["recu"].items() for i in v)
    assert all(f"of TOUT.{k}" in page for k in ("ustc", "cas", "themes", "questions")) and "groupes(TOUT.figures)" in page


def test_code_de_google(monkeypatch):
    assert ("google-site-verification" in referencement.tete("T", "index.html")) == bool(referencement.GOOGLE)
    monkeypatch.setattr(referencement, "GOOGLE", "abc")
    assert '<meta name="google-site-verification" content="abc">' in referencement.tete("T", "index.html")
    assert "google-site" not in referencement.tete("T", "methode.html")


def test_page_explorer(site):
    b = lire(site, "explorer.html")
    assert "2\u00a0références à la Bible avec leur chapitre, dans 1\u00a0texte sur 1." in b
    assert 'id="Mt-24"' in b and 'id="Rm-13"' in b and "Conte" not in b
    assert 'href="corpus/ustc-12.html#s1"' in b and 'href="corpus/ustc-12.html#s2"' in b
    assert 'data-ou="marge"' in b and 'data-ou="texte"' in b and "p. 3" in b
    assert "<mark>24. chap. de S. Matth.</mark>" in b
    # un onglet par Testament, la liste des livres à gauche : chaque lien mène à un bloc de la page (2026-12-30)
    assert 'href="#nouveau-testament"' in b and 'data-defaut="Mt"' in b
    assert all(f'id="{x}"' in b for x in re.findall(r'href="#([^"]+)"', b))
    assert "onglets.js" in b and (site / "static/onglets.js").exists()
    # deux lignes d'onglets, chacune avec son nom ; plus de mention « à l'essai » (2026-12-30)
    noms = re.findall(r'<span class="groupe" role="presentation"><i lang="la">([^<]+)</i> <small>([^<]+)</small></span><div class="rangee" role="presentation">(.*?)</div>', b)
    assert [x[:2] for x in noms] == [("Index fontium", "la Bible"), ("Index analyticus", "la fin des temps")]  # noms latins, et leur sens en français
    assert noms[0][2].endswith(">Figures bibliques</a>") and re.findall(r">([^<]+)</a>", noms[1][2]) == ["Lexique", "Évolution", "Par texte", "Fin de tous, fin de chacun"]
    assert "essai" not in html.unescape(b).split("<main>")[1].lower()
    # chaque onglet dit ce qu'il montre et comment, en tête, dans un encart
    for i in ("figures", "lexique", "temps", "textes", "dimensions"):
        assert re.search(rf'id="{i}" aria-labelledby="onglet-{i}">\s*<p class="encart">', b), i


def test_bible_est_dans_explorer(site):
    """Demande du 2026-12-30 : une seule rubrique au menu ; l'adresse déjà en ligne mène à la nouvelle page, sans être au plan du site."""
    menu = lire(site, "index.html").split("</header>")[0]
    assert 'href="explorer.html">Explorer</a>' in menu and "bible" not in menu.lower()
    b = lire(site, "bible.html")
    assert 'location.replace("explorer.html" + location.search + location.hash)' in b and 'url=explorer.html"' in b
    assert "bible.html" not in lire(site, "sitemap.xml")


def test_groupes_d_onglets():
    import onglets
    h = onglets.onglets([(("Un", "un"), [("a", "A", "x")], "<p>avant</p>", ""), (("Deux", "deux"), [("b", "B", "y")], "", "<p>après</p>")])
    assert h.count('class="groupe-onglets"') == 2 and h.index("avant") < h.index('id="a"') < h.index('id="b"') < h.index("après")
    assert '<i lang="la">Deux</i> <small>deux</small></span>' in h


def test_accueil_en_trois_parties(site):
    a = lire(site, "index.html")
    assert a.index('class="accroche"') < a.index('class="corpus"') < a.index('class="presentation"') < a.index('class="deux-colonnes"')
    assert '<a href="https://www.sns.it/it/persona/lorenzo-comensoli-antonini">Lorenzo Comensoli Antonini</a>' in a


def test_mots_proches(monkeypatch):
    monkeypatch.setattr(voisins, "OUTILS", 3)
    # deux mots employés dans les mêmes phrases sont proches ; un mot rare, un nombre romain ou un mot-outil n'ont pas de voisins
    t = [["la peste et la famine tuent le peuple du pays", "le roi signe la lettre de son conseil", f"la grande {a} tue tout le peuple du pays",
          f"le roi {b} une lettre de son conseil xxiiii"] for a in ("peste", "famine") for b in ("signe", "donne")] * 8
    v = voisins.calculer(t)
    assert "famine" in dict(v.get("peste", [])) and v == voisins.calculer(t)
    assert "xxiiii" not in v and "comete" not in v
    assert voisins.calculer([["deux mots"]]) == {}


def test_index_des_mots_proches(tmp_path):
    import index_recherche
    index_recherche.ecrire(tmp_path, [{"corpus": "l", "id": "x", "titre": "T", "annee": "1589", "phrases": [("s1", "1", "le fléau et l'ire", "le fleau & l'ire")]}],
                           {"fleau": [("ire", .5)]})
    assert '"fleau ire"' in (tmp_path / "v-f-l.js").read_text(encoding="utf-8")
    assert 'voisins:"f-l"' in (tmp_path / "livres.js").read_text(encoding="utf-8")
