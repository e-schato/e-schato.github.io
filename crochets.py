"""Date et auteurs que la page de titre n'imprime pas : montrés entre crochets, [1589], [Touchard, Jean] (règle du 2027-01-01).

La TEI les met dans <supplied>, dans la description de l'édition. « annee » et « auteurs » restent sans crochets dans les données
(tri, filtres, moteurs de recherche) ; tout ce qui s'affiche passe par annee() et auteurs()."""
SUPPLIED = "{http://www.tei-c.org/ns/1.0}supplied"


def entoure(el, texte: str) -> str:
    return f"[{texte}]" if texte and el is not None and next(el.iter(SUPPLIED), None) is not None else texte


def annee(m: dict) -> str:
    return f"[{m['annee']}]" if m["annee"] and m.get("annee_restituee") else str(m["annee"] or "")


def auteurs(m: dict) -> list[str]:
    return m.get("auteurs_affiches") or m["auteurs"]
