"""Mots d'emploi proche, calculés sur le corpus lui-même (rien n'est téléchargé, aucun modèle extérieur).

Deux mots sont proches quand ils ont les mêmes voisins dans les phrases : « peste » et « famine », « ire » et « courroux ».
Méthode (Levy et Goldberg, 2014) : compte des mots qui se suivent à dix mots près, information mutuelle positive (PPMI),
réduite à 200 dimensions (SVD), puis cosinus. Les réglages sont fixes et le calcul est déterministe : même corpus, mêmes voisins."""
from __future__ import annotations

import re
from collections import Counter

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import svds

from index_recherche import mots

FENETRE, DIMENSIONS, LISSAGE = 10, 200, 0.75
MIN_MOT, MIN_VOISIN, MIN_CONTEXTE = 15, 15, 5  # occurrences pour avoir des voisins, pour en être un, pour servir de contexte
NOMBRE, SEUIL = 12, 0.35
ROMAIN = re.compile("[iuxlcdm]+")  # « lxxix », et « il », « lui »…
OUTILS = 150  # les mots les plus fréquents (le, de, que…) : ni voisins ni contexte, sauf ceux qui portent du sens
PLEINS = set("""roi prince uille religion royaume france seigneur catholique dieu peuple maieste homme temps iour eglise guerre pays suiet
lieu ennemi mort bon cause bonne arme conseil saint cour iustice droit paix force maison honneur raison uie monde mal lettre heretique
foi couronne coeur grace terre peine pere fils frere""".split())


def singuliers(n: Counter) -> dict[str, str]:
    """« prodiges » compte avec « prodige » : chaque mot en -s ou -x -> sa forme sans la marque, si elle est employée aussi
    (« temps » reste « temps » : « temp » n'est qu'une abréviation)."""
    return {m: m[:-1] for m in n if len(m) > 4 and m[-1] in "sx" and m[-2] != "s" and n.get(m[:-1], 0) > n[m] / 50}


def calculer(textes: list[list[str]]) -> dict[str, list[tuple[str, float]]]:
    """textes : phrases normalisées de chaque texte. Rend {mot plié (au singulier): [(voisin plié, cosinus)]}."""
    suites = [[m for m, _ in mots(p)] for t in textes for p in t]
    n = Counter(m for s in suites for m in s)
    un = singuliers(n)
    suites = [[un.get(m, m) for m in s] for s in suites]
    n = Counter(m for s in suites for m in s)
    outils = {m for m, _ in n.most_common(OUTILS) if m not in PLEINS} | {m for m in n if len(m) < 3 or m[0].isdigit() or ROMAIN.fullmatch(m)}
    gardes = sorted((m for m in n if n[m] >= MIN_CONTEXTE and m not in outils), key=lambda m: (-n[m], m))
    if len(gardes) < 8:
        return {}
    num = {m: i for i, m in enumerate(gardes)}
    ids = np.array([num.get(m, -1) for s in suites for m in s], dtype=np.int64)
    phrase = np.repeat(np.arange(len(suites)), [len(s) for s in suites])
    V = len(gardes)
    M = sp.csr_matrix((V, V))
    for d in range(1, FENETRE + 1):  # mots à d places l'un de l'autre, dans la même phrase
        a, b = ids[:-d], ids[d:]
        ok = (a >= 0) & (b >= 0) & (phrase[:-d] == phrase[d:])
        M = M + sp.csr_matrix((np.full(int(ok.sum()), 1 / d), (a[ok], b[ok])), shape=(V, V))
    if not M.nnz:
        return {}
    M = (M + M.T).tocsr()
    ligne = np.asarray(M.sum(1)).ravel()
    col = ligne ** LISSAGE
    C = M.tocoo()
    pmi = np.log(C.data * col.sum() / (ligne[C.row] * col[C.col]))
    ok = pmi > 0
    P = sp.csr_matrix((pmi[ok], (C.row[ok], C.col[ok])), shape=(V, V))
    k = min(DIMENSIONS, V - 2)
    U, S, _ = svds(P, k=k, v0=np.ones(V) / np.sqrt(V))
    X = U * np.sqrt(S)
    X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-12
    cibles = [i for i, m in enumerate(gardes) if n[m] >= MIN_MOT]
    possibles = np.array([n[m] >= MIN_VOISIN for m in gardes])
    out = {}
    for debut in range(0, len(cibles), 512):
        bloc = cibles[debut:debut + 512]
        cos = X[bloc] @ X.T
        cos[:, ~possibles] = -1
        for i, c in zip(bloc, cos):
            c[i] = -1
            meilleurs = np.argsort(-c, kind="stable")[:NOMBRE]
            v = [(gardes[j], round(float(c[j]), 3)) for j in meilleurs if c[j] >= SEUIL]
            if v:
                out[gardes[i]] = v
    return out
