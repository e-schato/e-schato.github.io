# e-schato — site

Site du projet **e-schato** (eschatologie et présence de l'Apocalypse dans les textes du XVIe siècle) : éditions numériques des corpus, produites à partir des fichiers TEI.

Le site est statique, sans framework : un script Python (`construire.py`) transforme les TEI en pages HTML, avec une feuille de style et quelques petits scripts (`static/`).

## Pages

- **Accueil** : la recherche dans tous les textes à gauche, les corpus à droite, puis la présentation du projet. Le menu suit `CORPUS` (en haut de `construire.py`) : un corpus encore vide y mène à une page « à venir ».
- **Méthode** : la chaîne de traitement, de l'image à la TEI.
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

Éditions (TEI et pages) sous licence CC BY 4.0. Les fac-similés restent diffusés par les bibliothèques, à leurs conditions.

## À compléter

Présentation scientifique, équipe, institution, manière de citer, conventions de normalisation, liens vers les dépôts (chaîne, corpus, données d'entraînement).

## Recherche

`recherche.html` cherche dans tous les textes, dans le navigateur (pas de serveur). `index_recherche.py` écrit un index découpé
dans `static/recherche/` : un fichier par début de mot (deux lettres) et un par texte. Le navigateur ne charge que les
morceaux dont la question a besoin.

- Mots entiers ; `prophet*`, ou la case « Mots qui commencent ainsi », pour un début de mot.
- Plusieurs mots : les phrases qui les ont tous. « Expression » entre guillemets : les mots à la suite.
- Majuscules, accents et graphies anciennes ne comptent pas (ſ = s, u = v, i = j, & = et). La table `EQUIV` est la même dans
  `index_recherche.py` et `static/commun.js` ; un test compare les deux.
- Options : années, forme du texte, tri, affichage des deux formes. Tout est dans l'adresse de la page, qui peut donc se partager.
- Un résultat ouvre le texte sur la phrase, et la recherche continue dans la page (`<id>.html?vue=orig&q=<mots>#<xml:id>`).

Tests : `python -m pytest -q`.
