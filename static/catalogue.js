// e-Schato — catalogue : filtre et tri des colonnes.
(function () {
  const table = document.getElementById("catalogue");
  const corps = table.tBodies[0];
  const lignes = Array.from(corps.rows);
  const filtre = document.getElementById("filtre");
  const compte = document.getElementById("compte");
  const ailleurs = document.getElementById("ailleurs");
  const { plier, esc } = window.ESCHATO;  // graphies anciennes comprises : « roy » et « ROY », « vniuersel » et « universel »
  const texte = new Map(lignes.map(l => [l, plier(l.textContent)]));
  const conseil = ailleurs.innerHTML;

  const compter = (x, mot) => `${String(x).replace(/\B(?=(\d{3})+$)/g, "\u202f")}\u00a0${mot}${x > 1 ? "s" : ""}`;

  filtre.addEventListener("input", () => {
    const mots = plier(filtre.value).split(/\s+/).filter(Boolean);
    let n = 0, pages = 0;
    for (const l of lignes) {
      const ok = mots.every(m => texte.get(l).includes(m));
      l.hidden = !ok;
      if (ok) { n++; pages += parseInt(l.cells[3].textContent, 10) || 0; }
    }
    compte.textContent = `${compter(n, "document")} · ${compter(pages, "page")}`;
    const q = filtre.value.trim();
    ailleurs.innerHTML = q ? `Chercher <a href="../recherche.html?q=${encodeURIComponent(q)}">« ${esc(q)} » dans les textes</a>.` : conseil;
  });

  table.querySelectorAll("th").forEach((th, col) => {
    th.title = "Cliquer pour trier (un second clic inverse l'ordre)";
    th.tabIndex = 0;
    th.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); th.click(); } });
    th.addEventListener("click", () => {
      const asc = th.getAttribute("aria-sort") !== "ascending";
      table.querySelectorAll("th").forEach(t => t.removeAttribute("aria-sort"));
      th.setAttribute("aria-sort", asc ? "ascending" : "descending");
      const num = th.dataset.tri === "num";
      const val = l => {
        const c = l.cells[col], t = (c.dataset.val ?? c.textContent).trim();
        return num ? (parseFloat(t) || 0) : plier(t);
      };
      lignes.sort((a, b) => {
        const x = val(a), y = val(b);
        return (x < y ? -1 : x > y ? 1 : 0) * (asc ? 1 : -1);
      });
      lignes.forEach(l => corps.appendChild(l));
    });
  });
})();
