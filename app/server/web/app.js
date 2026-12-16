"use strict";
const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const STAGES = ["Identify", "Dork", "Harvest", "Extract", "Model", "Assemble", "Viewer", "Render", "QA"];
const STAGE_DIRS = ["01-identify", "02-dork", "03-harvest", "04-extract", "05-model-parts", "06-assemble", "07-viewer", "08-render", "09-qa-deliver"];
let timer = null;

async function api(path, opt) {
  const r = await fetch(path, Object.assign({credentials: "same-origin"}, opt || {}));
  $("#net").className = "net " + (r.ok ? "ok" : "bad");
  if (r.status === 401) throw new Error("This device isn't signed in to the teardown3d server (token missing).");
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
  return r.json();
}
function toast(t, ms = 2600) {
  const d = document.createElement("div"); d.className = "toast"; d.textContent = t; document.body.appendChild(d);
  setTimeout(() => d.remove(), ms);
}
function ago(ts) {
  if (!ts) return ""; const s = Math.max(0, Date.now() / 1000 - ts);
  if (s < 90) return Math.round(s) + " s"; if (s < 5400) return Math.round(s / 60) + " min";
  if (s < 172800) return Math.round(s / 3600) + " h"; return Math.round(s / 86400) + " d";
}
function dur(a, b) { if (!a) return ""; const s = ((b || Date.now() / 1000) - a); return Math.floor(s / 60) + " min " + Math.floor(s % 60) + " s"; }
const statusChip = s => `<span class="chip ${{done: "ok", failed: "bad", cancelled: "bad", running: "acc", queued: "warn"}[s] || ""}">${esc(s)}</span>`;
function stagesBar(done, running) {
  return `<div class="stages">${STAGE_DIRS.map((d, i) => {
    const on = done.includes(d); const last = on && !done.includes(STAGE_DIRS[i + 1]);
    return `<i class="${on ? (last && running ? "on" : "done") : ""}" title="${STAGES[i]}"></i>`;
  }).join("")}</div>`;
}

// ------------------------------------------------------------------ home
async function home() {
  const v = $("#view");
  v.innerHTML = `
  <section class="hero">
    <h1>What's inside it?</h1>
    <p>Photograph a product. The server identifies it, finds its manuals and parts lists, models every part in 3D and finds where to buy them. It takes about 20–60 minutes.</p>
    <div class="row">
      <button class="btn big" id="shoot">📷 Take photo</button>
      <button class="btn big ghost" id="gallery">🖼 From gallery</button>
    </div>
    <input class="hint" id="hint" placeholder="Optional hint: brand, model or what it is" maxlength="200">
  </section>
  <div id="jobs"></div>
  <h2>Library</h2>
  <div id="lib" class="grid"><div class="empty">Loading…</div></div>`;
  $("#shoot").onclick = () => $("#cam").click();
  $("#gallery").onclick = () => $("#pick").click();
  const [jobs, lib] = await Promise.all([api("/api/jobs"), api("/api/library")]);
  const active = jobs.filter(j => ["queued", "running"].includes(j.status));
  const recent = jobs.filter(j => !["queued", "running"].includes(j.status)).slice(0, 5);
  const jobCard = j => `<a class="card job" href="#/job/${esc(j.id)}">
      <img src="/api/jobs/${esc(j.id)}/photo" alt="">
      <div class="t"><div class="n">${esc(j.product?.name || j.result?.name || j.hint || "New photo")} ${statusChip(j.status)}</div>
      <div class="l">${esc(j.progress.at(-1) || j.error || "Waiting for the server…")}</div>
      ${["queued", "running"].includes(j.status) ? stagesBar(j.stages, j.status === "running") : ""}</div></a>`;
  $("#jobs").innerHTML = (active.length ? `<h2>In progress</h2>${active.map(jobCard).join("")}` : "") +
    (recent.length ? `<h2>Recent scans</h2>${recent.map(jobCard).join("")}` : "");
  $("#lib").innerHTML = lib.map(p => `<a class="tile" href="#/p/${esc(p.slug)}">
      <img loading="lazy" src="${p.thumb ? `/p/${esc(p.slug)}/img/${p.thumb}` : ""}" alt="">
      <div class="t"><div class="n">${esc(p.name)}</div>
      <div class="m">${p.parts} parts · ${p.part_numbers} part no.</div>
      <div>${p.qa ? (p.qa.ok ? '<span class="chip ok">QA pass</span>' : '<span class="chip bad">QA fail</span>') : '<span class="chip warn">unfinished</span>'}${p.viewer ? '<span class="chip">3D</span>' : ""}</div></div></a>`).join("") ||
    `<div class="empty">No teardowns yet.</div>`;
  if (active.length) timer = setTimeout(route, 8000);
}

// ------------------------------------------------------------------ upload
async function shrink(file) {
  try {
    const bmp = await createImageBitmap(file, {imageOrientation: "from-image"});
    const k = Math.min(1, 2048 / Math.max(bmp.width, bmp.height));
    const c = document.createElement("canvas"); c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
    c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height);
    return await new Promise(r => c.toBlob(r, "image/jpeg", 0.9));
  } catch (e) { return file; }
}
async function upload(file) {
  if (!file) return;
  const hint = ($("#hint")?.value || "").trim();
  toast("Uploading photo…", 1500);
  try {
    const blob = await shrink(file);
    const j = await api("/api/jobs?hint=" + encodeURIComponent(hint), {method: "POST", body: blob, headers: {"Content-Type": "image/jpeg"}});
    location.hash = "#/job/" + j.id;
  } catch (e) { toast("Upload failed: " + e.message, 5000); }
}
$("#cam").onchange = e => { upload(e.target.files[0]); e.target.value = ""; };
$("#pick").onchange = e => { upload(e.target.files[0]); e.target.value = ""; };

// ------------------------------------------------------------------ job
async function job(id) {
  const j = await api("/api/jobs/" + id);
  const live = ["queued", "running"].includes(j.status);
  const res = j.result || {};
  $("#view").innerHTML = `
    <a href="#/" class="sub">‹ Back</a>
    <h1>${esc(j.product?.name || res.name || "Scanning…")} ${statusChip(j.status)}</h1>
    <div class="sub">${j.status === "queued" ? "Waiting for the current job to finish" : (j.started ? "Running for " + dur(j.started, j.finished) : "")}${j.hint ? " · hint: " + esc(j.hint) : ""}</div>
    ${stagesBar(j.stages, j.status === "running")}
    <div class="sub">${j.stages.length ? "Reached: " + STAGES[j.stages.length - 1] : "Identifying the object…"}</div>
    ${j.status === "done" && j.slug ? `<div class="row" style="margin:14px 0"><a class="btn big" href="#/p/${esc(j.slug)}">Open teardown ›</a><a class="btn big ghost" href="/p/${esc(j.slug)}/viewer">3D viewer</a></div>` : ""}
    ${res.summary ? `<div class="card"><b>${res.grade ? "Grade " + esc(res.grade) + " · " : ""}${res.parts ?? ""} parts</b><p style="margin:6px 0 0">${esc(res.summary)}</p>
      ${(res.problems || []).length ? `<div class="note">Problems: ${res.problems.map(esc).join(" · ")}</div>` : ""}</div>` : ""}
    ${j.error && j.status !== "done" ? `<div class="card bad">${esc(j.error)}</div>` : ""}
    <h2>Progress</h2>
    <div class="log" id="log">${esc(j.progress.join("\n") || "…")}</div>
    <h2>Your photo</h2>
    <img class="photo" src="/api/jobs/${esc(j.id)}/photo" alt="">
    ${live ? `<div class="row" style="margin-top:14px"><button class="btn ghost small" id="cancel">Cancel job</button></div>` : ""}`;
  const log = $("#log"); log.scrollTop = log.scrollHeight;
  if ($("#cancel")) $("#cancel").onclick = async () => {
    if (!confirm("Cancel this teardown?")) return;
    await api(`/api/jobs/${id}/cancel`, {method: "POST"}); route();
  };
  if (live) timer = setTimeout(route, 5000);
}

// ------------------------------------------------------------------ product
function buyLinks(part, brand) {
  const out = (part.order || []).map(o => {
    const v = o.verified || {};
    const badge = v.sku_found && v.fit_found ? '<span class="ok">✓ verified</span>' : (o.type === "direct" ? '<span class="mut">unverified</span>' : "");
    return `<a href="${esc(o.url)}" target="_blank" rel="noopener"><span><b>${esc(o.vendor || o.type)}</b>${o.sku ? " · " + esc(o.sku) : ""}
      <small>${esc(o.fit ? "fits " + o.fit : "")}${o.note ? " — " + esc(o.note) : ""}</small></span>${badge} ↗</a>`;
  });
  if (part.part_number && !(part.order || []).some(o => /search/.test(o.type || ""))) {
    const q = encodeURIComponent(`${brand || ""} ${part.part_number}`.trim());
    out.push(`<a href="https://www.google.com/search?q=${q}" target="_blank" rel="noopener"><span><b>Search the web</b><small>${esc(brand || "")} ${esc(part.part_number)}</small></span>↗</a>`);
  }
  return out.length ? `<div class="buy">${out.join("")}</div>` : `<div class="note">No order source found for this part.</div>`;
}
async function product(slug) {
  const p = await api("/p/" + slug);
  const srcById = Object.fromEntries(p.sources.map(s => [s.id, s]));
  const caps = {photo: "Your photo", assembled: "Render · assembled", exploded: "Render · exploded", "shot-solid": "Viewer", "shot-exploded": "Exploded",
    "shot-xray": "X-ray", "shot-section": "Section", "shot-drawing": "Drawing", "shot-card": "Part card"};
  const imgs = Object.keys(caps).filter(k => p.images.includes(k));
  const b = p.qa?.basis || {};
  const partsOnly = p.bom.filter(x => (x.kind || "part") === "part" || x.kind === "assembly");
  $("#view").innerHTML = `
    <a href="#/" class="sub">‹ Library</a>
    <h1>${esc(p.name)}</h1>
    <div class="sub">${esc(p.category || "")}${p.confidence != null ? ` · identified at ${Math.round(p.confidence * 100)}%` : ""}</div>
    <div class="gal" style="margin-top:12px">${imgs.map(k => `<figure><img loading="lazy" src="/p/${esc(slug)}/img/${k}" alt=""><figcaption>${caps[k]}</figcaption></figure>`).join("")}</div>
    <div class="row" style="margin:12px 0">
      ${p.viewer ? `<a class="btn big" href="/p/${esc(slug)}/viewer">🧊 Open 3D viewer</a>` : `<span class="chip warn">no 3D viewer yet</span>`}
    </div>
    <div class="stats">
      <div class="stat"><b>${p.parts}</b><span>parts</span></div>
      <div class="stat"><b>${p.part_numbers}</b><span>part numbers</span></div>
      <div class="stat"><b class="${p.qa?.ok ? "ok" : "bad"}">${p.qa ? (p.qa.ok ? "PASS" : "FAIL") : "—"}</b><span>QA</span></div>
    </div>
    <div class="sub">Sizes: ${b.documented || 0} documented · ${b.scaled || 0} scaled from photo · ${b.estimated || 0} estimated</div>
    ${(p.product.order || []).length ? `<h2>Buy the whole product</h2>${buyLinks({order: p.product.order}, p.brand)}` : ""}
    <h2>Parts (${partsOnly.length})</h2>
    <input class="search" id="q" placeholder="Filter parts by name or number">
    <div id="parts">${partsOnly.map(x => `
      <details class="part" data-s="${esc((x.name + " " + (x.part_number || "") + " " + x.id).toLowerCase())}">
        <summary><span class="sw" style="background:${esc(x.color || "#888")}"></span>
          <div class="nm"><div>${esc(x.name)}</div><div class="pn">${esc(x.part_number || "no part number")}${x.qty > 1 ? ` · ×${x.qty}` : ""}</div></div>
          ${(x.order || []).some(o => o.type === "direct") ? '<span class="chip ok">buy</span>' : ""}
          <span class="chip">${esc(x.id)}</span></summary>
        <div class="bd">
          <dl class="kv">
            ${x.kind === "assembly" ? "<dt>Kind</dt><dd>assembly</dd>" : ""}
            ${x.material ? `<dt>Material</dt><dd>${esc(x.material)}</dd>` : ""}
            ${x.dims ? `<dt>Size</dt><dd>${["x", "y", "z", "d", "l"].filter(k => x.dims[k] != null).map(k => `${k} ${x.dims[k]}`).join(" · ")} ${esc(p.units || "mm")}</dd>` : ""}
            <dt>Basis</dt><dd><span class="chip ${x.basis === "documented" ? "ok" : x.basis === "scaled" ? "warn" : ""}">${esc(x.basis || "?")}</span></dd>
            ${x.sold_in ? `<dt>Sold in</dt><dd>${esc(x.sold_in)}</dd>` : ""}
          </dl>
          ${x.basis_note ? `<div class="note">${esc(x.basis_note)}</div>` : ""}
          ${x.notes ? `<div class="note">${esc(x.notes)}</div>` : ""}
          ${buyLinks(x, p.brand)}
          ${(x.sources || []).length ? `<div class="note">Sources: ${x.sources.map(s => srcById[s] ? `<a href="${esc(srcById[s].url)}" target="_blank" rel="noopener">${esc(s)}</a>` : esc(s)).join(", ")}</div>` : ""}
        </div></details>`).join("")}</div>
    <h2>Sources (${p.sources.length})</h2>
    <div class="card src">${p.sources.map(s => `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.id)} · ${esc(s.title || s.url)}<span>${esc(s.intent || "")} · ${esc((s.url || "").split("/")[2] || "")}</span></a>`).join("") || '<div class="mut">none</div>'}</div>
    ${p.files.length ? `<h2>CAD files</h2><div class="row">${p.files.map(f => `<a class="btn ghost small" href="/p/${esc(slug)}/file/${f}">⬇ ${f.toUpperCase()}</a>`).join("")}</div>` : ""}
    ${p.identity_notes ? `<h2>How it was identified</h2><div class="card note">${esc(p.identity_notes)}</div>` : ""}
    ${p.photo_credit ? `<div class="note">Photo: ${esc(p.photo_credit)}</div>` : ""}`;
  $("#q").oninput = e => {
    const q = e.target.value.toLowerCase().trim();
    document.querySelectorAll("#parts .part").forEach(d => d.style.display = !q || d.dataset.s.includes(q) ? "" : "none");
  };
}

// ------------------------------------------------------------------ router
async function route() {
  clearTimeout(timer);
  const h = location.hash.replace(/^#\/?/, "").split("/");
  try {
    if (h[0] === "job" && h[1]) await job(h[1]);
    else if (h[0] === "p" && h[1]) await product(h[1]);
    else await home();
  } catch (e) {
    $("#view").innerHTML = `<div class="card bad">${esc(e.message)}</div><button class="btn ghost" onclick="route()">Retry</button>`;
    $("#net").className = "net bad";
  }
}
let lastHash = null;
window.addEventListener("hashchange", () => { if (location.hash !== lastHash) { lastHash = location.hash; window.scrollTo(0, 0); route(); } });
document.addEventListener("visibilitychange", () => { if (!document.hidden) route(); });
const fab = document.createElement("button"); fab.className = "btn fab"; fab.textContent = "📷"; fab.title = "New scan";
fab.onclick = () => $("#cam").click(); document.body.appendChild(fab);
route();
