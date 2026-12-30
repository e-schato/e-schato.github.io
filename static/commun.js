// e-Schato — forme de recherche, commune à la recherche, à la page d'un texte et au catalogue.
// Mêmes équivalences que index_recherche.py : majuscules, accents, tildes, ſ = s, u = v, i = j, w = vv, & = et.
window.ESCHATO = (function () {
  const EQUIV = { "ſ": "s", "v": "u", "j": "i", "w": "uu", "æ": "ae", "œ": "oe", "ß": "ss", "ꝰ": "us", "&": "et", "^": "", "¬": "" };
  const memo = new Map();
  function plierCar(c) {
    let p = memo.get(c);
    if (p === undefined) {
      p = c.toLowerCase();
      p = (p in EQUIV ? EQUIV[p] : p).normalize("NFD").replace(/\p{M}/gu, "");
      memo.set(c, p);
    }
    return p;
  }
  function plier(s) { let o = ""; for (const c of s) o += plierCar(c); return o; }

  // mots d'un texte : [plié, début, fin], les positions étant celles du texte d'origine
  function mots(s) {
    let o = "", i = 0;
    const carte = [];
    for (const c of s) {
      const p = plierCar(c);
      for (let k = 0; k < p.length; k++) carte.push(i);
      o += p;
      i += c.length;
    }
    carte.push(i);
    const out = [];
    for (const m of o.matchAll(/[\p{L}\p{N}]+/gu)) {
      const fin = carte[m.index + m[0].length - 1] + 1;
      out.push([m[0], carte[m.index], fin]);
    }
    return out;
  }

  // question -> groupes de mots à la suite : une expression entre guillemets, un mot composé (« Pays-Bas »), ou un mot seul.
  // « mot* » : mots commençant ainsi. L'article élidé d'un mot seul est ignoré (« l'Antéchrist » cherche « Antéchrist »).
  function question(q) {
    const groupes = [];
    const lire = bout => {
      const m = mots(bout).map(([mot, d, f]) => ({ mot, ecrit: bout.slice(d, f), debut: false }));
      if (m.length && /\*\W*$/.test(bout)) m[m.length - 1].debut = true;
      return m;
    };
    const reste = q.replace(/[«"“]([^»"”]*)(?:[»"”]|$)/g, (_, e) => { groupes.push(e.split(/\s+/).flatMap(lire)); return " "; });
    for (const bout of reste.split(/\s+/)) {
      const m = lire(bout);
      if (m.length > 1 && /^\W*(l|d|qu|n|s|c|j|m|t)['’]/iu.test(bout)) m.shift();
      groupes.push(m);
    }
    return groupes.filter(g => g.length);
  }

  // t.aussi : mots d’emploi proche ajoutés à la recherche (recherche.js)
  const convient = (mot, t) => (t.debut ? mot.startsWith(t.mot) : mot === t.mot) || (t.aussi ? t.aussi.has(mot) : false);
  // passages d'un texte à surligner ; null si un des groupes manque
  function passages(texte, groupes) {
    const w = mots(texte), out = [];
    for (const g of groupes) {
      let n = 0;
      for (let i = 0; i + g.length <= w.length; i++) {
        if (g.every((t, k) => convient(w[i + k][0], t))) { out.push([w[i][1], w[i + g.length - 1][2]]); n++; }
      }
      if (!n) return null;
    }
    return out.sort((a, b) => a[0] - b[0]);
  }

  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  return { plier, mots, question, passages, esc };
})();
