"""Construit le site e-Schato (HTML statique) à partir des TEI des corpus.

    python construire.py                                   # corpus par défaut (voir CORPUS)
    python construire.py --corpus libelles=../corpus-libelles/tei --sortie _site

Chaque corpus est un dossier de TEI (*.xml, ou <id>/<id>.tei.xml). Le site produit :
    index.html                 accueil
    methode.html               chaîne de traitement
    recherche.html             recherche dans tous les textes (index : static/recherche/, voir index_recherche.py)
    explorer.html              références bibliques relevées dans les textes (references.py)
    sitemap.xml, robots.txt    pour les moteurs de recherche, avec les données structurées de chaque page (referencement.py)
    <corpus>/index.html        catalogue
    <corpus>/<id>.html         édition : texte normalisé ou diplomatique, fac-similé IIIF
    <corpus>/tei/<id>.xml      TEI à télécharger
Tous les liens sont relatifs : le site marche aussi bien sur GitHub Pages qu'ouvert en local.
Dépendances : lxml ; numpy et scipy pour les mots proches (voisins.py).
"""
from __future__ import annotations

import argparse
import html
import importlib
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote

from lxml import etree

import index_recherche
import onglets
import references
import referencement as ref_web
import voisins
from index_recherche import plier  # noqa: F401 (forme de recherche, employée aussi par les tests)
from referencement import GITHUB, INSTITUTIONS, PROJET, TITRE

ICI = Path(__file__).resolve().parent
TEI = "{http://www.tei-c.org/ns/1.0}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
NS = {"t": TEI[1:-1]}

# Corpus connus : dossier de TEI par défaut (dépôt voisin), titre, présentation.
CORPUS = {
    "libelles": {
        "dossier": ICI.parent / "corpus-libelles" / "tei",
        "titre": "Libelles",
        "menu": "Libelles",
        "presentation": "Pièces d'actualité imprimées pendant les guerres de Religion : déclarations, "
                        "arrêts, lettres, discours et pamphlets.",
    },
    "sermons": {
        "dossier": ICI.parent / "corpus-sermons" / "tei",
        "titre": "Sermons catholiques",
        "menu": "Sermons",
        "presentation": "Sermons de prédicateurs catholiques, en français et en latin, imprimés en France "
                        "entre 1562 et 1595.",
    },
}
# Prototype : tant que le dépôt du corpus est vide, on prend les TEI du dossier de travail.
PROTOTYPE = {"libelles": ICI.parent / "travail" / "output"}

MARQUE = '<span class="e">e-</span>Schato'
LOGO_GITHUB = ('<svg class="github" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94'
               '-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 '
               '.67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 '
               '2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>')

FAC_TAILLE = "!1000,1400"  # taille des images IIIF affichées à côté du texte


def esc(s) -> str:
    return html.escape(str(s or ""), quote=True)


def espace(s: str | None) -> str:
    return re.sub(r"\s+", " ", s or "")


def local(el) -> str:
    return etree.QName(el).localname if isinstance(el.tag, str) else ""


def iiif(url: str, taille: str) -> str:
    """URL d'image IIIF (v2 ou v3) à une autre taille."""
    return re.sub(r"/full/(max|full)/0/default\.jpg$", f"/full/{taille}/0/default.jpg", url or "")


# --------------------------------------------------------------------------- lecture des TEI
def trouver_tei(dossier: Path) -> list[Path]:
    return sorted(set(dossier.glob("*.xml")) | set(dossier.glob("*/*.tei.xml")))


def metadonnees(root, chemin: Path) -> dict:
    def mots(el) -> str:
        return espace("".join(el.itertext())).strip() if el is not None else ""

    def txt(xpath) -> str:
        return mots(root.find(xpath, NS))

    source = root.find(".//t:sourceDesc", NS)
    # la notice de l'édition ancienne ; dans les fichiers publiés avant le 2026-12-29, un seul <bibl> dit tout
    edition = next((b for b in root.iterfind(".//t:sourceDesc/t:bibl", NS) if b.get("type") == "edition"),
                   root.find(".//t:sourceDesc/t:bibl", NS))
    scan = next((b for b in root.iterfind(".//t:sourceDesc//t:bibl", NS) if b.get(XML_ID) == "numerisation"), edition)

    def dans(el, chemin_x) -> str:
        return mots(el.find(chemin_x, NS)) if el is not None else ""

    def liens(genre) -> list[dict]:
        """Autres reproductions, répertoires : le texte de la notice, son adresse, et si le rapprochement est sûr."""
        out = []
        for b in root.iterfind(f".//t:sourceDesc//t:listBibl[@type='{genre}']/t:bibl", NS):
            lien = b.find("t:ref", NS)
            out.append({"texte": mots(b), "url": lien.get("target") if lien is not None else "",
                        "sur": b.get("cert") in (None, "high")})
        return out

    date = edition.find("t:date", NS) if edition is not None else None
    ref = next((x for x in scan.iterfind("t:ref", NS) if x.get("type") != "IIIF"), None) if scan is not None else None
    lieu = edition.find("t:pubPlace", NS) if edition is not None else None
    regs = root.findall(".//t:reg", NS)
    pages = [pb for pb in root.iterfind(".//t:body//t:pb", NS) if pb.get("type") != "duplicate"]
    # identifiant public (ustc-NNNN, eschato-NNNN) ; dans les TEI de travail du prototype, celui de la numérisation
    ident = (txt(".//t:publicationStmt/t:idno[@type='e-schato']") or txt(".//t:publicationStmt/t:idno[@type='local']")
             or chemin.name.split(".")[0])
    # dates de publication dans le corpus (revisionDesc, écrit par publier.py) : première, et dernière reprise
    changes = [(c.get("when") or "", mots(c)) for c in root.iterfind(".//t:revisionDesc/t:change", NS)]
    publie = next((w for w, t in changes if t.startswith("Publication")), "")
    repris = [w for w, t in changes if t.startswith("Republication") and w > publie]
    correction = root.find(".//t:editorialDecl/t:correction", NS)
    resp = {x.get(XML_ID) for x in root.iterfind(".//t:respStmt", NS)}
    # relu automatiquement par Claude, pas encore contrôlé par une personne (respStmt de apply_norm.py)
    relu_claude, norm_relue = "relecture-claude" in resp, "relecture-norm" in resp
    transcription_relue = correction is not None and correction.get("status") == "high"
    return {
        "id": ident,
        "publie_le": publie,
        "maj_le": repris[-1] if repris else "",
        "titre": dans(edition, "t:title") or txt(".//t:titleStmt/t:title") or ident,
        "annee": (date.get("when") if date is not None else "") or "",
        "date": mots(date),
        "auteurs": [a for a in map(mots, root.iterfind(".//t:titleStmt/t:author", NS)) if a],
        "imprimeur": dans(edition, "t:publisher"),
        "lieu": mots(lieu) + (" ?" if lieu is not None and lieu.get("cert") else ""),
        "etendue": dans(edition, "t:extent"),
        "ustc": dans(edition, "t:idno[@type='USTC']"),
        "oclc": dans(edition, "t:idno[@type='OCLC']"),
        "exemplaire": ", ".join(filter(None, (dans(source, ".//t:msIdentifier/t:settlement"),
                                              dans(source, ".//t:msIdentifier/t:repository"),
                                              dans(source, ".//t:msIdentifier/t:idno[@type='cote']")))),
        "source": dans(scan, "t:distributor"),
        "numerisation": ref.get("target") if ref is not None else "",
        "reproductions": liens("reproductions"),
        "repertoires": liens("repertoires"),
        "pages": len(pages),
        "langue": next((x.get("ident") for x in root.iterfind(".//t:langUsage/t:language", NS)), "frm"),
        "segments": len(regs),
        "norm_relue": norm_relue,
        "regs_relus": sum(1 for r in regs if r.get("resp") == "#relecture-norm"),
        "relu_claude": relu_claude,
        "transcription_relue": transcription_relue,
        # contrôlé par une personne : le texte et sa normalisation (oui), la transcription seulement (en partie), rien (non)
        "controle": "non" if relu_claude and not transcription_relue else "en partie" if relu_claude or (transcription_relue and not norm_relue)
                    else "oui" if norm_relue else "non",
    }


# --------------------------------------------------------------------------- TEI -> HTML
FW = {"runningTitle": "titre courant", "quiremarks": "signature ou réclame", "numbering": "foliotation"}
BLOCS = {"p": "p", "head": "h2", "ab": "div", "signed": "p", "l": "div", "item": "div", "quote": "blockquote", "dateline": "p"}
CLASSES = {"head": "head", "ab": "ab", "signed": "signe", "l": "l", "item": "item", "quote": "citation", "dateline": "date"}
EXPOSANT = re.compile(r"\^([\w*†‡]+)")  # « Ma^té », « croix^b » : lettre supérieure de la transcription


class Rendu:
    """Transforme le <body> d'une TEI en HTML ; garde la liste des pages pour le fac-similé."""

    def __init__(self):
        self.pages: list[dict] = []
        self.debut_bloc = True  # pour ne pas commencer un bloc par un saut de ligne

    def texte(self, s: str | None) -> str:
        s = espace(s)
        if s.strip():
            self.debut_bloc = False
        return EXPOSANT.sub(r"<sup>\1</sup>", esc(s))

    def page(self, pb, classe: str) -> str:
        if pb.get("type") == "duplicate":  # page photographiée deux fois : une seule est montrée
            return ""
        n = pb.get("n") or str(len(self.pages) + 1)
        if classe != "pb-norm":
            self.pages.append({"n": n, "img": iiif(pb.get("facs"), FAC_TAILLE), "grande": pb.get("facs") or ""})
        return f'<span class="pb {classe}" data-n="{esc(n)}" title="Afficher la page {esc(n)}">p.&nbsp;{esc(n)}</span>'

    def enfants(self, el, mode: str) -> str:
        out = [self.texte(el.text)]
        for c in el:
            out.append(self.noeud(c, mode))
            out.append(self.texte(c.tail))
        return "".join(out)

    def noeud(self, el, mode: str = "") -> str:
        n = local(el)
        if not n:  # commentaire, instruction
            return ""
        if n == "lb":
            if mode == "reg":
                return " "
            if self.debut_bloc:
                return ""
            # coupe : mot coupé sans tiret, à lire d'un seul tenant (recherche dans la page, texte.js)
            return '<br class="lb coupe">' if el.get("break") == "no" else '<br class="lb">'
        if n == "pb":
            return self.page(el, "pb-orig" if mode == "orig" else "pb-bloc")
        if n == "milestone":
            return ""
        if n == "fw":  # titres courants, signatures, réclames : visibles en diplomatique seulement
            if el.get("type") == "digitisation-artefact" or mode == "reg":
                return ""
            texte = espace("".join(el.itertext())).strip()
            return f'<span class="fw" title="{esc(FW.get(el.get("type"), "mise en page"))}">{esc(texte)}</span>' if texte else ""
        if n == "seg":
            return self.segment(el)
        if n == "hi":
            cl = "lettrine" if el.get("rend") == "drop-capital" else "hi"
            return f'<span class="{cl}">{self.enfants(el, mode)}</span>'
        if n == "figure":
            image = '<span class="figure diplo" title="Ornement ou illustration">❦</span>'
            titres = [c for c in el if local(c) == "head"]  # légende imprimée (GraphicZone-Head) : du texte, dans les deux vues
            for t in titres:
                self.debut_bloc = True
                image = f'<div class="legende">{self.enfants(t, mode)}</div>' + image
            self.debut_bloc = self.debut_bloc or bool(titres)
            return image
        if n == "gap":  # pages absentes de la numérisation, bas d'image coupé
            k, unite = el.get("quantity"), {"page": "page", "line": "ligne"}.get(el.get("unit"))
            if el.get("reason") not in ("missing", "cropped") or not unite:
                return ""
            env = "environ " if el.get("cert") == "low" and k else ""
            quoi = (f"{env}{k} {unite}{'s' if int(k) > 1 else ''}" if k else f"{unite}s") + " manquante" + ("" if k == "1" else "s")
            classe = "manque pb-orig" if mode == "orig" else "manque"
            return f'<span class="{classe}" title="Absent de l’exemplaire numérisé">[{quoi}]</span>'
        if n == "note" and el.get("type") == "stamp":  # tampon posé entre deux blocs : pas affiché
            return ""
        if n == "note":
            # note manuscrite (ajout d'un possesseur) : vue diplomatique seulement ; note imprimée : partout
            lab, cl = ("note manuscrite", "note diplo") if el.get("type") == "handwritten" else ("note", "note")
            return f'<span class="{cl}"><span class="note-lab">[{lab} :</span> {self.enfants(el, mode)}<span class="note-lab">]</span></span>'
        if n == "stamp":  # tampon de bibliothèque, cachet : ajout extérieur au texte, jamais affiché
            return ""
        if n == "div":
            cl = "page-titre" if el.get("type") == "titlePage" else "div"
            return f'<section class="{cl}">{self.enfants(el, mode)}</section>'
        if n == "lg":
            return f'<div class="lg">{self.enfants(el, mode)}</div>'
        if n == "list":  # péages, articles d'un compte : un article par ligne
            return f'<div class="liste">{self.enfants(el, mode)}</div>'
        if n in BLOCS:
            self.debut_bloc = True
            tag = BLOCS[n]
            cl = CLASSES.get(n)
            if el.get("rend") == "styled":  # MainZone-PStyled : paragraphe composé autrement (italique)
                cl = f"{cl} styled" if cl else "styled"
            if any(local(a) == "note" and local(a.getparent()) in BLOCS for a in el.iterancestors(f"{TEI}note")):
                # manchette posée dans un paragraphe : un <p> HTML n'en contient pas un autre
                return self.enfants(el, mode)
            corps = self.enfants(el, mode)
            self.debut_bloc = True
            return f'<{tag}{f" class={chr(34)}{cl}{chr(34)}" if cl else ""}>{corps}</{tag}>'
        if n in ("orig", "reg", "choice"):
            return self.enfants(el, mode)
        return self.enfants(el, mode)  # élément inconnu : on garde son texte

    def segment(self, seg) -> str:
        orig, reg = seg.find(f"{TEI}orig"), seg.find(f"{TEI}reg")
        sid = seg.get(XML_ID) or ""
        if orig is None or reg is None:
            return f'<span class="seg">{self.enfants(seg, "")}</span>'
        # en mode normalisé, les sauts de page tombés au milieu d'un segment sont placés devant lui
        # un saut de page en fin de segment (rien n'est imprimé après lui dans le segment, hors titre courant)
        # se place après le segment ; sinon devant
        def suite(pb):
            texte = pb.tail or ""
            for el in pb.itersiblings():
                if el.tag != f"{TEI}fw":
                    texte += "".join(el.itertext())
                texte += el.tail or ""
            return texte.strip()
        def saut(el):  # saut de page, ou pages absentes signalées devant lui
            return self.page(el, "pb-norm") if local(el) == "pb" else self.noeud(el).replace('class="manque"', 'class="manque pb-norm"')
        pbs = list(orig.iter(f"{TEI}pb", f"{TEI}gap"))
        avant = "".join(saut(pb) for pb in pbs if suite(pb))
        apres = "".join(saut(pb) for pb in pbs if not suite(pb))
        debut = self.debut_bloc
        h_orig = self.enfants(orig, "orig")
        self.debut_bloc = debut
        h_reg = self.enfants(reg, "reg").strip()
        if reg.get("resp"):
            statut, info = "relu", "normalisation relue"
        elif reg.get("cert") == "low":
            statut, info = "incertain", "normalisation automatique incertaine"
        else:
            statut, info = "auto", "normalisation automatique"
        diplo = espace(recoller(texte_de(orig))).strip()  # infobulle : lignes séparées, mots recollés
        return (f'{avant}<span class="seg" id="{esc(sid)}">'
                f'<span class="orig">{h_orig}</span>'
                f'<span class="reg {statut}" title="{esc(diplo)} ({info})">{h_reg}</span></span>{apres}')

    def corps(self, root) -> str:
        body = root.find(".//t:body", NS)
        return self.enfants(body, "") if body is not None else ""


# --------------------------------------------------------------------------- recherche
HORS_PHRASE = {"fw", "stamp", "note", "figure", "milestone"}  # titres courants, tampons… : pas dans la phrase


def texte_de(el) -> str:
    """Texte d'un <orig> ou <reg>, sans ce qui est posé au milieu de la phrase (titre courant, tampon)."""
    morceaux = [el.text or ""]
    for c in el:
        if local(c) not in HORS_PHRASE:
            morceaux.append(texte_de(c))
        # break="no" : mot coupé sans tiret par l'imprimeur (« ſem<lb break="no"/>blable »), à chercher d'un seul tenant
        morceaux.append(" " if local(c) in ("lb", "pb") and c.get("break") != "no" else "")
        morceaux.append(c.tail or "")
    return "".join(morceaux)


def recoller(texte: str) -> str:
    """Mots coupés en fin de ligne recollés, sans le guillemet que l'imprimeur répète en tête de chaque ligne d'une
    citation (« fidel¬ „ lement » → « fidellement »)."""
    # ¬ : mot coupé, recollé ; - : trait d'union imprimé en bout de ligne, gardé (« vingt- deux » → « vingt-deux »)
    return re.sub(r"(?<=\S)-\s+", "-", re.sub(r"¬\s+", "", re.sub(r"(^|\s)„\s+", r"\1", texte)))


def phrases(root) -> list[tuple[str, str, str, str]]:
    """(xml:id, page, texte normalisé, texte diplomatique) de chaque segment, pour l'index de recherche.
    Diplomatique : césures recollées (« fortifie¬ roit » → « fortifieroit »), pour qu'on puisse chercher le mot."""
    out, page = [], ""
    for el in root.iter(f"{TEI}pb", f"{TEI}seg"):
        if el.tag == f"{TEI}pb":
            page = page if el.get("type") == "duplicate" else el.get("n") or page
            continue
        orig, reg = el.find(f"{TEI}orig"), el.find(f"{TEI}reg")
        if orig is None or not el.get(XML_ID):
            continue
        # la phrase est à la page où elle commence ; un saut de page placé avant son premier mot compte
        debut, tete = page, orig.text or ""
        for c in orig:
            if tete.strip() or (local(c) not in HORS_PHRASE and "".join(c.itertext()).strip()):
                break
            if local(c) == "pb" and c.get("type") != "duplicate":
                debut = c.get("n") or debut
            tete += c.tail or ""
        o = recoller(texte_de(orig))
        r = texte_de(reg) if reg is not None else o
        out.append((el.get(XML_ID), debut, espace(r).strip(), espace(o).strip()))
    return out


def references_bibliques(root) -> list[dict]:
    """Références bibliques d'un texte (references.py) : lieu, phrase, page, en marge ou non, et la phrase normalisée autour."""
    blocs, page, courant = [], "", None
    for el in root.iter(f"{TEI}pb", f"{TEI}seg"):
        if el.tag == f"{TEI}pb":
            page = page if el.get("type") == "duplicate" else el.get("n") or page
            continue
        orig, reg = el.find(f"{TEI}orig"), el.find(f"{TEI}reg")
        if orig is None or not el.get(XML_ID):
            continue
        bloc = next((a for a in el.iterancestors() if local(a) in BLOCS or local(a) == "note"), None)
        if bloc is not courant or not blocs:
            blocs.append((any(local(a) == "note" for a in el.iterancestors()), []))
            courant = bloc
        o = espace(recoller(texte_de(orig))).strip()
        blocs[-1][1].append((el.get(XML_ID), page, o, espace(texte_de(reg)).strip() if reg is not None else o))
    out = []
    trouvees = references.du_livre([(" ".join(x[2] for x in segs), note) for note, segs in blocs])
    for (note, segs), refs in zip(blocs, trouvees):
        for ref in refs:
            fin, i = 0, 0
            for i, x in enumerate(segs):  # phrase où la référence commence
                fin += len(x[2]) + 1
                if ref.debut < fin:
                    break
            sid, pg, _, _ = segs[i]
            a = b = i  # phrases voisines du même paragraphe, tant que l'extrait est court
            while sum(len(x[3]) for x in segs[a:b + 1]) < 160 and (a > 0 or b + 1 < len(segs)):
                a, b = (a - 1, b) if a > 0 and (b + 1 == len(segs) or i - a <= b - i) else (a, b + 1)
            imprime = " ".join(x[2] for x in segs)[ref.debut:ref.fin].strip()
            out.append({"livre": ref.livre, "lieu": ref.lieu, "chapitre": ref.chapitre, "verset": ref.verset, "partie": ref.partie, "marge": note,
                        "id": sid, "page": pg, "extrait": " ".join(x[3] for x in segs[a:b + 1]), "imprime": imprime})
    return out


ABREGES = {"S": "Sam.", "R": "Rois", "P": "Par.", "E": "Esd.", "M": "Mac."}  # livres réunis sur une ligne : « 1 Sam. 15 »


def page_explorer(citations: list[tuple[str, dict, dict]], textes: int, autres: list[tuple] = ()) -> str:
    """citations : (corpus, métadonnées du texte, référence), rangées par livre de la Bible, dans l'ordre du canon. autres : groupes d'onglets de plus (onglets.py)."""
    par_livre: dict[str, list] = {}
    for c in citations:
        par_livre.setdefault(c[2]["livre"], []).append(c)
    if not citations:
        return """
<section class="colonne"><h1>Explorer</h1><p class="chapeau">Aucune référence biblique relevée pour l'instant.</p></section>"""
    plus_cites = Counter((c[2]["livre"], c[2]["partie"], c[2]["chapitre"]) for c in citations).most_common(12)

    def marquer(extrait: str, ref: dict) -> str:
        h = esc(extrait)
        for x in references.trouver(extrait, ref["marge"], True):
            if (x.livre, x.chapitre) == (ref["livre"], ref["chapitre"]):
                return f"{esc(extrait[:x.debut])}<mark>{esc(extrait[x.debut:x.fin])}</mark>{esc(extrait[x.fin:])}"
        return h

    def passage(c) -> str:
        nom, m, ref = c
        if len(ref["extrait"]) > 420:  # phrase longue : autour de la référence
            vus = [x for x in references.trouver(ref["extrait"], ref["marge"], True) if (x.livre, x.chapitre) == (ref["livre"], ref["chapitre"])]
            a = max(0, (vus[0].debut if vus else 0) - 200)
            a = ref["extrait"].rfind(" ", 0, a) + 1 if a else 0
            b = ref["extrait"].find(" ", a + 400)
            ref = {**ref, "extrait": ("… " if a else "") + ref["extrait"][a:b if b > 0 else None] + (" …" if b > 0 else "")}
        verset = f"verset {ref['verset']} · " if ref["verset"] else ""
        ou = "en marge" if ref["marge"] else "dans le texte"
        return (f'<li data-annee="{esc(m["annee"])}" data-ou="{"marge" if ref["marge"] else "texte"}" data-t="{esc(m["id"])}">'
                f'<a href="{nom}/{esc(m["id"])}.html#{quote(ref["id"])}">{marquer(ref["extrait"], ref)}</a>'
                f'<span class="res-page">{verset}{esc(m["annee"] or "sans date")} · {esc(abreger(m["titre"]))}{", p. " + esc(ref["page"]) if ref["page"] else ""} · {ou}</span></li>')

    def livre(code: str) -> dict:
        cs = par_livre[code]
        chapitres: dict[tuple, list] = {}
        for c in cs:
            chapitres.setdefault((c[2]["partie"], c[2]["chapitre"]), []).append(c)
        aller = "".join(f'<a href="#{code}-{part}{n}">{f"{part[1:]} {ABREGES[part[0]]} " if part else ""}{n}</a>' for part, n in sorted(chapitres)) if len(chapitres) > 3 else ""
        corps = (f'<p class="chapitres">Chapitres {aller}</p>' if aller else "") + "".join(
            f'<h4 id="{code}-{part}{n}">{esc(references.Ref(code, part, n, 0, 0, 0).lieu)} <span class="n">{len(l)}</span></h4><ol>'
            + "".join(passage(c) for c in sorted(l, key=lambda c: (str(c[1]["annee"]) or "9999", c[1]["titre"], c[2]["verset"]))) + "</ol>"
            for (part, n), l in sorted(chapitres.items()))
        return {"id": code, "nom": references.LIVRES[code][0], "n": len(cs), "compte": len(cs), "corps": corps,
                "detail": f'{compter(len(cs), "référence")} dans {compter(len({c[1]["id"] for c in cs}), "texte")}'}
    parties = []
    for ident, partie in (("ancien-testament", references.AT), ("nouveau-testament", references.NT)):
        l = [livre(c) for c in references.LIVRES if c in par_livre and references.LIVRES[c][1] == partie]
        if l:
            parties.append((ident, partie, onglets.liste_et_passages([("", l)], max(l, key=lambda x: x["n"])["id"])))
    puces = " ".join(f'<a class="mot" href="#{c}-{part}{n}">{esc(references.Ref(c, part, n, 0, 0, 0).lieu)}</a> <span class="n">{k}</span>' for (c, part, n), k in plus_cites)
    qui = len({c[1]["id"] for c in citations})
    avant = f"""
  <p class="chapeau">{compter(len(citations), "référence")} à la Bible avec leur chapitre, dans {compter(qui, "texte")} sur {textes}. Choisissez un livre pour lire les passages.</p>
  <p class="aussi">Chapitres les plus cités : {puces}</p>
  <div class="filtre" id="filtres" hidden>
    <label>Années <input type="number" id="de" min="1450" max="1700" placeholder="1560" aria-label="Première année"></label>
    <label>à <input type="number" id="a" min="1450" max="1700" placeholder="1600" aria-label="Dernière année"></label>
    <label>Où <select id="ou"><option value="">partout</option><option value="texte">dans le texte</option><option value="marge">en marge</option></select></label>
    <span id="compte" aria-live="polite"></span>
  </div>"""
    apres = """
  <h2 class="rubrique">Comment ce relevé est fait</h2>
  <p>Les références sont repérées automatiquement, dans la forme imprimée : « Matth. 24 », « 1. Cor. 6. v. 15 », « au septiesme chapitre
  d'Osee ». Les citations sans chapitre et les allusions n'y sont pas. Une référence n'est gardée que si le livre a bien ce chapitre ; quelques erreurs
  restent possibles. Les livres des Rois portent le numéro donné par l'imprimé : dans la Vulgate, « 1 Rois » est le premier livre de Samuel.</p>"""
    return f"""
<section class="large explorer" id="explorer">
  <h1>Explorer</h1>
  {onglets.onglets([("Bible", parties, avant, apres), *autres])}
</section>"""


def page_deplacee(vers: str, titre: str) -> str:
    """Ancienne adresse déjà en ligne : mène à la nouvelle, avec l'endroit demandé (#…)."""
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>{esc(titre)}</title><link rel="canonical" href="{ref_web.SITE}{vers}">
<script>location.replace("{vers}" + location.hash)</script><meta http-equiv="refresh" content="0; url={vers}"></head>
<body><p>Cette page est maintenant ici : <a href="{vers}">{esc(titre)}</a>.</p></body></html>
"""


def compter(x: int, mot: str) -> str:
    return f"{x:,}".replace(",", "\u202f") + f"\u00a0{mot}{'s' if x > 1 else ''}"


def abreger(titre: str, n: int = 70) -> str:
    return titre if len(titre) <= n else titre[:n].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"


def page_recherche() -> str:
    def essai(q: str) -> str:
        return f'<button type="button" class="mot" data-q="{esc(q)}">{esc(q)}</button>'
    return f"""
<section class="recherche">
  <h1>Rechercher</h1>
  <form class="champ-recherche" id="recherche" role="search">
    <input type="search" id="q" aria-label="Mots à chercher dans tous les textes" placeholder="Un mot, plusieurs mots, « une expression »"
      autocomplete="off" autocapitalize="off" spellcheck="false" autofocus>
    <button type="submit">Chercher</button>
  </form>
  <details class="options" id="options"><summary>Options</summary>
    <div class="options-corps">
      <label>Années <input type="number" id="de" min="1450" max="1700" placeholder="1560" aria-label="Première année"></label>
      <label>à <input type="number" id="a" min="1450" max="1700" placeholder="1600" aria-label="Dernière année"></label>
      <label>Dans <select id="dans"><option value="">les deux formes</option><option value="reg">le texte normalisé</option>
        <option value="orig">le texte diplomatique</option></select></label>
      <label>Trier par <select id="tri"><option value="">année</option><option value="nombre">nombre de phrases</option></select></label>
      <label class="case"><input type="checkbox" id="debut"> Mots qui commencent ainsi</label>
      <label class="case"><input type="checkbox" id="imprime"> Montrer les deux formes</label>
    </div>
  </details>
  <p class="aide">Majuscules, accents et graphies anciennes ne comptent pas (ſ = s, u = v, i = j). Plusieurs mots : les phrases
  qui les ont tous. Une recherche peut s'élargir à des mots employés dans les mêmes contextes. Exemples : {essai("jugement")}, {essai("ire Dieu")}, {essai("« fin du monde »")}, {essai("prophet*")}.</p>
  <p id="bilan" class="bilan" aria-live="polite"></p>
  <div id="aussi" class="aussi"></div>
  <div id="resultats"></div>
  <button type="button" id="plus" class="plus" hidden></button>
  <noscript><p>La recherche a besoin de JavaScript.</p></noscript>
</section>"""


# --------------------------------------------------------------------------- gabarits
def gabarit(titre: str, racine: str, contenu: str, scripts: tuple[str, ...] = (), classe: str = "", ici: str = "", page: str = "index.html",
            description: str = "", donnees=None) -> str:
    """Page complète. ici : adresse de la rubrique du menu où l'on se trouve (« libelles/index.html ») ; page : adresse de la page elle-même."""
    js = "".join(f'<script src="{racine}static/{s}" defer></script>' for s in scripts)
    menu = ([(f"{nom}/index.html", conf["menu"]) for nom, conf in CORPUS.items()]
            + [("recherche.html", "Rechercher"), ("explorer.html", "Explorer"), ("methode.html", "Méthode")])
    liens = "\n    ".join(f"""<a href="{racine}{url}"{' aria-current="true"' if url == ici else ''}>{esc(nom)}</a>""" for url, nom in menu)
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titre)}</title>
{ref_web.tete(titre, page, description, donnees)}
<link rel="icon" href="{racine}static/logo.png" type="image/png">
<link rel="stylesheet" href="{racine}static/style.css">
{js}
</head>
<body class="{classe}">
<header class="bandeau">
  <a class="marque" href="{racine}index.html">{MARQUE}</a>
  <nav>
    {liens}
    <a class="vers-github" href="{GITHUB}" title="Le projet sur GitHub" aria-label="Le projet sur GitHub">{LOGO_GITHUB}</a>
  </nav>
</header>
<main>
{contenu}
</main>
<footer class="pied">
  <p><span class="marque-pied">{MARQUE}</span>: {esc(TITRE.split(": ", 1)[1])}</p>
  <p>Équipe : <a href="https://gabays.github.io/">Simon Gabay</a> (Université de Genève) et <a href="{ref_web.EQUIPE[1]["url"]}">Lorenzo Comensoli Antonini</a> (Scuola Normale Superiore).</p>
  <p>Éditions sous licence <a href="https://creativecommons.org/licenses/by/4.0/deed.fr" rel="license">CC BY 4.0</a>. Les fac-similés sont diffusés par les bibliothèques qui conservent les exemplaires, à leurs conditions.</p>
  <p><a href="{GITHUB}">Données et code sur GitHub</a></p>
</footer>
</body>
</html>
"""


# Texte de présentation donné par l'équipe (2026-12-30) : à reprendre tel quel, ponctuation comprise.
PRESENTATION = (
    "Que signifie «eschatologie» pour les hommes et les femmes du XVIe siècle? Le mot est aujourd'hui couramment employé pour caractériser la "
    "sensibilité religieuse de l'époque, mais son contenu reste incertain. Désigne-t-il une réflexion sur la fin collective de l'histoire et sur "
    "l'ordre des derniers temps, ou plus largement la crainte de la mort et du jugement qui traverse toute la piété chrétienne? Les deux dimensions "
    "se recoupent-elles, et dans quelle mesure?",
    "e-Schato part de l'hypothèse que ces questions peuvent être abordées à partir des textes eux-mêmes. Les «derniers temps», la «fin du monde», le "
    "Jugement, la mort, les signes et les prodiges, les prophéties de Daniel, l'Apocalypse, la figure de l'Antéchrist: le projet relève ce vocabulaire "
    "et ces références, observe sous quelle plume, dans quel genre de texte et à quel moment ils apparaissent, et la manière dont ils sont mis en œuvre. "
    "Suivre leur fréquence et leurs emplois doit permettre de donner un contenu plus précis à la notion d'eschatologie, telle qu'elle se dessine dans "
    "les textes de l'époque.",
    "Le projet rassemble, édite et analyse des imprimés publiés en France pendant les guerres de Religion, libelles puis sermons, au moyen d'une chaîne "
    "de traitement ouverte et reproductible. Les textes transcrits et encodés sont mis à disposition avec les outils et les données qui permettent de "
    "vérifier, de prolonger ou de discuter les résultats.",
)


def logos() -> str:
    """Les deux institutions : leur logo s'il est dans static/logos/ (<nom>.svg ou .png), sinon leur nom."""
    out = []
    for nom, titre, url in INSTITUTIONS:
        f = next((f for x in ("svg", "png") if (f := ICI / "static" / "logos" / f"{nom}.{x}").exists()), None)
        out.append(f'<a href="{url}" class="{"logo" if f else "logo nom"}">' + (f'<img src="static/logos/{f.name}" alt="{esc(titre)}">' if f else esc(titre)) + "</a>")
    return '<div class="logos">' + "".join(out) + "</div>"


def page_accueil(corpus: dict[str, list[dict]]) -> str:
    cartes = []
    for nom, conf in CORPUS.items():
        livres = corpus.get(nom, [])
        if livres:
            annees = sorted(int(m["annee"]) for m in livres if str(m["annee"]).isdigit())
            span = f" · {annees[0]}–{annees[-1]}" if annees else ""
            cartes.append(f"""<a class="carte" href="{nom}/index.html">
  <h3>{esc(conf['titre'])}</h3><p>{esc(conf['presentation'])}</p>
  <p class="carte-chiffres">{totaux(livres)}{span}</p></a>""")
        else:
            cartes.append(f"""<a class="carte a-venir" href="{nom}/index.html">
  <h3>{esc(conf['titre'])}</h3><p>{esc(conf['presentation'])}</p>
  <p class="carte-chiffres">À venir</p></a>""")
    exemples = ", ".join(f'<a href="recherche.html?q={quote(q)}">{esc(q)}</a>' for q in ("jugement", "Antéchrist", "« fin du monde »"))
    return f"""
<div class="moities">
<section class="accroche">
  <h1>{MARQUE}</h1>
  <p class="sous-titre">{esc(TITRE.split(": ", 1)[1])}</p>
  <form class="champ-recherche" action="recherche.html" role="search">
    <input type="search" name="q" aria-label="Mots à chercher dans tous les textes" placeholder="Chercher dans les textes" autocomplete="off" autocapitalize="off" spellcheck="false">
    <button type="submit">Chercher</button>
  </form>
  <p class="aide">Par exemple : {exemples}.</p>
</section>
<section class="corpus">
  <h2 class="rubrique">Corpus</h2>
  <div class="cartes">{''.join(cartes)}</div>
</section>
</div>
<section class="presentation">
  <h2 class="rubrique">Le projet</h2>
  <div class="deux-colonnes">{"".join(f"<p>{esc(p)}</p>" for p in PRESENTATION)}</div>
  <div class="appel"><a class="bouton" href="{GITHUB}">{LOGO_GITHUB} Données et code sur GitHub</a>{logos()}</div>
</section>"""


def page_methode() -> str:
    etapes = [
        ("Sources", "Les exemplaires sont repérés dans l'Universal Short Title Catalogue (USTC) et les catalogues des bibliothèques, "
                    "puis lus directement sur leurs serveurs d'images. Les images ne sont pas recopiées : le fac-similé affiché "
                    "vient de la bibliothèque."),
        ("Mise en page", "Les zones de chaque page (titre, texte, titre courant, signature, ornement…) sont "
                         "détectées par D-FINE, entraîné sur les classes SegmOnto du projet LADaS ; les lignes par kraken."),
        ("Reconnaissance du texte", "Le texte est lu par kraken avec le modèle CATMuS, qui garde les graphies "
                                    "anciennes (ſ, u/v, i/j, tildes). Les lettrines sont lues à part."),
        ("Relecture de la transcription", "Un modèle de langue (Qwen3.5) signale les lignes probablement mal lues et propose une "
                               "correction. Une personne tranche ; pour une partie des textes, c'est un autre modèle, Claude, "
                               "qui relit les pages sur l'image."),
        ("Encodage TEI", "Les pages sont converties en TEI par LADAS2TEI, puis le texte est découpé en segments, "
                         "chacun sous deux formes : diplomatique (<orig>) et normalisée (<reg>)."),
        ("Normalisation", "La forme normalisée est produite par FreEMnorm (modèle M2M100) et comparée à celle que propose Qwen3.5. "
                          "Les passages douteux sont tranchés par une personne ou relus par Claude."),
    ]
    items = "".join(f"<li><h3>{esc(t)}</h3><p>{esc(d)}</p></li>" for t, d in etapes)
    depots = "".join(f'<li><a href="{GITHUB}/{d["depot"]}">{esc(d["nom"])}</a> : {esc(d["texte"])}</li>' for d in ref_web.DEPOTS)
    return f"""
<section class="colonne">
  <h1>Méthode</h1>
  <p class="chapeau">Les éditions sont produites par une chaîne de traitement, de l'image à la TEI. Des modèles
  proposent le texte ; il est ensuite contrôlé par une personne, ou seulement relu par un modèle.</p>
  <ol class="etapes">{items}</ol>
  <h2 class="rubrique">Ce qui est contrôlé</h2>
  <p>La colonne « Contrôlé » du catalogue et la notice de chaque texte disent où il en est :</p>
  <ul class="liste">
    <li><b>oui</b> : une personne a tranché les doutes de la transcription et de la normalisation ;</li>
    <li><b>en partie</b> : une personne a contrôlé la transcription, pas la normalisation ;</li>
    <li><b>non</b> : le texte a été relu par des modèles seulement.</li>
  </ul>
  <h2 class="rubrique">La forme normalisée</h2>
  <p>Elle rend le texte lisible aujourd'hui et permet d'y chercher un mot quelle que soit sa graphie. On ne change que
  l'orthographe : aucun mot n'est ajouté, retiré ou remplacé, et la langue de l'époque reste ce qu'elle est. Les majuscules
  sont celles de l'imprimé, sauf dans les noms de lieux, écrits comme aujourd'hui. Le latin suit l'usage scolaire : sans accents,
  avec i et j, u et v distingués.</p>
  <h2 class="rubrique">Lire une édition</h2>
  <ul class="liste">
    <li><b>Normalisé</b> : orthographe modernisée, pour la lecture et la recherche.</li>
    <li><b>Diplomatique</b> : le texte tel qu'imprimé, avec ses fins de ligne, ses abréviations et ses graphies.</li>
    <li>Au survol d'un passage normalisé, la forme diplomatique s'affiche.</li>
    <li>La case « Signaler l'incertain » marque les passages où les modèles ne sont pas d'accord.</li>
  </ul>
  <p>Les éditions (TEI et pages du site) sont publiées sous licence <a href="https://creativecommons.org/licenses/by/4.0/deed.fr" rel="license">Creative Commons Attribution 4.0 International (CC BY 4.0)</a>.</p>
  <h2 class="rubrique">Données à télécharger</h2>
  <ul class="liste">{depots}</ul>
</section>"""


def page_a_venir(nom: str) -> str:
    conf = CORPUS[nom]
    return f"""
<section class="colonne">
  <nav class="fil"><a href="../index.html">Accueil</a> › {esc(conf['titre'])}</nav>
  <h1>{esc(conf['titre'])}</h1>
  <p class="chapeau">{esc(conf['presentation'])}</p>
  <p>Les premières éditions seront publiées ici prochainement.</p>
</section>"""


MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def date_fr(iso: str) -> str:
    """2026-12-10 -> 10 décembre 2026."""
    try:
        a, m, j = iso[:10].split("-")
        return f"{int(j)} {MOIS[int(m) - 1]} {a}"
    except (ValueError, IndexError):
        return iso


def totaux(livres: list[dict]) -> str:
    """« 17 documents · 1 204 pages » (même texte que compter() dans static/catalogue.js)."""
    return f"{compter(len(livres), 'document')} · {compter(sum(m['pages'] for m in livres), 'page')}"


# contrôle par une personne : classe du badge, explication
ETATS = {
    "oui": ("oui", "Transcription et normalisation contrôlées par une personne"),
    "en partie": ("partie", "Transcription contrôlée par une personne ; normalisation relue par un modèle seulement"),
    "non": ("non", "Relu par des modèles seulement, pas encore contrôlé par une personne"),
}


def ordre(m: dict) -> tuple[str, str]:
    """Par année, les textes sans date à la fin, puis par titre."""
    return str(m["annee"]) or "9999", m["titre"]


def page_catalogue(nom: str, livres: list[dict]) -> str:
    conf = CORPUS[nom]
    lignes = []
    for m in sorted(livres, key=ordre):
        ustc = (f'<a href="https://www.ustc.ac.uk/editions/{esc(m["ustc"])}" target="_blank" rel="noopener">{esc(m["ustc"])}</a>'
                if m["ustc"] else '<span class="vide" title="Pas de notice USTC connue">—</span>')
        classe, info = ETATS[m["controle"]]
        qui = " · ".join(filter(None, ["; ".join(m["auteurs"]), ", ".join(filter(None, (m["lieu"], m["imprimeur"].rstrip(" ."))))]))
        lignes.append(f"""<tr>
  <td class="num">{esc(m['annee'])}</td>
  <td><a href="{esc(m['id'])}.html">{esc(m['titre'])}</a>{f'<span class="qui">{esc(qui)}</span>' if qui else ''}</td>
  <td class="num">{ustc}</td><td class="num">{m['pages']}</td><td><span class="badge {classe}" title="{info}">{m['controle']}</span></td>
  <td class="date" data-val="{esc(m['publie_le'])}"{f' title="mis à jour le {date_fr(m["maj_le"])}"' if m['maj_le'] else ''}>{date_fr(m['publie_le'])}</td></tr>""")
    return f"""
<section class="large">
  <nav class="fil"><a href="../index.html">Accueil</a> › {esc(conf['titre'])}</nav>
  <h1>{esc(conf['titre'])}</h1>
  <p class="chapeau">{esc(conf['presentation'])}</p>
  <div class="filtre">
    <input type="search" id="filtre" placeholder="Filtrer : titre, auteur, lieu, imprimeur, année, n° USTC" aria-label="Filtrer le catalogue" autocomplete="off" autocapitalize="off" spellcheck="false">
    <span id="compte" aria-live="polite">{totaux(livres)}</span>
  </div>
  <p class="aide" id="ailleurs">Ce champ filtre les titres. Pour chercher dans les textes : <a href="../recherche.html">Rechercher</a>.</p>
  <table class="catalogue" id="catalogue">
    <thead><tr>
      <th data-tri="num" class="num">Année</th><th data-tri="txt">Titre</th>
      <th data-tri="num" class="num">USTC</th><th data-tri="num" class="num">Pages</th><th data-tri="txt" title="Contrôlé par une personne : oui, en partie (la transcription), non">Contrôlé</th>
      <th data-tri="txt">Publication</th>
    </tr></thead>
    <tbody>{''.join(lignes)}</tbody>
  </table>
</section>"""


def notice(m: dict) -> str:
    """Notice repliée : l'édition ancienne, l'exemplaire, les autres reproductions."""
    def lien(url: str, texte: str) -> str:
        return f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(texte)}</a>' if url.startswith(("https://", "http://")) else esc(texte)

    def liste(entrees: list[dict]) -> str:
        return "<br>".join(lien(e["url"], e["texte"]) + ("" if e["sur"] else " (à vérifier)") for e in entrees)
    reperes = [lien(f"https://www.ustc.ac.uk/editions/{m['ustc']}", f"USTC {m['ustc']}") if m["ustc"] else "",
               lien(f"https://search.worldcat.org/title/{m['oclc']}", f"WorldCat {m['oclc']}") if m["oclc"] else ""]
    lignes = [
        ("Auteur", "<br>".join(map(esc, m["auteurs"]))),
        ("Adresse", esc(", ".join(filter(None, (m["lieu"], m["imprimeur"].rstrip(" ."), m["date"])))) if m["lieu"] or m["imprimeur"] else ""),
        ("Description", esc(m["etendue"])),
        ("Notices", " · ".join(filter(None, reperes))),
        ("Exemplaire", esc(m["exemplaire"])),
        ("Autres reproductions", liste(m["reproductions"])),
        ("Répertoires", liste(m["repertoires"])),
    ]
    if not any(v for k, v in lignes if k != "Adresse"):  # fichier publié avant la notice détaillée : rien de plus que l'en-tête
        return ""
    return ('<details class="notice"><summary>Notice</summary><dl>'
            + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in lignes if v) + "</dl></details>")


def page_texte(nom: str, m: dict, corps: str, pages: list[dict]) -> str:
    conf = CORPUS[nom]
    meta = [esc(m["annee"])] if m["annee"] else []
    if m["ustc"]:
        meta.append(f'<a href="https://www.ustc.ac.uk/editions/{esc(m["ustc"])}" target="_blank" rel="noopener">USTC {esc(m["ustc"])}</a>')
    if m["numerisation"]:
        meta.append(f'<a href="{esc(m["numerisation"])}" target="_blank" rel="noopener">Numérisation{" : " + esc(m["source"]) if m["source"] else ""}</a>')
    meta.append(f'<a href="tei/{esc(m["id"])}.xml" download>TEI</a>')
    if m["publie_le"]:
        meta.append(f"publié le {date_fr(m['publie_le'])}" + (f", mis à jour le {date_fr(m['maj_le'])}" if m["maj_le"] else ""))
    classe, info = ETATS[m["controle"]]
    return f"""
<section class="texte">
  <nav class="fil"><a href="../index.html">Accueil</a> › <a href="index.html">{esc(conf['titre'])}</a></nav>
  <h1 class="titre-texte">{esc(m['titre'])}</h1>
  <p class="meta">{' · '.join(meta)}</p>
  <p class="meta etat"><span class="badge {classe}">Contrôlé : {m['controle']}</span> {info}</p>
  {notice(m)}
  <div class="outils" role="toolbar">
    <div class="bascule" role="group" aria-label="Forme du texte">
      <button type="button" data-mode="reg" aria-pressed="true">Normalisé</button>
      <button type="button" data-mode="orig" aria-pressed="false">Diplomatique</button>
    </div>
    <label class="case"><input type="checkbox" id="incertain"> Signaler l'incertain</label>
    <label class="case"><input type="checkbox" id="voir-fac" checked> Fac-similé</label>
    <form class="ici" id="ici" role="search">
      <input type="search" id="ici-q" placeholder="Chercher dans ce texte" aria-label="Chercher dans ce texte" autocomplete="off" autocapitalize="off" spellcheck="false">
      <span id="ici-n" aria-live="polite"></span>
      <button type="button" id="ici-prec" aria-label="Résultat précédent" hidden>↑</button>
      <button type="submit" id="ici-suiv" aria-label="Résultat suivant" hidden>↓</button>
      <a id="ici-tous" href="../recherche.html" hidden title="Chercher la même chose dans tous les textes">tous les textes</a>
    </form>
  </div>
  <div class="lecture">
    <article class="edition mode-reg" id="edition">{corps}</article>
    <aside class="facsimile" id="facsimile">
      <div class="fac-collant">
        <div class="fac-nav">
          <button type="button" id="fac-prec" aria-label="Page précédente">‹</button>
          <span id="fac-n"></span>
          <button type="button" id="fac-suiv" aria-label="Page suivante">›</button>
        </div>
        <a id="fac-lien" target="_blank" rel="noopener" title="Ouvrir l'image en grand"><img id="fac-img" alt="Fac-similé de la page"></a>
        <p class="fac-source">Image : {esc(m['source'] or 'bibliothèque d’origine')} (IIIF)</p>
      </div>
    </aside>
  </div>
  <script type="application/json" id="pages">{json.dumps(pages, ensure_ascii=False)}</script>
</section>"""


# --------------------------------------------------------------------------- construction
def construire(sources: dict[str, Path], sortie: Path, essais=None) -> None:
    """essais : module qui ajoute des onglets à la page Explorer (« --essais »), pour relire en local."""
    if sortie.exists():
        shutil.rmtree(sortie)
    shutil.copytree(ICI / "static", sortie / "static", ignore=shutil.ignore_patterns(".*"))
    corpus: dict[str, list[dict]] = {}
    index: list[dict] = []
    citations: list[tuple[str, dict, dict]] = []
    relevees: list[tuple] = []
    plan: list[tuple[str, str]] = []  # adresses pour sitemap.xml

    def ecrire(page: str, titre: str, contenu: str, scripts=(), classe="", ici="", maj="", description="", donnees=None) -> None:
        f = sortie / page
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(gabarit(titre, "../" * page.count("/"), contenu, scripts, classe, ici, page, description, donnees), encoding="utf-8")
        plan.append((page, maj))

    for nom in CORPUS:  # tous les corpus du menu, même sans texte : le lien ne doit pas mener à une erreur 404
        catalogue, titre = f"{nom}/index.html", f"{CORPUS[nom]['titre']} — {PROJET}"
        fichiers = trouver_tei(sources[nom]) if nom in sources else []
        if not fichiers:
            if nom in sources:
                print(f"{nom} : aucune TEI dans {sources[nom]}", file=sys.stderr)
            ecrire(catalogue, titre, page_a_venir(nom), ici=catalogue, description=CORPUS[nom]["presentation"])
            continue
        (sortie / nom / "tei").mkdir(parents=True)
        livres = []
        for f in fichiers:
            root = etree.parse(str(f)).getroot()
            m = metadonnees(root, f)
            r = Rendu()
            corps = r.corps(root)
            ecrire(f"{nom}/{m['id']}.html", f"{m['titre']} — {PROJET}", page_texte(nom, m, corps, r.pages), ("commun.js", "texte.js"), "page-texte", catalogue,
                   m["maj_le"] or m["publie_le"], ref_web.description_texte(m), ref_web.texte(nom, m))
            shutil.copy(f, sortie / nom / "tei" / f"{m['id']}.xml")
            livres.append(m)
            index.append({"corpus": nom, "id": m["id"], "titre": m["titre"], "annee": m["annee"],
                          "auteur": "; ".join(m["auteurs"]), "phrases": phrases(root)})
            if essais:
                relevees.append((nom, m, *essais.relever(index[-1]["phrases"])))
            citations += [(nom, m, c) for c in references_bibliques(root)]
        corpus[nom] = livres
        ecrire(catalogue, titre, page_catalogue(nom, livres), ("commun.js", "catalogue.js"), "", catalogue,
               max((m["maj_le"] or m["publie_le"] for m in livres), default=""), CORPUS[nom]["presentation"])
        print(f"{nom} : {len(livres)} textes")
    tous = [m for l in corpus.values() for m in l]
    maj = max((m["maj_le"] or m["publie_le"] for m in tous), default="")
    annees = sorted(int(m["annee"]) for m in corpus.get("libelles", []) if str(m["annee"]).isdigit())
    ecrire("index.html", TITRE, page_accueil(corpus), (), "page-accueil", maj=maj, donnees=ref_web.accueil((annees[0], annees[-1]) if annees else None, maj))
    ecrire("methode.html", f"Méthode — {PROJET}", page_methode(), ici="methode.html",
           description="Comment les éditions sont faites, de l'image à la TEI : mise en page, reconnaissance du texte, relecture, normalisation. Données à télécharger.")
    ecrire("explorer.html", f"Explorer — {PROJET}", page_explorer(citations, len(tous), essais.groupes(relevees, abreger) if essais else ()),
           ("onglets.js", "bible.js"), "page-explorer", "explorer.html", maj, "Références bibliques relevées dans des libelles français du XVIe siècle, livre par livre et chapitre par chapitre, avec les passages.")
    (sortie / "bible.html").write_text(page_deplacee("explorer.html", f"Explorer — {PROJET}"), encoding="utf-8")
    index.sort(key=ordre)
    index_recherche.ecrire(sortie / "static" / "recherche", index, voisins.calculer([[p[2] for p in t["phrases"]] for t in index]))
    ecrire("recherche.html", f"Rechercher — {PROJET}", page_recherche(), ("commun.js", "recherche/livres.js", "recherche.js"), "page-recherche", "recherche.html",
           maj, "Chercher un mot ou une expression dans tous les textes, dans leur forme imprimée ou en orthographe moderne.")
    (sortie / "sitemap.xml").write_text(ref_web.plan(sorted(plan, key=lambda x: (x[0] != "index.html", x[0].count("/"), x[0]))), encoding="utf-8")
    (sortie / "robots.txt").write_text(ref_web.ROBOTS, encoding="utf-8")
    (sortie / ".nojekyll").write_text("", encoding="utf-8")
    print(f"{len(citations)} références bibliques ; site écrit dans {sortie}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", action="append", default=[], metavar="NOM=DOSSIER",
                    help="corpus à publier (répétable) ; par défaut, les dépôts voisins")
    ap.add_argument("--sortie", type=Path, default=ICI / "_site")
    ap.add_argument("--essais", action="store_true", help="ajoute les onglets à l'essai (essais.py, hors du dépôt) : pour relire en local")
    args = ap.parse_args()
    sources = {}
    for c in args.corpus:
        nom, _, dossier = c.partition("=")
        if nom not in CORPUS:
            ap.error(f"corpus inconnu : {nom} (connus : {', '.join(CORPUS)})")
        sources[nom] = Path(dossier)
    if not sources:
        for nom, conf in CORPUS.items():
            if trouver_tei(conf["dossier"]):
                sources[nom] = conf["dossier"]
            elif nom in PROTOTYPE and trouver_tei(PROTOTYPE[nom]):
                print(f"{nom} : dépôt du corpus vide, prototype construit avec les TEI de travail ({PROTOTYPE[nom]})",
                      file=sys.stderr)
                sources[nom] = PROTOTYPE[nom]
    construire(sources, args.sortie, importlib.import_module("essais") if args.essais else None)


if __name__ == "__main__":
    main()
