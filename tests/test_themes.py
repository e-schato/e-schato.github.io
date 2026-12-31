"""Page Explorer, lexique et figures (2026-12-30) : ce que les listes prennent et ce qu'elles laissent ; phrases tirées des textes."""
import pytest

import construire
import themes


def cles(phrase):
    return [x["cle"] for x in themes.relever([("s1", "3", phrase, phrase)])[0]]


@pytest.mark.parametrize("phrase, attendu", [
    ("Aux derniers temps aucuns se révolteront de la foi.", ["derniers-temps"]),
    ("ces misères présentes nous menacent d'une brève fin du monde?", ["fin-du-monde"]),
    ("Je vous prie de me donner témoignage au jour du Jugement dernier,", ["jugement-dernier"]),
    ("disent que le Pape est le vrai Antéchrist", ["antechrist"]),
    ("De ce superbe Aman, l'orage et la tempête,", ["Aman"]),
    ("combien profita la présence de Loth aux habitants de Sodome,", ["Sodome et Gomorrhe", "Loth"]),
    ("de tout temps par les hommes, mêmes en ces derniers jours,", ["derniers-temps"]),
    ("sous la main de Dieu, le vrai soutien,", ["ire"]),  # laissé de côté d'abord ; pris le 2026-12-31, choix de Lorenzo
    ("tu ressusciteras au dernier jour, et la famine cessera", ["fleaux", "jugement-dernier"]),
    # laissés de côté
    ("la résurrection de la chair, et le royaume des cieux", []),  # retirés le 2026-12-31, choix de Lorenzo
    ("si est-ce que le sieur d'Aumale a ces derniers jours mis en avant,", []),
    ("Fait à Rouen le dernier jour d'Avril,", []),
    ("désirant de trouver repos pour ses derniers jours.", []),
    ("n'avait argument d'espérer d'un Roi de si grand jugement,", []),
    ("porter jusques au dernier soupir de notre vie", []),
    ("comme Jean Baptiste de Tasis (qui a été autrefois Ambassadeur", []),
    ("que Hugues fils de Lot. et de Valdrade", []),
    ("Fait à Paris, le dernier jour de Juillet", []),
    ("il n'eut qu'un lot en partage", []),
])
def test_releve(phrase, attendu):
    assert sorted(cles(phrase)) == sorted(attendu)


def test_listes_de_mots():
    assert {g for _, g, _, _ in themes.THEMES} == {themes.A, themes.B, themes.C}
    assert set(themes.LAISSE) <= {k for k, *_ in themes.THEMES}
    for k, _, _, l in themes.THEMES:
        assert l and len({t for t, _ in l}) == len(l), k  # une expression ne se répète pas dans son thème


def test_onglets(tmp_path):
    import re
    from test_accueil_et_referencement import TEI
    (tmp_path / "tei").mkdir()
    (tmp_path / "tei" / "ustc-12.xml").write_text(TEI.replace("qu'il viendra.</reg>", "qu'aux derniers temps viendra l'Antéchrist, et Daniel.</reg>"), encoding="utf-8")
    construire.construire([tmp_path / "tei"], tmp_path / "s")
    h = (tmp_path / "s" / "explorer.html").read_text(encoding="utf-8")
    for i in ("nouveau-testament", "lexique", "figures", "dimensions", "temps", "textes"):
        assert f'href="#{i}"' in h and f'class="onglet" role="tabpanel" id="{i}"' in h
    assert '<section class="volet" id="fig-Daniel">' in h and 'href="#fig-Daniel"' in h
    ids = re.findall(r'\bid="([^"]+)"', h)  # la Bible et l'essai sur une même page : chaque adresse n'y est qu'une fois
    assert len(ids) == len(set(ids)) and all(x in ids for x in re.findall(r'href="#([^"]+)"', h))
