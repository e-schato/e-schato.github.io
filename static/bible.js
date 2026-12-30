// e-Schato — Explorer, références bibliques : filtres (années, texte ou marge). Sans JavaScript, tout est affiché.
(function () {
  const $ = id => document.getElementById(id), zone = $("filtres") && $("filtres").closest(".groupe-onglets");
  if (!zone) return;
  const livres = Array.from(zone.querySelectorAll(".volet")).map(v => {
    const lien = zone.querySelector(`.choix a[href="#${v.id}"]`);
    return {
      lien, onglet: v.closest(".onglet"), barre: lien.querySelector(".barre span"), compte: lien.querySelector(".compte"), detail: v.querySelector("h3 .n"),
      passages: Array.from(v.querySelectorAll("li")),
      chapitres: Array.from(v.querySelectorAll("h4")).map(h => ({ h, n: h.querySelector(".n"), ol: h.nextElementSibling, puce: v.querySelector(`.chapitres a[href="#${h.id}"]`) })),
    };
  });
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
        if (c.puce) c.puce.hidden = !k;
      }
      l.lien.classList.toggle("vide", !n);
      l.compte.textContent = n;
      l.detail.textContent = `${pluriel(n, "référence")} dans ${pluriel(ici.size, "texte")}`;
      comptes.push(n); total += n;
    }
    livres.forEach((l, i) => {  // la barre se lit dans son Testament
      const max = Math.max(1, ...comptes.filter((_, j) => livres[j].onglet === l.onglet));
      l.barre.style.width = `${100 * comptes[i] / max}%`;
    });
    $("compte").textContent = tous ? "" : total ? `${pluriel(total, "référence")} dans ${pluriel(textes.size, "texte")}` : "Aucune référence.";
  }
  $("filtres").hidden = false;
  ["de", "a"].forEach(k => $(k).addEventListener("input", filtrer));
  $("ou").addEventListener("change", filtrer);
})();
