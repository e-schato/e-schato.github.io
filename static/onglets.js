// e-Schato — pages à onglets : un onglet et une entrée à la fois. L'adresse (#…) dit lesquels ; sans JavaScript, tout est affiché.
(function () {
  const barre = document.querySelector(".onglets");
  if (!barre) return;
  const onglets = Array.from(barre.querySelectorAll("a")), panneaux = onglets.map(a => document.getElementById(a.getAttribute("href").slice(1)));
  const cible = h => { try { return document.getElementById(decodeURIComponent(h.slice(1))); } catch (e) { return null; } };
  document.documentElement.classList.add("a-onglets");

  function choisir(zone, volet) {
    zone.querySelectorAll(".volet").forEach(v => { v.hidden = v !== volet; });
    zone.querySelectorAll(".choix a").forEach(a => {
      if (volet && a.getAttribute("href") === "#" + volet.id) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
    });
  }
  function montrer(el, defiler) {
    const panneau = (el && el.closest(".onglet")) || panneaux[0], volet = el && el.closest(".volet");
    panneaux.forEach((p, i) => { p.hidden = p !== panneau; onglets[i].setAttribute("aria-selected", p === panneau); onglets[i].tabIndex = p === panneau ? 0 : -1; });
    document.querySelectorAll(".groupe-onglets").forEach(g => { g.hidden = !g.contains(panneau); });
    if (volet) {
      choisir(volet.closest(".choisir"), volet);
      const etroit = matchMedia("(max-width: 820px)").matches;
      if (el !== volet) el.scrollIntoView({ block: "start" });          // un chapitre
      else if (defiler && etroit) volet.scrollIntoView({ block: "start" });  // la liste est au-dessus des passages
      else if (defiler) remonter(panneau);
    } else if (defiler) remonter(panneau);
  }
  // les onglets restent en haut de l'écran : si l'on était plus bas, le début du panneau vient juste dessous
  function remonter(panneau) {
    const debut = panneau.closest(".groupe-onglets").getBoundingClientRect().top, bas = barre.getBoundingClientRect().bottom;
    if (debut < bas) scrollTo(0, scrollY + debut - (getComputedStyle(barre).position === "sticky" ? barre.offsetHeight + parseFloat(getComputedStyle(barre).top) : 70));
  }
  document.querySelectorAll(".choisir").forEach(z => choisir(z, document.getElementById(z.dataset.defaut)));
  document.addEventListener("click", e => {
    const a = e.target.closest('a[href^="#"]'), el = a && cible(a.getAttribute("href"));
    if (!el || !el.closest(".onglet") || e.metaKey || e.ctrlKey) return;
    e.preventDefault();
    history.pushState(null, "", a.getAttribute("href"));
    montrer(el, true);
  });
  barre.addEventListener("keydown", e => {
    const i = onglets.indexOf(document.activeElement), j = { ArrowRight: i + 1, ArrowLeft: i - 1 }[e.key];
    if (i < 0 || j === undefined) return;
    const a = onglets[(j + onglets.length) % onglets.length];
    a.focus(); a.click();
  });
  const suivre = () => montrer(cible(location.hash), true);
  addEventListener("popstate", suivre);
  suivre();
})();
