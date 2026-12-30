// e-Schato — page « Bible » : filtres du tableau (années, texte ou marge). Sans JavaScript, tout est affiché.
(function () {
  const $ = id => document.getElementById(id), zone = $("bible");
  if (!zone || !$("filtres")) return;
  const livres = Array.from(zone.querySelectorAll("details.livre-bible")).map(d => ({
    d, barre: d.querySelector(".barre span"), compte: d.querySelector(".compte"), passages: Array.from(d.querySelectorAll("li")),
    chapitres: Array.from(d.querySelectorAll("h4")).map(h => ({ h, n: h.querySelector(".n"), ol: h.nextElementSibling })),
  }));
  const pluriel = (n, mot) => `${n}\u00a0${mot}${n > 1 ? "s" : ""}`;

  function filtrer() {
    const de = +$("de").value || 0, a = +$("a").value || 9999, ou = $("ou").value, tous = !de && a === 9999 && !ou;
    let total = 0;
    const textes = new Set(), comptes = [];
    for (const l of livres) {
      const ici = new Set();
      let n = 0;
      for (const p of l.passages) {
        const an = +p.dataset.annee || 0, oui = tous || ((!de && a === 9999 || (an >= de && an <= a)) && (!ou || p.dataset.ou === ou));
        p.hidden = !oui;
        if (oui) { n++; ici.add(p.dataset.t); textes.add(p.dataset.t); }
      }
      for (const c of l.chapitres) {
        const k = c.ol.querySelectorAll("li:not([hidden])").length;
        c.n.textContent = k; c.h.hidden = c.ol.hidden = !k;
      }
      l.d.hidden = !n;
      l.compte.innerHTML = `<b>${n}</b> dans ${pluriel(ici.size, "texte")}`;
      comptes.push(n); total += n;
    }
    const max = Math.max(1, ...comptes);
    livres.forEach((l, i) => { l.barre.style.width = `${100 * comptes[i] / max}%`; });
    $("compte").textContent = tous ? "" : total ? `${pluriel(total, "référence")} dans ${pluriel(textes.size, "texte")}` : "Aucune référence.";
  }

  // « #Rm-13 » : ouvrir le livre où se trouve le chapitre demandé
  function ouvrir() {
    const cible = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    const d = cible && cible.closest("details");
    if (d) { d.open = true; cible.scrollIntoView({ block: "start" }); }
  }
  $("filtres").hidden = false;
  ["de", "a"].forEach(k => $(k).addEventListener("input", filtrer));
  $("ou").addEventListener("change", filtrer);
  window.addEventListener("hashchange", ouvrir);
  ouvrir();
})();
