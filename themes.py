"""Page Explorer : le lexique des derniers temps et les figures bibliques, relevés dans le texte normalisé.

Listes proposées par Claude le 2026-12-30, à relire par l'équipe : c'est ici qu'on les change. Toutes relues par Lorenzo le 2026-12-31
(deux envois) : ses retraits (paradis et salut de l'âme, résurrection) et ses ajouts sont pris tels quels, même là où l'avis de départ était réservé (peste, abîme, main de Dieu).

THEMES suit la question du projet : la fin collective de l'histoire d'un côté, la mort de chacun et le compte qu'il rend à Dieu de l'autre, et entre les deux les
signes et les châtiments. Un thème est une suite d'expressions : (ce qui est affiché, motif), le motif étant cherché dans la forme pliée
(index_recherche.plier : minuscules, sans accents, u = v, i = j). On préfère manquer un passage qu'en prendre un faux : LAISSE dit, pour chaque
thème, ce qu'on n'a pas pris et pourquoi."""
from __future__ import annotations

import html
import re
from collections import Counter
from urllib.parse import quote

import crochets
import onglets
from references import plier_carte

A, B, C = "La fin de tous", "La fin de chacun", "Signes et châtiments"
DIEU = r"(?:de dieu|du seigneur|diuine?|du ciel|de l'eternel|du tout ?puissant)"
MONDE = r"(?:du|de ce|des) (?:monde|siecles?|uniuers)"
THEMES = [
    ("derniers-temps", A, "Derniers temps", [
        ("derniers jours", r"(?:(?<!ces )|(?<=en ces )|(?<=es ces ))(?<!mes )(?<!ses )(?<!leurs )(?<!uos )derniers iours"),
        ("derniers temps", r"derniers? temps"), ("derniers siècles", r"derniers siecles"), ("dernier âge", r"derniers ages|dernier age"),
        ("fin des temps, fin des siècles", r"fin des (?:temps|siecles)"), ("dernières heures du monde", r"dernieres heures du monde"),
        ("ce misérable temps, temps calamiteux", r"(?:miserable|malheureux|calamiteux|corrompu) (?:temps|siecle)|(?:temps|siecle) (?:si |tant |tres-?)?(?:miserable|calamiteux|corrompu|depraue|malheureux)"),
        ("siècle à venir, siècle futur", r"siecle (?:a uenir|futur)|monde a uenir")]),
    ("fin-du-monde", A, "Fin du monde", [
        ("fin du monde, du siècle, de l'univers", rf"fin {MONDE}"), ("consommation du monde", rf"consommation {MONDE}"), ("ruine du monde", rf"ruine {MONDE}"),
        ("embrasement du monde", rf"embrasement {MONDE}"), ("dissolution du monde", rf"dissolution {MONDE}"), ("le monde prend fin", r"monde (?:prend|prendra|prenne) fin")]),
    ("jugement-dernier", A, "Jugement dernier", [
        ("dernier jugement, jugement dernier ou final", r"dernier iugement|iugement (?:dernier|final)"), ("jugement général, universel", r"iugement (?:general|uniuersel)"),
        ("jour du jugement", r"iour du (?:grand |dernier )?iugement"), ("grand jour du Seigneur", r"grand iour du seigneur"),
        ("juge des vivants et des morts", r"iuge(?:r)? (?:des|les) uiuants"),
        ("au dernier jour", r"(?:au|le) dernier iour(?! (?:de |d'|du |des |dudit))"),
        ("jour de la vengeance", r"iour de (?:la |son )?(?:uengeance|ire|fureur)")]),
    ("antechrist", A, "Antéchrist", [("Antéchrist", r"antechrists?"), ("fils de perdition", r"fils de perdition"), ("homme de péché", r"homme de peche"),
        ("faux prophètes", r"faux[- ]prophetes?")]),
    ("apocalypse", A, "Apocalypse, la Bête, Gog et Magog", [
        ("Apocalypse", r"apocalypse"), ("Gog, Magog", r"gog|magog"), ("grande paillarde, prostituée, Babylone", r"grande (?:paillarde|babylone|prostituee)|paillarde de babylone"),
        ("Bête romaine, de l'Apocalypse, à sept têtes", r"bete (?:romaine|de l'apocalypse|a sept tetes)"),
        ("Babylone", r"babylone"),
        ("dragon", r"dragons?"),
        ("cité céleste", r"ierusalem celeste|celeste ierusalem|cite celeste")]),
    ("prophetie", A, "Prophéties et prédictions", [("prophétie", r"propheties?"), ("prophétiser", r"prophetise[a-z]*"), ("prédiction", r"predictions?"),
        ("pronostic, pronostiquer", r"pronosti[a-z]*|prognosti[a-z]*"),
        ("révélation", r"reuelations?")]),
    ("signes", C, "Signes et prodiges", [
        ("prodige", r"prodiges?"), ("présages (au pluriel)", r"presages"), ("comète", r"cometes?"), ("éclipse", r"eclipses?"),
        ("signes du ciel, du soleil, de la lune", r"signes? (?:du|au|en|dans le) (?:ciel|soleil|lune)"), ("enfants monstrueux", r"enfants? monstrueux"),
        ("miracle", r"miracles?|miraculeu[a-z]*")]),
    ("ire", C, "Colère et jugement de Dieu", [
        ("ire de Dieu", rf"ire {DIEU}"), ("courroux de Dieu", rf"courroux {DIEU}"), ("fureur de Dieu", rf"fureur {DIEU}"), ("vengeance de Dieu", rf"uengeance {DIEU}"),
        ("jugement de Dieu", rf"iugements? {DIEU}"), ("Dieu irrité, courroucé", r"dieu (?:est )?(?:irrite|courrouce)"),
        ("justice de Dieu", r"iustice (?:de dieu|diuine)"), ("punition de Dieu", r"punitions? (?:de dieu|diuines?)"),
        ("Dieu punit, châtie", r"dieu (?:nous |les |le |leur |uous |en )?(?:punit|punira|chatie|chatiera|uenge|uengera|afflige|a puni|a chatie)"),
        ("main de Dieu, doigt de Dieu", r"(?:main|bras|doigt) de dieu"), ("malédiction de Dieu", r"maledictions? (?:de dieu|du seigneur|diuine)")]),
    ("fleaux", C, "Fléaux et verges de Dieu", [("fléau", r"fleaux?"), ("verge de Dieu", rf"uerges? {DIEU}"), ("déluge", r"deluge"), ("feu du ciel", r"feu du ciel"),
        ("peste", r"pestes?"), ("famine", r"famines?"), ("guerre, peste et famine ensemble", r"(?:guerre|peste|famine),? (?:la |et |et la )?(?:guerre|peste|famine)"),
        ("châtiment", r"chatiments?")]),
    ("bien-mourir", B, "Mourir en chrétien", [
        ("heure de la mort", r"heure de (?:la|sa|leur|notre|ma) mort"), ("bien mourir", r"bien mourir"),
        ("rendre le dernier soupir", r"(?:rend[a-z]*|iet[a-z]+) (?:le |son |leur )?dernier soupir"), ("rendre l'âme, l'esprit", r"rend(?:it|re) l'(?:ame|esprit)"),
        ("recommander son âme", r"recommand[a-z]+ (?:son|mon|leur) ame"),
        ("crainte de la mort", r"crain[a-z]* (?:de )?(?:la )?mort")]),
    ("rendre-compte", B, "Répondre devant Dieu", [
        ("rendre compte ou raison à Dieu", r"(?:rendre|rendra|rendrons|rendrez) (?:compte|raison) (?:a|deuant) dieu"),
        ("tribunal de Dieu, du Christ", r"(?:tribunal|siege iudicial) (?:de|du) (?:dieu|christ|seigneur|iesus)"),
        ("comparaître devant Dieu", r"comparaitre deuant (?:dieu|le (?:grand )?iuge)")]),
    ("enfer", B, "Enfer et damnation", [("enfer", r"enfers?"), ("damnation, damné", r"damnations?|damnes?"), ("peine éternelle", r"peines? eternelles?"),
                                        ("feu éternel", r"feu eternel"), ("purgatoire", r"purgatoire"),
        ("mort éternelle", r"mort eternelle"), ("perdition", r"perdition"), ("se damner, damner", r"damner|se damne[a-z]*"),
        ("perdre son âme", r"(?:perdre|perte|perdent|perdu) (?:de )?(?:son|leurs?|nos|uos|l'|les) ?ames?"), ("abîme", r"abimes?|abysmes?"), ("géhenne", r"gehennes?")]),
]
LAISSE = {  # ce que chaque thème ne prend pas, et pourquoi : affiché avec la liste
    "derniers-temps": "« ses derniers jours » (la fin d'une vie), « ces derniers jours » sans « en » (récemment), « le dernier jour d'avril ».",
    "fin-du-monde": "rien ; mais « jusqu'à la fin du monde » veut souvent dire « pour toujours ».",
    "jugement-dernier": "« jugement » seul, le plus souvent celui d'une cour ; « le dernier jour » suivi d'une date ; « juste juge ».",
    "prophetie": "« prophète », qui désigne le plus souvent un livre de la Bible ou son auteur ; « vision », souvent celle de Dieu au paradis ; « oracle », surtout l'Antiquité.",
    "signes": "« monstre », presque toujours une injure ; « présage » au singulier ; « tremblement de terre » ; « foudre », « astre », souvent des images.",
    "ire": "« indignation de Dieu », parfois la formule finale des bulles ; « apaiser Dieu ».",
    "bien-mourir": "« jusqu'au dernier soupir », qui dit la fidélité ; « dernières paroles » ; « trépas », simple mot pour la mort.",
    "rendre-compte": "« répondre devant Dieu » ; « devant la face de Dieu » ; « prendre Dieu à témoin », une formule de serment.",
}
FIGURES = [
    ("Prophètes et témoins de la fin", [("Daniel", r"daniel"), ("Ézéchiel", r"ezechiel"), ("Élie", r"elie"), ("Énoch", r"enoch"), ("Jérémie", r"ieremie"), ("Isaïe", r"isaie|esaie"),
                                        ("Jonas et Ninive", r"ionas|niniue|niniuites?"), ("Jean-Baptiste", r"iean[- ]baptiste(?! d[eu] )"),
                                        ("Élisée", r"elisee"), ("Samuel", r"samuel")]),
    ("Tyrans et persécuteurs", [("Pharaon", r"pharaon"), ("Nabuchodonosor", r"nabuchodonosor"), ("Antiochus", r"antiochus"), ("Achab", r"achab"), ("Jézabel", r"iezabel"), ("Hérode", r"herodes?"),
                                ("Saül", r"saul"), ("Aman", r"aman"), ("Holopherne", r"holophernes?"), ("Sennachérib", r"sennacherib"), ("Jéroboam", r"ieroboam"), ("Roboam", r"roboam"),
                                ("Goliath et les Philistins", r"goliath?|philistins?"), ("Amalec et les Amalécites", r"amalec[a-z]*"), ("Églon et Aod", r"eglon|ahod|aiod"), ("Sédécias", r"sedecias"), ("Pilate et Caïphe", r"pilate|caiphe"), ("Naboth", r"naboth")]),
    ("Traîtres et rebelles", [("Judas", r"iudas(?! mac)"), ("Absalon", r"absalon"), ("Caïn", r"cain"), ("Coré, Dathan et Abiron", r"core,? dathan|dathan|abiron"),
                                ("Achitophel", r"achitophel|architophel"), ("Joab", r"ioab"), ("Simon le Magicien", r"simon (?:le )?mag[a-z]*"), ("Ananie et Saphire", r"ananie|ananias|saphira?")]),
    ("Libérateurs", [("Moïse", r"moise"), ("Judith", r"iudith"), ("Esther et Mardochée", r"esther|mardochee"), ("Gédéon", r"gedeon"), ("Les Maccabées", r"mac(?:h|c)?abees?|mathathias"), ("Samson", r"samson"),
                                ("Josué", r"iosue"), ("Jéhu", r"iehu"), ("Phinées", r"phinees?"), ("Débora et Jaël", r"debora|iahel|iael|sisara")]),
    ("Villes et peuples châtiés", [("Sodome et Gomorrhe", r"sodome|gomorrhe"), ("Noé et le Déluge", r"noe"), ("Babylone", r"babylone"), ("Loth", r"(?<!fils de )loth?"),
                                ("Égypte", r"egypte"), ("Babel et Nemrod", r"babel|nemrod"), ("Baal et le veau d'or", r"baal|baalim|ueau d'or")]),
    ("Rois et patriarches", [("Abel", r"abel")]),
]


def esc(s) -> str:
    return html.escape(str(s or ""), quote=True)


def _rx(motif: str):
    return re.compile(rf"(?<![a-z0-9])(?:{motif})(?![a-z0-9])")


_THEMES = [(k, _rx("|".join(m for _, m in l))) for k, _, _, l in THEMES]
_FIGURES = [(nom, _rx(m)) for _, l in FIGURES for nom, m in l]
_TOUT = _rx("|".join(m for *_, l in THEMES for _, m in l)), _rx("|".join(m for _, l in FIGURES for _, m in l))


def relever(phrases: list[tuple[str, str, str, str]]) -> tuple[list[dict], int]:
    """(passages, nombre de mots) d'un texte. phrases : (xml:id, page, normalisé, imprimé)."""
    out, mots = [], 0
    for sid, page, reg, _ in phrases:
        mots += len(reg.split())
        p, carte = plier_carte(reg)
        for tout, liste in zip(_TOUT, (_THEMES, _FIGURES)):
            if not tout.search(p):
                continue
            for cle, rx in liste:
                for m in rx.finditer(p):
                    a, b = carte[m.start()], carte[m.end() - 1] + 1
                    if liste is _FIGURES and not reg[a].isupper():  # « aman », « lot », « cain » : des mots, pas des noms
                        continue
                    out.append({"cle": cle, "id": sid, "page": page, "texte": reg, "de": a, "a": b, "forme": m.group(0)})
    return out, mots


def _extrait(x: dict) -> str:
    t, a, b = x["texte"], x["de"], x["a"]
    d, f = (t.rfind(" ", 0, max(0, a - 120)) + 1 if a > 130 else 0), (t.find(" ", b + 120) if len(t) > b + 130 else -1)
    f = f if f > 0 else len(t)
    return ("… " if d else "") + f"{esc(t[d:a])}<mark>{esc(t[a:b])}</mark>{esc(t[b:f])}" + (" …" if f < len(t) else "")


def groupes(relevees: list[tuple[str, dict, list[dict], int]], abreger) -> list[tuple]:
    """Groupes d'onglets de plus (onglets.onglets) : les figures avec la Bible, puis la fin des temps. relevees : (corpus, métadonnées, passages, mots) de chaque texte."""
    par_cle: dict[str, list] = {}
    for nom, m, xs, _ in relevees:
        for x in xs:
            par_cle.setdefault(x["cle"], []).append((nom, m, x))
    presents = {m["id"]: {x["cle"] for x in xs} for _, m, xs, _ in relevees}
    groupe, cherche = {k: g for k, g, _, _ in THEMES}, {k: l for k, _, _, l in THEMES}

    def a_un(i: str, g: str) -> bool:
        return any(groupe.get(k) == g for k in presents[i])

    def passages(cle: str) -> str:
        return "".join(
            f'<li data-annee="{esc(m["annee"])}" data-t="{esc(m["id"])}"><a href="{nom}/{esc(m["id"])}.html#{quote(x["id"])}">{_extrait(x)}</a>'
            f'<span class="res-page">{esc(crochets.annee(m) or "sans date")} · {esc(abreger(m["titre"]))}{", p. " + esc(x["page"]) if x["page"] else ""}</span></li>'
            for nom, m, x in sorted(par_cle.get(cle, []), key=lambda c: (str(c[1]["annee"]) or "9999", c[1]["titre"])))

    def entree(cle: str, nom: str, ident: str) -> dict:
        l = par_cle.get(cle, [])
        k = len({m["id"] for _, m, _ in l})
        formes = " · ".join(f"{esc(f)} {n}" for f, n in Counter(x["texte"][x["de"]:x["a"]].lower() for _, _, x in l).most_common(8))
        return {"id": ident, "nom": nom, "n": k, "compte": k, "detail": f'{len(l)} passage{"s" if len(l) > 1 else ""} dans {k} texte{"s" if k > 1 else ""}',
                "corps": (f'<p class="cherche"><b>Cherché :</b> {esc(" ; ".join(t for t, _ in cherche[cle]))}.</p>' if cle in cherche else "")
                + (f'<p class="cherche"><b>Laissé de côté :</b> {esc(LAISSE[cle])}</p>' if cle in LAISSE else "")
                + (f'<p class="formes"><b>Trouvé :</b> {formes}</p>' if formes else "") + f"<ol>{passages(cle)}</ol>"}
    lexique = onglets.liste_et_passages([(g, [entree(k, nom, k) for k, gg, nom, _ in THEMES if gg == g]) for g in (A, C, B)])
    figures = onglets.liste_et_passages([(titre, [entree(nom, nom, "fig-" + re.sub(r"\W+", "-", nom)) for nom, _ in l if nom in par_cle]) for titre, l in FIGURES])
    # les deux dimensions se recoupent-elles ?
    ids = list(presents)
    croix = Counter((a_un(i, A), a_un(i, B)) for i in ids)
    n = len(ids) or 1

    def case(a: bool, b: bool) -> str:
        return f'<td><b>{croix[a, b]}</b><span>{100 * croix[a, b] / n:.0f} %</span></td>'
    # périodes de cinq ans : part des textes où le thème paraît
    annees = {m["id"]: int(m["annee"]) for _, m, _, _ in relevees if str(m["annee"]).isdigit()}
    periodes = sorted({y - y % 5 for y in annees.values()})
    par_periode = {p: [i for i, y in annees.items() if y - y % 5 == p] for p in periodes}
    chaleur = "".join(
        f'<tr><th scope="row"><a href="#{k}">{esc(nom)}</a></th>' + "".join(
            (lambda part: f'<td style="--p:{part:.2f}" title="{esc(nom)}, {p}-{p + 4} : {sum(k in presents[i] for i in par_periode[p])} textes sur {len(par_periode[p])}">{100 * part:.0f}</td>')(
                sum(k in presents[i] for i in par_periode[p]) / len(par_periode[p])) for p in periodes) + "</tr>"
        for k, _, nom, _ in THEMES)
    # textes où ces thèmes sont les plus denses (au moins 500 mots, trois thèmes)
    rang = []
    for nom, m, xs, mots in relevees:
        c = Counter(x["cle"] for x in xs if x["cle"] in groupe)
        if mots >= 500 and len(c) >= 3:
            rang.append((1000 * sum(c.values()) / mots, nom, m, c, mots))
    rang.sort(key=lambda r: (-r[0], r[2]["id"]))
    entete = "".join(f'<th scope="col"><a href="#{k}"><span>{esc(t)}</span></a></th>' for k, _, t, _ in THEMES)
    lignes = "".join(
        f'<tr><th scope="row"><a href="{nom}/{esc(m["id"])}.html">{esc(abreger(m["titre"], 60))}</a> <span class="n">{esc(crochets.annee(m))}</span></th><td class="dens">{d:.1f}</td>'
        + "".join(f'<td class="pt" title="{esc(t)} : {c[k]}">{f"<i style={chr(34)}--t:{min(1, (1000 * c[k] / mots) / 3):.2f}{chr(34)}></i>" if c[k] else ""}</td>' for k, _, t, _ in THEMES) + "</tr>"
        for d, nom, m, c, mots in rang[:40])
    periodes_th = "".join(f'<th scope="col">{p}-{(p + 4) % 100:02d}<small>{len(par_periode[p])} textes</small></th>' for p in periodes)
    dimensions = f"""
  {onglets.encart(f"Les textes qui parlent de la fin de l'histoire sont-ils aussi ceux qui parlent de la mort de chacun et de l'enfer? Un texte est compté dès qu'on y trouve "
                  f"une expression de la liste, sur {n} textes. Un texte long a plus de chances d'en contenir : à lire avec l'onglet « Par texte ». Deux éditions d'un même texte comptent pour deux.")}
  <table class="croix"><thead><tr><td></td><th scope="col">parlent de la fin de chacun<br><small>mort chrétienne, réponse devant Dieu, enfer</small></th><th scope="col">n'en parlent pas</th></tr></thead>
    <tbody><tr><th scope="row">parlent de la fin de tous<br><small>derniers temps, Jugement, Antéchrist, prophéties</small></th>{case(True, True)}{case(True, False)}</tr>
    <tr><th scope="row">n'en parlent pas</th>{case(False, True)}{case(False, False)}</tr></tbody></table>"""
    temps = f"""
  {onglets.encart("Quand parle-t-on de chaque thème? Part des textes de chaque période où il paraît, en pour cent.")}
  <div class="defile"><table class="chaleur"><thead><tr><td></td>{periodes_th}</tr></thead><tbody>{chaleur}</tbody></table></div>"""
    textes = f"""
  {onglets.encart("Quels textes en parlent le plus? Nombre de passages pour mille mots, dans les textes d'au moins 500 mots qui touchent à trois thèmes ou plus.")}
  <div class="defile"><table class="profils"><thead><tr><td></td><th scope="col" class="dens"><span>pour mille mots</span></th>{entete}</tr></thead><tbody>{lignes}</tbody></table></div>"""
    figures = onglets.encart("À qui compare-t-on les princes, les hérétiques, les ligueurs? Les noms sont relevés partout, dans l'histoire sainte comme dans la polémique.") + figures
    lexique = onglets.encart("Avec quels mots les textes parlent-ils de la fin? Chaque thème dit les expressions cherchées, et celles qu'il laisse de côté.") + lexique
    return [(onglets.FONTIUM, [("figures", "Figures bibliques", figures)], "", ""),
            (onglets.ANALYTICUS, [("lexique", "Lexique", lexique), ("temps", "Évolution", temps), ("textes", "Par texte", textes),
                                  ("dimensions", "Fin de tous, fin de chacun", dimensions)], "", "")]
