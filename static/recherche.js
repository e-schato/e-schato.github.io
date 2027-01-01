// e-Schato — recherche dans tous les textes. L'index est découpé (index_recherche.py) : on ne charge que les mots
// demandés, puis les textes affichés.
(function () {
  const { question, passages, plier, esc } = window.ESCHATO;
  const L = window.REC_LIVRES || { phrases: 0, livres: [], cles: "", voisins: "", version: "" };
  const $ = id => document.getElementById(id);
  const champ = $("q"), bilan = $("bilan"), aussi = $("aussi"), zone = $("resultats"), plus = $("plus");
  const LOT = 10, VUES = 3, PARALLELE = 6;  // textes affichés à la fois ; phrases montrées par texte ; textes lus ensemble
  const livres = L.livres.map(([corpus, id, titre, annee, auteur, debut], i) =>
    ({ i, corpus, id, titre, annee, auteur, debut, fin: i + 1 < L.livres.length ? L.livres[i + 1][5] : L.phrases }));
  const cles = new Set(L.cles.split(" ")), clesProches = new Set((L.voisins || "").split(" "));

  // --- chargement à la demande (des <script>, pour marcher aussi en local)
  const morceaux = new Map(), textes = new Map(), attentes = new Map(), voisinages = new Map();
  window.REC = {
    mots(k, s) { morceaux.set(k, new Map(s.split("!").map(e => { const [m, forme, n, pos] = e.split(" "); return [m, { forme, n: +n, pos }]; }))); },
    texte(i, lignes) { textes.set(i, lignes); },
    voisins(k, s) { voisinages.set(k, new Map(s.split("!").map(e => { const [m, ...v] = e.split(" "); return [m, v]; }))); },
  };
  function charger(nom) {
    if (!attentes.has(nom)) attentes.set(nom, new Promise((ok, non) => {
      const s = document.createElement("script");
      s.src = `static/recherche/${nom}.js?v=${L.version}`;
      s.onload = ok;
      s.onerror = () => { attentes.delete(nom); non(new Error(nom)); };
      document.head.append(s);
    }));
    return attentes.get(nom);
  }
  const cle = mot => Array.from(mot).slice(0, 2).map(c => /[a-z0-9]/.test(c) ? c : c.codePointAt(0).toString(16)).join("-");
  async function morceau(mot) {
    const k = cle(mot);
    if (!cles.has(k)) return new Map();
    if (!morceaux.has(k)) await charger("m-" + k);
    return morceaux.get(k);
  }

  // positions codées (voir coder() dans index_recherche.py) -> masque par phrase : 1 normalisé, 2 diplomatique
  function marquer(pos, masque) {
    let p = 0, v = 0, poids = 1;
    for (let i = 0; i < pos.length; i++) {
      let c = pos.charCodeAt(i) - 35;
      if (c > 57) c--;  // la barre oblique inversée est sautée
      if (c >= 45) { v += (c - 45) * poids; poids *= 45; continue; }
      v += c * poids;
      p += Math.floor(v / 3);
      masque[p] |= v % 3 + 1;
      v = 0; poids = 1;
    }
  }

  // mots d'emploi proche (voisins.py), comptés au singulier : « prodiges » a ceux de « prodige »
  const singulier = mot => mot.length > 4 && /[sx]$/.test(mot) ? mot.slice(0, -1) : mot;
  async function voisins(mot) {
    for (const m of [mot, singulier(mot)]) {
      const k = cle(m);
      if (!clesProches.has(k)) continue;
      if (!voisinages.has(k)) await charger("v-" + k);
      if (voisinages.get(k).has(m)) return voisinages.get(k).get(m);
    }
    return [];
  }

  // mots de l'index qui répondent à un terme ; un mot absent est lu comme un début de mot
  async function repondre(t) {
    const r = await repondreSeul(t);
    if (t.debut || r.devine || !r.mots.length || t.seul === false) return r;
    r.voisins = await voisins(t.mot).catch(() => []);
    const ajoutes = r.voisins.filter(v => proches.has(plier(v)));
    if (ajoutes.length) {
      r.terme = { ...r.terme, aussi: new Set() };
      for (const v of ajoutes) {
        const x = plier(v), m = await morceau(x);
        for (const f of [x, x + "s", x + "x"]) if (m.has(f)) { r.terme.aussi.add(f); r.mots.push({ mot: f, ...m.get(f) }); }
      }
    }
    return r;
  }
  async function repondreSeul(t) {
    const m = await morceau(t.mot);
    const commence = () => Array.from(m).filter(([x]) => x.startsWith(t.mot)).map(([x, e]) => ({ mot: x, ...e }));
    if (!t.debut && m.has(t.mot)) return { terme: t, mots: [{ mot: t.mot, ...m.get(t.mot) }] };
    const debuts = t.mot.length > 1 ? commence() : [];
    return { terme: { ...t, debut: true }, mots: debuts, devine: !t.debut };
  }

  function distance(a, b) {  // nombre de lettres à changer, 3 au plus
    if (Math.abs(a.length - b.length) > 2) return 3;
    let avant = Array.from({ length: b.length + 1 }, (_, j) => j);
    for (let i = 1; i <= a.length; i++) {
      const ligne = [i];
      for (let j = 1; j <= b.length; j++) ligne[j] = Math.min(avant[j] + 1, ligne[j - 1] + 1, avant[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      avant = ligne;
    }
    return Math.min(3, avant[b.length]);
  }

  // --- état : tout est dans l'adresse, pour qu'une recherche se partage
  const OPTIONS = ["de", "a", "dans", "tri"], CASES = ["debut", "imprime"];
  let proches = new Set();  // mots proches ajoutés à la question, pliés
  function lireAdresse() {
    const p = new URL(window.location).searchParams;
    proches = new Set((p.get("avec") || "").split(" ").filter(Boolean).map(plier));
    champ.value = p.get("q") || "";
    OPTIONS.forEach(k => { $(k).value = p.get(k) || ""; });
    CASES.forEach(k => { $(k).checked = p.get(k) === "1"; });
    if (OPTIONS.concat(CASES).some(k => p.get(k)) || window.matchMedia("(min-width: 700px)").matches) $("options").open = true;
  }
  function ecrireAdresse() {
    const url = new URL(window.location);
    const mettre = (k, v) => v ? url.searchParams.set(k, v) : url.searchParams.delete(k);
    mettre("q", champ.value.trim());
    OPTIONS.forEach(k => mettre(k, $(k).value));
    CASES.forEach(k => mettre(k, $(k).checked ? "1" : ""));
    mettre("avec", Array.from(proches).join(" "));
    history.replaceState(null, "", url);
  }

  const milliers = n => String(n).replace(/\B(?=(\d{3})+$)/g, "\u202f");
  const nombre = (n, mot) => `${milliers(n)}\u00a0${mot}${n > 1 ? "s" : ""}`;
  const lien = q => `<button type="button" class="mot" data-q="${esc(q)}">`;
  let tour = 0;

  async function chercher() {
    const moi = ++tour, encore = () => moi === tour;
    ecrireAdresse();
    const groupes = question(champ.value);
    if ($("debut").checked) for (const g of groupes) g[g.length - 1].debut = true;
    zone.innerHTML = aussi.innerHTML = ""; plus.hidden = true;
    if (!groupes.length) { bilan.textContent = ""; return; }
    if (groupes.some(g => g.some(t => t.debut && t.mot.length < 2))) { bilan.textContent = "Écrivez au moins deux lettres."; return; }
    const lent = setTimeout(() => { if (encore()) bilan.textContent = "Recherche…"; }, 150);
    for (const g of groupes) if (g.length > 1) g.forEach(t => { t.seul = false; });  // pas d'élargissement dans une expression
    let reponses;
    try {
      reponses = await Promise.all(groupes.map(g => Promise.all(g.map(repondre))));
    } catch (e) {
      clearTimeout(lent);
      if (encore()) bilan.textContent = "La recherche n’a pas pu se charger. Vérifiez la connexion, puis réessayez.";
      return;
    }
    clearTimeout(lent);
    if (!encore()) return;

    proches = new Set(reponses.flat().flatMap(r => (r.voisins || []).map(plier)).filter(v => proches.has(v)));  // la question a changé : ne garder que les siens
    ecrireAdresse();

    // phrases qui ont tous les mots, sous la même forme (normalisée ou diplomatique)
    const plats = reponses.flat(), masque = new Uint8Array(L.phrases).fill({ reg: 1, orig: 2 }[$("dans").value] || 3);
    for (const r of plats) {
      const m = new Uint8Array(L.phrases);
      r.mots.forEach(x => marquer(x.pos, m));
      for (let p = 0; p < masque.length; p++) masque[p] &= m[p];
    }
    const lus = reponses.map(g => g.map(r => r.terme));  // termes tels que compris
    const exact = lus.some(g => g.length > 1);
    const de = +$("de").value || 0, a = +$("a").value || 9999;
    const trouves = [];
    let total = 0;
    for (const l of livres) {
      const an = +l.annee.replace(/\D/g, "") || 0;  // [1589] : année absente de la page de titre
      if ((de || a < 9999) && (an < de || an > a)) continue;
      const p = [];
      for (let k = l.debut; k < l.fin; k++) if (masque[k]) p.push(k);
      if (p.length) { trouves.push({ l, p }); total += p.length; }
    }
    if ($("tri").value === "nombre") trouves.sort((x, y) => y.p.length - x.p.length || x.l.i - y.l.i);
    proposer(plats, total);
    if (!total) { bilan.textContent = exact ? "Expression introuvable." : "Aucune phrase trouvée."; return; }

    // affichage par lots ; une expression se vérifie dans le texte, au fur et à mesure
    let suivant = 0, vus = 0, phrases = 0;
    const annoncer = () => {
      const reste = trouves.length - suivant;
      bilan.innerHTML = !exact ? `${nombre(total, "phrase")} dans ${nombre(trouves.length, "texte")}`
        : reste ? `${nombre(phrases, "phrase")} dans ${nombre(vus, "texte")} (${suivant} textes lus sur ${trouves.length})`
        : phrases ? `${nombre(phrases, "phrase")} dans ${nombre(vus, "texte")}` : "Expression introuvable.";
      plus.hidden = !reste;
      plus.textContent = exact ? `Chercher dans les ${reste} textes suivants` : `Voir les textes suivants (${reste})`;
    };
    async function lot() {
      plus.disabled = true;
      const but = vus + LOT;
      while (suivant < trouves.length && vus < but) {
        const paquet = trouves.slice(suivant, suivant + (exact ? PARALLELE : but - vus));
        try {
          await Promise.all(paquet.map(({ l }) => textes.has(l.i) || charger("t-" + l.i)));
        } catch (e) {
          if (encore()) { bilan.textContent = "Un texte n’a pas pu se charger. Vérifiez la connexion, puis réessayez."; plus.hidden = false; plus.disabled = false; }
          return;
        }
        if (!encore()) return;
        for (const { l, p } of paquet) {
          suivant++;
          const h = montrer(l, p, masque, lus);
          if (!h.n) continue;
          vus++; phrases += h.n;
          zone.insertAdjacentHTML("beforeend", h.html);
        }
        annoncer();
      }
      plus.disabled = false;
      annoncer();
    }
    plus.onclick = lot;
    await lot();
  }

  // un texte : ses premières phrases, les autres à la demande
  function montrer(l, p, masque, lus) {
    const lignes = textes.get(l.i), out = [], imprime = $("imprime").checked;
    const q = encodeURIComponent(champ.value.trim());
    for (const k of p) {
      const [id, page, reg, o] = lignes[k - l.debut], orig = o === undefined ? reg : o;
      const formes = [["reg", reg, 1], ["orig", orig, 2]].filter(f => masque[k] & f[2]);
      const f = formes.map(x => [...x, passages(x[1], lus)]).find(x => x[3]);
      if (!f) continue;
      const q = encodeURIComponent(proches.size && f[3].length ? f[1].slice(f[3][0][0], f[3][0][1]) : champ.value.trim());
      const adresse = `${esc(l.corpus)}/${esc(l.id)}.html?vue=${f[0]}&amp;q=${q}#${encodeURIComponent(id)}`;
      const autre = f[0] === "reg" ? orig : reg;
      out.push(`<li${out.length >= VUES ? " hidden" : ""}><a href="${adresse}">${extrait(f[1], f[3])}</a>`
        + `<span class="res-page">${page ? `p.\u00a0${esc(page)}` : ""}${f[0] === "orig" ? " · diplomatique" : ""}</span>`
        + (imprime && autre !== f[1] ? `<span class="res-autre">${extrait(autre, passages(autre, lus) || [])}</span>` : "") + "</li>");
    }
    const n = out.length;
    return { n, html: `<section class="res-livre"><h2><a href="${esc(l.corpus)}/${esc(l.id)}.html?q=${q}">${esc(l.titre)}</a></h2>`
      + `<p class="res-info">${[l.annee, l.auteur, nombre(n, "phrase")].filter(Boolean).map(esc).join(" · ")}</p><ol>${out.join("")}</ol>`
      + (n > VUES ? `<button type="button" class="suite">Voir ${n - VUES > 1 ? `les ${n - VUES} autres phrases` : "l’autre phrase"}</button>` : "") + "</section>" };
  }

  function extrait(texte, z) {
    let a = 0, b = texte.length;
    if (z.length && b > 320) {  // phrase longue : autour du premier passage
      a = z[0][0] > 130 ? texte.lastIndexOf(" ", z[0][0] - 110) + 1 : 0;
      b = Math.min(b, Math.max(a + 300, z[0][1] + 60));
      if (b < texte.length) b = texte.indexOf(" ", b) < 0 ? texte.length : texte.indexOf(" ", b);
    }
    let h = a ? "… " : "", pos = a;
    for (const [d, f] of z) {
      if (d < pos || f > b) continue;
      h += esc(texte.slice(pos, d)) + "<mark>" + esc(texte.slice(d, f)) + "</mark>";
      pos = f;
    }
    return h + esc(texte.slice(pos, b)) + (b < texte.length ? " …" : "");
  }

  // autres mots à essayer : ceux qui commencent pareil, ou ceux qui s'écrivent presque pareil quand rien n'est trouvé
  function proposer(plats, total) {
    const lignes = [];
    for (const r of plats) {
      const t = r.terme, m = morceaux.get(cle(t.mot)) || new Map();
      const tous = Array.from(m, ([mot, e]) => ({ mot, ...e }));
      const boutons = liste => liste.map(x => `${lien(remplacer(t.mot, x.forme))}${esc(x.forme)}</button> <span class="n">${milliers(x.n)}</span>`).join(" · ");
      if (!r.mots.length) {
        const pres = tous.map(x => ({ ...x, d: distance(t.mot, x.mot) })).filter(x => x.d < 3).sort((x, y) => x.d - y.d || y.n - x.n).slice(0, 5);
        lignes.push(`« ${esc(t.ecrit)} » n’est dans aucun texte.` + (pres.length ? ` Mots proches : ${boutons(pres)}` : ""));
      } else if (r.devine) {
        lignes.push(`Pas de mot « ${esc(t.ecrit)} » ; mots qui commencent ainsi : ${boutons(r.mots.sort((x, y) => y.n - x.n).slice(0, 8))}`);
      } else if (!t.debut && t.mot.length > 2 && plats.length === 1) {
        const suite = tous.filter(x => x.mot !== t.mot && x.mot.startsWith(t.mot)).sort((x, y) => y.n - x.n).slice(0, 5);
        if (suite.length) lignes.push(`Voir aussi : ${boutons(suite)}`);
      }
    }
    for (const r of plats) {
      if (!r.voisins || !r.voisins.length) continue;
      const tout = r.voisins.every(v => proches.has(plier(v)));
      lignes.push(`<span class="proches" title="Mots employés dans les mêmes contextes, d’après les textes du corpus">Élargir${plats.length > 1 ? ` « ${esc(r.terme.ecrit)} »` : ""} à des mots d’emploi proche : `
        + r.voisins.map(v => `<button type="button" class="proche" data-proche="${esc(v)}" aria-pressed="${proches.has(plier(v))}">${esc(v)}</button>`).join(" ")
        + ` <button type="button" class="mot" data-tous="${esc(r.voisins.join(" "))}" data-oter="${tout ? 1 : ""}">${tout ? "tout retirer" : "tout ajouter"}</button></span>`);
    }
    if (!total && plats.length > 1 && plats.every(r => r.mots.length)) lignes.push("Chaque mot existe, mais jamais tous dans la même phrase.");
    aussi.innerHTML = lignes.map(x => `<p>${x}</p>`).join("");
  }
  function remplacer(mot, forme) {  // la question, avec ce mot changé
    const { mots } = window.ESCHATO, v = champ.value, m = mots(v).find(x => x[0] === mot);
    return m ? v.slice(0, m[1]) + forme + v.slice(m[2]) : forme;
  }

  // --- gestes
  let minuterie;
  const bientot = () => { clearTimeout(minuterie); minuterie = setTimeout(chercher, 250); };
  champ.addEventListener("input", bientot);
  ["de", "a"].forEach(k => $(k).addEventListener("input", bientot));
  ["dans", "tri", ...CASES].forEach(k => $(k).addEventListener("change", chercher));
  $("recherche").addEventListener("submit", e => { e.preventDefault(); clearTimeout(minuterie); chercher(); });
  document.querySelector(".recherche").addEventListener("click", e => {
    const b = e.target.closest("[data-q]");
    if (b) { champ.value = b.dataset.q; chercher(); }
  });
  aussi.addEventListener("click", e => {
    const un = e.target.closest("[data-proche]"), tous = e.target.closest("[data-tous]");
    if (un) { const v = plier(un.dataset.proche); proches.has(v) ? proches.delete(v) : proches.add(v); chercher(); }
    if (tous) { tous.dataset.tous.split(" ").map(plier).forEach(v => tous.dataset.oter ? proches.delete(v) : proches.add(v)); chercher(); }
  });
  zone.addEventListener("click", e => {
    if (!e.target.matches(".suite")) return;
    e.target.closest("section").querySelectorAll("li[hidden]").forEach(x => { x.hidden = false; });
    e.target.remove();
  });
  window.addEventListener("popstate", () => { lireAdresse(); chercher(); });
  lireAdresse();
  if (champ.value) chercher();
})();
