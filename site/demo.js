// The matcher on Rawk On's site: the scoring in src/shared/match.ts, run in your browser. The
// weights aren't written here; site/build.py reads them from match.ts and puts them, with the
// examples, in the box's data-matcher attribute. Without this script the box shows the first
// example's scores, worked out when the page was built.
(() => {
  const box = document.querySelector("[data-matcher]");
  if (!box) return;
  const { w: W, presets } = JSON.parse(box.dataset.matcher);

  const norm = s => s.toLowerCase().normalize("NFKD").replace(/[̀-ͯ]/g, "")
    .replace(/&/g, " and ").replace(/\bfeat\.?\b.*$/, " ")
    .replace(/\([^)]*\)|\[[^\]]*\]/g, " ").replace(/[^a-z0-9]+/g, " ").trim();
  const title = (want, cand) => {
    const a = norm(want), b = norm(cand);
    if (!a || !b) return 0;
    if (a === b) return 4;
    if (b.startsWith(a) || a.startsWith(b)) return 3;
    if (b.includes(a) || a.includes(b)) return 2;
    return 0;
  };
  const artist = (want, cand) => {
    const a = norm(want), b = norm(cand);
    if (a === b) return 2;
    return b && (b.includes(a) || a.includes(b)) ? 1 : 0;
  };
  const album = (want, cand) => {
    const a = norm(want || ""), b = norm(cand || "");
    if (!a || !b) return 0;
    if (a === b) return 2;
    return b.includes(a) || a.includes(b) ? 1 : 0;
  };
  const ms = t => {
    const m = /^(?:(\d{1,2}):)?(\d{1,2}):(\d{2})$/.exec((t || "").trim());
    return m ? ((+(m[1] || 0) * 60 + +m[2]) * 60 + +m[3]) * 1000 : 0;
  };
  const length = (want, cand) => {
    if (!want || !cand) return 0;
    const dd = Math.abs(want - cand);
    return dd <= W.near_ms ? 2 : dd <= W.far_ms ? 1 : 0;
  };
  const score = (want, cands) => {
    let best = 0, bestScore = -1, bestTitle = 0;
    const rows = cands.map((c, i) => {
      const r = { title: title(want.title, c.title), artist: artist(want.artist, c.artist),
                  album: album(want.album, c.album), length: length(ms(want.length), ms(c.length)) };
      r.total = Math.round((r.title * W.title + r.artist * W.artist + r.album * W.album + r.length * W.duration - i * W.rank) * 1000) / 1000;
      if (r.total > bestScore) { bestScore = r.total; bestTitle = r.title; best = i; }
      return r;
    });
    return { rows, best: bestTitle >= W.floor ? best : null };
  };
  const explain = (cands, rows, best) => {
    if (best === null)
      return `Nothing. No result's title matches well enough (a title score of ${W.floor} or more), so it adds nothing rather than the wrong song.`;
    const c = cands[best], w = rows[best];
    const others = rows.filter((_, i) => i !== best).sort((a, b) => b.total - a.total);
    let why = "it's the only result";
    if (others.length) {
      const r = others[0];
      if (w.title > r.title) why = "its title matches best";
      else if (w.artist > r.artist) why = "its artist matches";
      else if (w.album > r.album) why = "its album matches";
      else if (w.length > r.length) why = `its length is within ${Math.round((w.length === 2 ? W.near_ms : W.far_ms) / 1000)} seconds`;
      else why = "it came first in the search";
    }
    return `Picked: ${c.title} by ${c.artist}, from ${c.album}, because ${why}.`;
  };

  const tbody = box.querySelector("tbody"), verdict = box.querySelector(".verdict");
  const inputs = [...box.querySelectorAll("fieldset input")];
  const buttons = [...box.querySelectorAll(".presets button")];
  let cur = 0;
  const el = (tag, cls, text) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  };
  const render = () => {
    const want = Object.fromEntries(inputs.map(i => [i.name, i.value]));
    const cands = presets[cur].cands;
    const { rows, best } = score(want, cands);
    tbody.replaceChildren(...cands.map((c, i) => {
      const tr = el("tr", i === best ? "win" : "");
      const td = el("td");
      td.append(c.title);
      if (i === best) td.append(el("span", "pick", "picked"));
      td.append(el("br"), el("small", "", `${c.artist} · ${c.album} · ${c.length}`));
      const r = rows[i];
      tr.append(td, el("td", "num hide-s", `${r.title} · ${r.artist} · ${r.album} · ${r.length}`), el("td", "num", r.total.toFixed(3)));
      return tr;
    }));
    verdict.textContent = explain(cands, rows, best);
    box.classList.toggle("none", best === null);
  };
  const load = i => {
    cur = i;
    buttons.forEach((b, j) => b.setAttribute("aria-pressed", String(j === i)));
    inputs.forEach(inp => { inp.value = presets[i].want[inp.name] || ""; });
    render();
  };
  buttons.forEach((b, i) => b.addEventListener("click", () => load(i)));
  inputs.forEach(inp => inp.addEventListener("input", render));
  render();
})();
