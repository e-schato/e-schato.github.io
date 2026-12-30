# e-Schato — site

Site du projet [**e-Schato: Eschatologie dans les textes du XVIe siècle**](https://e-schato.github.io) : éditions numériques des corpus, produites à partir des fichiers TEI.

Le site est statique, sans framework : un script Python (`construire.py`) transforme les TEI en pages HTML, avec une feuille de style et quelques petits scripts (`static/`).

## Pages

- **Accueil** : la recherche dans tous les textes à gauche, les corpus à droite, puis la présentation du projet. Le menu suit `CORPUS` (en haut de `construire.py`) : un corpus encore vide y mène à une page « à venir ».
- **Explorer** : les références bibliques relevées dans les textes, livre par livre et chapitre par chapitre, un onglet par Testament (voir plus bas). Cinq autres onglets sont à l'essai : figures bibliques, lexique, les deux dimensions, dans le temps, textes. Les mots cherchés pour chaque thème sont dans `themes.py`, et la page les affiche.
- **Méthode** : la chaîne de traitement, de l'image à la TEI, et les dépôts de données.
- **Catalogue** de chaque corpus : année, titre, auteur, imprimeur, n° USTC, nombre de pages, contrôle (oui, en partie, non). Le tableau se filtre et se trie.
- **Édition** de chaque texte :
  - texte **normalisé** ou **diplomatique** ;
  - fac-similé IIIF chargé depuis la bibliothèque d'origine et synchronisé avec la lecture ;
  - normalisations incertaines signalées à la demande ;
  - forme diplomatique au survol ;
  - recherche dans la page ;
  - notice : auteur, imprimeur, exemplaire, autres reproductions ;
  - TEI téléchargeable.

## Identifiants

Chaque texte a un identifiant public, qui sert de nom à son fichier TEI et d'adresse à sa page : `ustc-<n°>` (notice de l'Universal Short Title Catalogue) ou, pour un texte absent de l'USTC, `eschato-<NNNN>`. Exemple : `libelles/ustc-10933.html`. Le bouton « Publier » du tableau de bord de la chaîne attribue l'identifiant, qui ne change plus ensuite. Le prototype construit avec les TEI de travail utilise encore les identifiants des numérisations (Internet Archive, BSB).

## Construire

```bash
pip install -r requirements.txt
python construire.py                                          # corpus des dépôts voisins (../corpus-libelles/tei)
python construire.py --corpus libelles=chemin/vers/tei        # ou un dossier précis
python -m http.server 8770 --directory _site                  # puis http://localhost:8770
```

Tant que le dépôt du corpus est vide, `construire.py` prend les TEI du dossier de travail (`../travail/output`) : c'est le prototype. Les TEI de travail contiennent encore des champs internes (note de l'Excel, lien de secours, « Document de travail non publié »). Un site construit ainsi ne doit pas être mis en ligne.

## Publication

`.github/workflows/pages.yml` construit le site sur GitHub à chaque modification et le publie sur GitHub Pages. Il récupère d'abord les TEI du dépôt `corpus-libelles` de la même organisation.

Pour l'activer, aller dans *Settings → Pages → Source* et choisir « GitHub Actions ». Un dépôt de corpus peut relancer la publication en envoyant un événement `repository_dispatch` de type `corpus-mis-a-jour`.

## Ajouter un corpus

1. Ajouter une entrée dans `CORPUS`, en haut de `construire.py` : dossier, titre, présentation.
2. Ajouter une étape de récupération dans le workflow.
3. Ajouter l'option `--corpus` correspondante.

## Licence

Éditions (TEI et pages) sous licence CC BY 4.0. Les fac-similés restent diffusés par les bibliothèques, à leurs conditions. Les logos des institutions (`static/logos/`) ne sont pas couverts par cette licence.

## À compléter

Manière de citer.

## Moteurs de recherche

`referencement.py` écrit, pour chaque page, sa description, son adresse et des données structurées ([schema.org](https://schema.org), JSON-LD) : le projet, chaque texte, et
les dépôts de données (`DEPOTS`), que [Google Dataset Search](https://datasetsearch.research.google.com) peut ainsi trouver. Il écrit aussi `sitemap.xml` et `robots.txt`.
Le code de la Search Console se met dans la constante `GOOGLE`.

## Références bibliques

`references.py` les repère dans la forme imprimée (« Matth. 24 », « 1. Cor. 6. v. 15 », « au septiesme chapitre d'Osee ») et ne garde que celles dont le chapitre existe.
Les abréviations qui servent aussi au droit ou à l'histoire ne comptent que si le contexte est biblique. Les exemples de `tests/test_references.py` viennent des textes.

## Recherche

`recherche.html` cherche dans tous les textes, dans le navigateur (pas de serveur). `index_recherche.py` écrit un index découpé
dans `static/recherche/` : un fichier par début de mot (deux lettres) et un par texte. Le navigateur ne charge que les
morceaux dont la question a besoin.

- Mots entiers ; `prophet*`, ou la case « Mots qui commencent ainsi », pour un début de mot.
- Plusieurs mots : les phrases qui les ont tous. « Expression » entre guillemets : les mots à la suite.
- Majuscules, accents et graphies anciennes ne comptent pas (ſ = s, u = v, i = j, & = et). La table `EQUIV` est la même dans
  `index_recherche.py` et `static/commun.js` ; un test compare les deux.
- Options : années, forme du texte, tri, affichage des deux formes. Tout est dans l'adresse de la page, qui peut donc se partager.
- « Élargir à des mots d'emploi proche » : des mots qui ont les mêmes voisins dans les phrases du corpus (« fléau » : verge, ire, punir…). `voisins.py` les calcule
  à chaque construction, sur les textes eux-mêmes : compte des mots voisins, information mutuelle, réduction de dimensions. Aucun modèle extérieur.
- Un résultat ouvre le texte sur la phrase, et la recherche continue dans la page (`<id>.html?vue=orig&q=<mots>#<xml:id>`).

Tests : `python -m pytest -q`.
