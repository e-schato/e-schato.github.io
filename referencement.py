"""Ce que les moteurs de recherche lisent : description et adresse de chaque page, données structurées (schema.org, JSON-LD),
plan du site (sitemap.xml) et robots.txt. Google Dataset Search trouve les dépôts de données par les entrées « Dataset »."""
from __future__ import annotations

import html
import json
import re

PROJET = "e-Schato"
TITRE = f"{PROJET}: Eschatologie dans les textes du XVIe siècle"
SITE = "https://e-schato.github.io/"
GITHUB = "https://github.com/e-schato"
# Code donné par Google Search Console (méthode « Balise HTML ») : seulement ce qui est entre guillemets dans content="…".
GOOGLE = "f9lUiUtedq0p8vJqmrOGc-hzUxlvJsb23fXDg3KVYHs"

LICENCE = "https://creativecommons.org/licenses/by/4.0/"
DESCRIPTION = ("Que signifie «eschatologie» pour les hommes et les femmes du XVIe siècle? Éditions numériques, analyses et données ouvertes "
               "d'imprimés publiés en France pendant les guerres de Religion, libelles puis sermons.")
EQUIPE = [{"@type": "Person", "name": "Simon Gabay", "@id": "https://orcid.org/0000-0001-9094-4475", "url": "https://gabays.github.io/",
           "affiliation": {"@type": "CollegeOrUniversity", "name": "Université de Genève"}},
          {"@type": "Person", "name": "Lorenzo Comensoli Antonini", "@id": "https://orcid.org/0000-0003-1602-4042",
           "url": "https://www.sns.it/it/persona/lorenzo-comensoli-antonini",
           "affiliation": {"@type": "CollegeOrUniversity", "name": "Scuola Normale Superiore"}}]
INSTITUTIONS = [("unige", "Université de Genève", "https://www.unige.ch/"), ("sns", "Scuola Normale Superiore", "https://www.sns.it/")]

# Dépôts de données : nom, dépôt GitHub, ce qu'il contient (sur la page Méthode et dans les données structurées)
DEPOTS = [
    {"nom": "Corpus des libelles", "depot": "corpus-libelles", "format": "application/tei+xml", "langues": ["frm", "fr", "la"],
     "texte": "Éditions TEI des libelles, chaque phrase sous deux formes : diplomatique et normalisée.",
     "description": "Libelles imprimés en France pendant les guerres de Religion (seconde moitié du XVIe siècle), transcrits, encodés en XML-TEI et normalisés : "
                    "chaque phrase est donnée telle qu'imprimée et en orthographe moderne, avec un lien vers l'image de la page.",
     "mots": ["XVIe siècle", "libelles", "guerres de Religion", "eschatologie", "TEI", "édition numérique", "moyen français"]},
    {"nom": "ESCHATO-FR-PRINT-16", "depot": "ESCHATO-FR-PRINT-16", "format": "application/xml", "langues": ["frm", "la"],
     "texte": "Pages d'entraînement pour la reconnaissance de texte et l'analyse de mise en page : images, ALTO et METS.",
     "description": "Données d'entraînement pour la reconnaissance de texte (OCR/HTR) et l'analyse de mise en page d'imprimés français du XVIe siècle : images de "
                    "pages, zones LADaS/SegmOnto, lignes et transcription diplomatique, au format ALTO.",
     "mots": ["OCR", "HTR", "ground truth", "ALTO", "SegmOnto", "LADaS", "imprimés du XVIe siècle", "HTR-United"]},
    {"nom": "ESCHATO-FR-NORM-16", "depot": "ESCHATO-FR-NORM-16", "format": "text/tab-separated-values", "langues": ["frm", "fr", "la"],
     "texte": "Phrases imprimées et leur version en orthographe moderne, tranchées par une personne.",
     "description": "Corpus parallèle pour la normalisation orthographique du français du XVIe siècle : phrases de libelles telles qu'imprimées et leur version en "
                    "orthographe moderne, contrôlée par une personne, au format de FreEMnorm.",
     "mots": ["normalisation", "corpus parallèle", "français du XVIe siècle", "FreEMnorm", "moyen français"]},
]


def esc(s) -> str:
    return html.escape(str(s or ""), quote=True)


def _script(graphe) -> str:
    # « </ » : jamais de balise fermante dans un script
    return '<script type="application/ld+json">' + json.dumps(graphe, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>"


def tete(titre: str, page: str, description: str = "", donnees=None) -> str:
    """Balises de l'en-tête d'une page. page : son adresse depuis la racine du site (« libelles/ustc-3853.html »)."""
    url = SITE + ("" if page == "index.html" else page.removesuffix("index.html"))
    d = esc(description or DESCRIPTION)
    lignes = [
        f'<meta name="description" content="{d}">', f'<link rel="canonical" href="{esc(url)}">',
        f'<meta name="google-site-verification" content="{esc(GOOGLE)}">' if GOOGLE and page == "index.html" else "",
        '<meta property="og:type" content="website">', f'<meta property="og:site_name" content="{esc(PROJET)}">',
        f'<meta property="og:title" content="{esc(titre)}">', f'<meta property="og:description" content="{d}">',
        f'<meta property="og:url" content="{esc(url)}">', f'<meta property="og:image" content="{SITE}static/partage.png">',
        '<meta property="og:locale" content="fr_FR">', '<meta name="twitter:card" content="summary_large_image">',
        _script(donnees) if donnees else "",
    ]
    return "\n".join(x for x in lignes if x)


def _projet() -> dict:
    return {"@type": "ResearchProject", "@id": f"{SITE}#project", "name": TITRE, "alternateName": PROJET, "url": SITE, "logo": f"{SITE}static/logo.png",
            "description": DESCRIPTION, "inLanguage": "fr",
            "member": EQUIPE + [{"@type": "CollegeOrUniversity", "name": nom, "url": url} for _, nom, url in INSTITUTIONS], "sameAs": [GITHUB]}


def _depot(d: dict, annees: tuple[int, int] | None, maj: str) -> dict:
    url = f"{GITHUB}/{d['depot']}"
    out = {"@type": "Dataset", "@id": f"{SITE}#{d['depot']}", "name": d["nom"] if d["nom"] == d["depot"] else f"{PROJET}, {d['nom'].lower()}", "description": d["description"],
           "url": url, "sameAs": url, "license": LICENCE, "creator": EQUIPE, "inLanguage": d["langues"], "keywords": d["mots"], "isAccessibleForFree": True,
           "temporalCoverage": f"{annees[0]}/{annees[1]}" if annees else "1500/1599", "spatialCoverage": "France",
           "isPartOf": {"@id": f"{SITE}#project"},
           "distribution": [{"@type": "DataDownload", "encodingFormat": "application/zip", "contentUrl": f"{url}/archive/refs/heads/main.zip"}]}
    if maj:
        out["dateModified"] = maj
    return out


def accueil(annees: tuple[int, int] | None = None, maj: str = "") -> dict:
    """Le projet, le site et les dépôts de données."""
    site = {"@type": "WebSite", "@id": f"{SITE}#site", "url": SITE, "name": PROJET, "alternateName": TITRE, "inLanguage": "fr", "publisher": {"@id": f"{SITE}#project"},
            "potentialAction": {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": SITE + "recherche.html?q={search_term_string}"},
                                "query-input": "required name=search_term_string"}}
    libelles = "corpus-libelles"
    return {"@context": "https://schema.org", "@graph": [_projet(), site]
            + [_depot(d, annees if d["depot"] == libelles else None, maj if d["depot"] == libelles else "") for d in DEPOTS]}


def texte(nom: str, m: dict) -> dict:
    """Un texte édité."""
    page = f"{SITE}{nom}/{m['id']}.html"
    out = {"@context": "https://schema.org", "@type": "Book", "@id": page, "url": page, "name": m["titre"], "inLanguage": m.get("langue") or "frm", "license": LICENCE, "isAccessibleForFree": True,
           "isPartOf": {"@type": "Dataset", "@id": f"{SITE}#corpus-{nom}"}, "publisher": {"@type": "ResearchProject", "@id": f"{SITE}#project", "name": PROJET},
           "encoding": {"@type": "MediaObject", "encodingFormat": "application/tei+xml", "contentUrl": f"{SITE}{nom}/tei/{m['id']}.xml"}}
    if m["auteurs"]:
        out["author"] = [{"@type": "Person" if ", " in a else "Organization", "name": a} for a in m["auteurs"]]
    if m["annee"]:
        out["temporalCoverage"] = str(m["annee"])
    if m["ustc"]:
        out["identifier"] = f"USTC {m['ustc']}"
        out["sameAs"] = f"https://www.ustc.ac.uk/editions/{m['ustc']}"
    if m["publie_le"]:
        out["datePublished"] = m["publie_le"]
        out["dateModified"] = m["maj_le"] or m["publie_le"]
    return out


def description_texte(m: dict) -> str:
    qui = "; ".join(re.sub(r" \([^()]*\d[^()]*\)$", "", a) for a in m["auteurs"])  # sans les dates
    ou = ", ".join(x for x in (m["lieu"], m["imprimeur"].rstrip(" ."), str(m["annee"] or "")) if x)
    titre = m["titre"] if len(m["titre"]) < 110 else m["titre"][:110].rsplit(" ", 1)[0] + "…"
    return f"{titre}" + (f" ({qui})" if qui else "") + (f". {ou}" if ou else "") + ". Édition numérique : texte normalisé et diplomatique, fac-similé, TEI."


def plan(pages: list[tuple[str, str]]) -> str:
    """sitemap.xml : (adresse depuis la racine, date de la dernière modification ou "")."""
    lignes = [f"<url><loc>{esc(SITE + ('' if p == 'index.html' else p.removesuffix('index.html')))}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>"
              for p, d in pages]
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(lignes) + "\n</urlset>\n"


ROBOTS = f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n"
