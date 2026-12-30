"""Pages à onglets (page Bible) : une liste à gauche, les passages de l'entrée choisie à droite. Sans JavaScript, tout est affiché à la suite
et la liste mène aux passages ; static/onglets.js n'en montre qu'une partie à la fois."""
from __future__ import annotations

import html


def esc(s) -> str:
    return html.escape(str(s or ""), quote=True)


def onglets(liste: list[tuple[str, str, str]]) -> str:
    """liste : (identifiant, titre, contenu)."""
    return ('<div class="onglets" role="tablist">' + "".join(f'<a role="tab" id="onglet-{i}" href="#{i}" aria-controls="{i}">{esc(t)}</a>' for i, t, _ in liste) + "</div>"
            + "".join(f'<section class="onglet" role="tabpanel" id="{i}" aria-labelledby="onglet-{i}">{c}</section>' for i, _, c in liste))


def liste_et_passages(groupes: list[tuple[str, list[dict]]], defaut: str = "") -> str:
    """groupes : (titre ou "", entrées) ; une entrée a id, nom, n (longueur de la barre), compte (court, dans la liste), detail (à droite, sous le nom), corps."""
    tous = [x for _, l in groupes for x in l]
    maximum = max([x["n"] for x in tous] or [1]) or 1
    choix = "".join((f'<li class="groupe">{esc(g)}</li>' if g else "") + "".join(
        f'<li><a href="#{esc(x["id"])}"><span class="nom">{esc(x["nom"])}</span><span class="barre"><span style="width:{100 * x["n"] / maximum:.1f}%"></span></span>'
        f'<span class="compte">{x["compte"]}</span></a></li>' for x in l) for g, l in groupes)
    volets = "".join(f'<section class="volet" id="{esc(x["id"])}"><h3>{esc(x["nom"])} <span class="n">{x["detail"]}</span></h3>{x["corps"]}</section>' for x in tous)
    return f'<div class="choisir" data-defaut="{esc(defaut or (tous[0]["id"] if tous else ""))}"><ul class="choix">{choix}</ul><div class="volets">{volets}</div></div>'
