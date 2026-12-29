// e-schato — page d'un texte : bascule normalisé / diplomatique, fac-similé synchronisé, recherche dans la page.
(function () {
  const edition = document.getElementById("edition");
  const lecture = document.querySelector(".lecture");
  const pages = JSON.parse(document.getElementById("pages").textContent || "[]");
  const img = document.getElementById("fac-img");
  const lien = document.getElementById("fac-lien");
  const numero = document.getElementById("fac-n");
  const prec = document.getElementById("fac-prec");
  const suiv = document.getElementById("fac-suiv");
  const memo = (k, v) => { try { if (v === undefined) return localStorage.getItem("eschato-" + k); localStorage.setItem("eschato-" + k, v); } catch (e) { return null; } };

  // --- forme du texte
  let mode = memo("mode") || "reg";
  const boutons = document.querySelectorAll(".bascule button");
  function choisirMode(m) {
    mode = m;
    edition.classList.toggle("mode-reg", m === "reg");
    edition.classList.toggle("mode-orig", m === "orig");
    boutons.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.mode === m)));
    memo("mode", m);
    chercherIci(true);
    suivre();
  }
  boutons.forEach(b => b.addEventListener("click", () => choisirMode(b.dataset.mode)));

  // --- normalisations incertaines
  const incertain = document.getElementById("incertain");
  incertain.checked = memo("incertain") === "1";
  const signaler = () => { edition.classList.toggle("signaler", incertain.checked); memo("incertain", incertain.checked ? "1" : "0"); };
  incertain.addEventListener("change", signaler);

  // --- fac-similé
  const voirFac = document.getElementById("voir-fac");
  const etroit = window.matchMedia("(max-width: 900px)").matches;
  voirFac.checked = pages.length > 0 && (memo("fac") ?? (etroit ? "0" : "1")) === "1";
  voirFac.disabled = pages.length === 0;
  const montrerFac = () => { lecture.classList.toggle("sans-fac", !voirFac.checked); memo("fac", voirFac.checked ? "1" : "0"); };
  voirFac.addEventListener("change", () => { montrerFac(); suivre(); });

  img.addEventListener("load", () => img.classList.remove("charge"));
  img.addEventListener("error", () => img.classList.remove("charge"));
  let courante = -1;
  function afficher(i) {
    if (!pages.length) return;
    i = Math.max(0, Math.min(pages.length - 1, i));
    if (i === courante) return;
    courante = i;
    const p = pages[i];
    img.classList.add("charge");
    img.src = p.img;
    lien.href = p.grande;
    numero.textContent = `page ${p.n} · ${i + 1} / ${pages.length}`;
    prec.disabled = i === 0;
    suiv.disabled = i === pages.length - 1;
    document.querySelectorAll(".pb.actif").forEach(e => e.classList.remove("actif"));
    marques().filter(e => e.dataset.n === p.n).forEach(e => e.classList.add("actif"));
    const suivante = pages[i + 1];
    if (suivante) { const pre = new Image(); pre.src = suivante.img; }
  }
  const indexDe = n => pages.findIndex(p => p.n === n);
  const marques = () => Array.from(edition.querySelectorAll(mode === "reg" ? ".pb-bloc, .pb-norm" : ".pb-bloc, .pb-orig"));

  // page affichée = dernier saut de page passé au-dessus du tiers haut de l'écran
  let manuel = false, attente = false;
  function suivre() {
    if (manuel || !voirFac.checked) return;
    const seuil = window.innerHeight * 0.33;
    let n = null;
    for (const m of marques()) {
      if (m.getBoundingClientRect().top <= seuil) n = m.dataset.n; else break;
    }
    afficher(n === null ? 0 : Math.max(0, indexDe(n)));
  }
  window.addEventListener("scroll", () => {
    manuel = false;
    if (attente) return;
    attente = true;
    requestAnimationFrame(() => { attente = false; suivre(); });
  }, { passive: true });

  edition.addEventListener("click", e => {
    const pb = e.target.closest(".pb");
    if (!pb) return;
    if (!voirFac.checked) { voirFac.checked = true; montrerFac(); }
    manuel = true;
    afficher(indexDe(pb.dataset.n));
  });
  prec.addEventListener("click", () => { manuel = true; afficher(courante - 1); });
  suiv.addEventListener("click", () => { manuel = true; afficher(courante + 1); });

  // --- recherche dans ce texte : même façon de chercher que la page « Rechercher », phrase par phrase
  const { question, passages } = window.ESCHATO;
  const ici = Object.fromEntries(["q", "n", "prec", "suiv", "tous"].map(k => [k, document.getElementById("ici-" + k)]));
  const HORS = ".fw, .pb, .note-lab, .manque, .figure";  // posé au milieu d'une phrase : pas dans son texte
  const lus = { reg: null, orig: null };  // texte de chaque phrase, lu une fois par forme
  let resultats = [], rang = -1;

  // texte d'une phrase, et l'endroit de la page d'où vient chaque caractère
  function lirePhrase(el) {
    let texte = "";
    const lieux = [];
    const ajouter = (c, noeud, i) => { texte += c; lieux.push([noeud, i]); };
    (function parcourir(n) {
      for (const x of n.childNodes) {
        if (x.nodeType === Node.TEXT_NODE) { for (let i = 0; i < x.data.length; i++) ajouter(x.data[i], x, i); continue; }
        if (x.nodeName === "BR") {  // fin de ligne : une espace, sauf dans un mot coupé (« fidel¬ », ou sans tiret)
          if (texte.endsWith("¬")) { texte = texte.slice(0, -1); lieux.pop(); } else if (!x.classList.contains("coupe")) ajouter(" ", null, 0);
          continue;
        }
        if (x.nodeType === Node.ELEMENT_NODE && !x.matches(HORS)) parcourir(x);
      }
    })(el);
    return { el, texte, lieux };
  }
  const lire = m => lus[m] ??= Array.from(edition.querySelectorAll(".seg"), s => lirePhrase(s.querySelector(":scope > ." + m) || s));

  const surligne = window.CSS && CSS.highlights && window.Highlight;  // sinon, la phrase entière est marquée
  function chercherIci(garder) {
    const avant = garder && resultats[rang] ? resultats[rang].seg : null;
    const groupes = question(ici.q.value).filter(g => g.some(t => t.mot.length > 1 || !t.debut));
    resultats = [];
    if (groupes.length) for (const { el, texte, lieux } of lire(mode)) {
      for (const [d, f] of passages(texte, groupes) || []) {
        let a = d, b = f - 1;
        while (a < b && !lieux[a][0]) a++;
        while (b > a && !lieux[b][0]) b--;
        const zone = document.createRange();
        zone.setStart(...lieux[a]);
        zone.setEnd(lieux[b][0], lieux[b][1] + 1);
        resultats.push({ zone, seg: el.closest(".seg") });
      }
    }
    if (surligne) {
      CSS.highlights.set("trouve", new Highlight(...resultats.map(x => x.zone)));
      CSS.highlights.delete("ici");
    } else {
      edition.querySelectorAll(".seg.trouve").forEach(x => x.classList.remove("trouve"));
      resultats.forEach(x => x.seg.classList.add("trouve"));
    }
    rang = avant ? resultats.findIndex(x => x.seg === avant) : -1;
    compter();
    ici.tous.hidden = !groupes.length;
    ici.tous.href = "../recherche.html?q=" + encodeURIComponent(ici.q.value.trim());
  }
  function compter() {
    const n = resultats.length;
    ici.n.textContent = !ici.q.value.trim() ? "" : !n ? "aucun résultat" : rang < 0 ? String(n) : `${rang + 1} / ${n}`;
    ici.prec.hidden = ici.suiv.hidden = !n;
  }
  function aller(i) {
    if (!resultats.length) return;
    rang = (i + resultats.length) % resultats.length;
    const { zone, seg } = resultats[rang];
    if (surligne) CSS.highlights.set("ici", new Highlight(zone));
    compter();
    const r = zone.getBoundingClientRect();
    if (r.height) window.scrollTo({ top: window.scrollY + r.top - window.innerHeight * 0.4 });
    else seg.scrollIntoView({ block: "center" });
  }
  // premier résultat à partir de ce qui est à l'écran
  const suite = () => {
    if (rang >= 0) return rang + 1;
    const i = resultats.findIndex(x => x.zone.getBoundingClientRect().bottom > 120);
    return i < 0 ? 0 : i;
  };
  let minuterie;
  ici.q.addEventListener("input", () => { clearTimeout(minuterie); minuterie = setTimeout(chercherIci, 200); });
  document.getElementById("ici").addEventListener("submit", e => {
    e.preventDefault();
    clearTimeout(minuterie);
    if (rang < 0) chercherIci();
    aller(suite());
  });
  ici.prec.addEventListener("click", () => aller(rang < 0 ? resultats.length - 1 : rang - 1));

  // --- arrivée depuis la recherche : …/<id>.html?vue=orig&q=<question>#<xml:id du segment>
  const adresse = new URL(window.location).searchParams;
  const vue = adresse.get("vue");
  if (vue === "reg" || vue === "orig") mode = vue;
  ici.q.value = adresse.get("q") || "";
  choisirMode(mode);
  signaler();
  montrerFac();
  afficher(0);
  const cible = window.location.hash ? document.getElementById(decodeURIComponent(window.location.hash.slice(1))) : null;
  if (cible) {
    if (!ici.q.value) cible.classList.add("trouve");
    // après le saut du navigateur vers l'ancre (qui place la phrase en haut, sous la barre d'outils)
    if ("scrollRestoration" in history) history.scrollRestoration = "manual";
    const premier = resultats.findIndex(x => x.seg === cible);
    const centrer = () => { if (premier >= 0) aller(premier); else cible.scrollIntoView({ block: "center" }); };
    // le navigateur saute lui-même à l'ancre pendant le chargement : on recentre après lui, sauf si le lecteur a déjà bougé
    let bouge = false;
    for (const e of ["wheel", "touchmove", "keydown", "mousedown"]) window.addEventListener(e, () => { bouge = true; }, { once: true, passive: true });
    const recentrer = () => { if (!bouge) centrer(); };
    centrer();
    requestAnimationFrame(() => requestAnimationFrame(recentrer));
    document.addEventListener("DOMContentLoaded", () => setTimeout(recentrer, 50));
    window.addEventListener("load", () => setTimeout(recentrer, 50));
  } else if (resultats.length) aller(0);
  suivre();
})();
