import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { toCreasedNormals } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

const $ = s => document.querySelector(s), D = JSON.parse($('#t3d-data').textContent);
const parts = Object.fromEntries(D.parts.map(p => [p.id, p])), stage = $('#stage'), canvas = $('#c');
// Badge text: the diagram's callout; parts without one get a letter (a, b, … z, aa, ab …), never the internal id.
const letter = n => (n >= 26 ? letter(Math.floor(n / 26) - 1) : '') + String.fromCharCode(97 + n % 26);
const tags = (n => Object.fromEntries(D.parts.map(p => [p.id, p.callout || letter(n++)])))(0);
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const R = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.localClippingEnabled = true; R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.05;
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(32, 1, 1, 20000), ctl = new OrbitControls(cam, canvas);
scene.environment = new THREE.PMREMGenerator(R).fromScene(new RoomEnvironment(), .04).texture; scene.environmentIntensity = .75;
const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(-.5, 1, .8); scene.add(sun);
const plane = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0);
const S = { t: 0, mode: 'solid', sel: null, solo: null, hidden: new Set(), labels: true, axis: 'y', sec: .5 };
const nodes = {}; let model, dirty = true, anim = 0;
const bg = () => { scene.background = new THREE.Color(css('--bg')); dirty = true; };
bg(); matchMedia('(prefers-color-scheme:dark)').addEventListener('change', () => { bg(); style(); });

// ---- explode: same formula as stages/06-assemble/plan.py disp()
function disp(k, T) {
  const e = D.instances[k].explode, f = Math.min(1, Math.max(0, T - e.order)) * e.distance, b = e.follow ? disp(e.follow, T) : [0, 0, 0];
  return b.map((v, i) => v + f * e.vector[i]);
}
function ease(T) { const n = Math.floor(T), f = T - n; return n + f * f * (3 - 2 * f); }
function box() { const b = new THREE.Box3(); for (const k in nodes) if (nodes[k].n.visible) b.expandByObject(nodes[k].n); return b; }
function place(t, refit = true) {
  const r0 = refit && model ? sphere() : null; S.t = t;
  for (const k in nodes) { const d = disp(k, ease(t * D.stages)), o = nodes[k]; o.n.position.set(o.p.x + d[0], o.p.y + d[1], o.p.z + d[2]); }
  model.updateMatrixWorld(true);
  if (r0) { const r1 = sphere(), off = cam.position.clone().sub(ctl.target).multiplyScalar(r1.radius / (r0.radius || 1)); ctl.target.add(r1.center.clone().sub(r0.center)); cam.position.copy(ctl.target).add(off); }
  $('#ex').value = Math.round(t * 1000); $('#play').textContent = t > .5 ? 'Assemble' : 'Explode'; section(); dirty = true;
}
const sphere = () => box().getBoundingSphere(new THREE.Sphere());
function fit(dir) {
  const s = sphere(), v = (dir || cam.position.clone().sub(ctl.target)).normalize(), W = stage.clientWidth, H = stage.clientHeight;
  // usable window: below the title, above the toolbar, between the label columns
  const top = $('#title').offsetHeight + 16, bot = $('#bar').offsetHeight + 22, side = Math.min(labelSide(), W * .3), uw = W - 2 * side, uh = H - top - bot;
  cam.setViewOffset(W, H, 0, (bot - top) / 2, W, H); ctl.target.copy(s.center);
  const tv = Math.tan(cam.fov * Math.PI / 360), cs = corners(); let d = s.radius * 1.2;
  for (let n = 0; n < 24; n++) { cam.position.copy(s.center).addScaledVector(v, d); cam.lookAt(s.center); cam.updateMatrixWorld(); let k = 0;
    for (const c of cs) { const q = c.clone().applyMatrix4(cam.matrixWorldInverse), z = Math.max(1e-3, -q.z); k = Math.max(k, Math.abs(q.y) / z / tv * H / uh, Math.abs(q.x) / z / tv * H / uw); }
    if (Math.abs(k - 1) < .01) break; d *= .5 + .5 * k; }
  cam.near = s.radius / 50; cam.far = s.radius * 60; cam.updateProjectionMatrix(); dirty = true;
}
function corners() { const out = []; for (const k in nodes) { if (!nodes[k].n.visible) continue; const b = new THREE.Box3().setFromObject(nodes[k].n); for (let i = 0; i < 8; i++) out.push(new THREE.Vector3(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z)); } return out; }
function secDefault() { const b = box(), c = { x: 'x', z: 'y', y: 'z' }[S.axis], lo = b.min[c], hi = b.max[c], f = -lo / (hi - lo); S.sec = S.axis !== 'z' && f > .05 && f < .95 ? f : .5; $('#sec').value = S.sec * 1000; }
function section() {
  const b = box(), a = S.axis; plane.normal.set(a === 'x' ? -1 : 0, a === 'z' ? -1 : 0, a === 'y' ? -1 : 0);
  const c = { x: 'x', z: 'y', y: 'z' }[a], lo = b.min[c], hi = b.max[c]; plane.constant = lo + (hi - lo) * S.sec;
}
function style() {
  const dim = S.sel && S.mode !== 'drawing';
  for (const k in nodes) {
    const o = nodes[k], pid = D.instances[k].part, on = S.sel === pid || inAsm(pid, S.sel);
    o.n.visible = !S.hidden.has(pid) && (!S.solo || S.solo === pid || inAsm(pid, S.solo));
    const sec = S.mode === 'section', clip = sec ? [plane] : null;
    for (const m of o.m) {
      const M = m.material; M.clippingPlanes = clip; M.wireframe = false; M.transparent = S.mode === 'xray' && !on; M.opacity = M.transparent ? .16 : 1; M.depthWrite = !M.transparent;
      M.color.copy(S.mode === 'drawing' ? new THREE.Color(css('--panel')) : m.userData.base); M.metalness = S.mode === 'drawing' ? 0 : m.userData.metal; M.envMapIntensity = 1;
      M.emissive.set(on ? css('--acc') : '#000'); M.emissiveIntensity = on ? (S.mode === 'drawing' ? .5 : .38) : 0;
      if (dim && !on && S.mode === 'solid') M.color.lerp(new THREE.Color(css('--bg')), .35);
      M.needsUpdate = true;
      m.userData.cap.visible = sec; m.userData.cap.material.clippingPlanes = clip;
      const E = m.userData.edge; E.material.clippingPlanes = clip; E.material.color.set(on ? css('--acc') : S.mode === 'drawing' ? css('--ink') : '#0b0f0e'); E.material.opacity = S.mode === 'drawing' ? .95 : S.mode === 'xray' ? .35 : .28;
    }
  }
  dirty = true;
}
function inAsm(pid, a) { for (let p = parts[pid]; a && p; p = parts[p.parent]) if (p.id === a) return true; return false; }

// ---- labels
const svg = $('#leaders'), box2 = $('#labels'), lbs = {}, GAP = 6;
const rows_ = (top, bot) => Math.max(1, Math.floor((bot - top) / 26)), lbTop = () => $('#title').offsetHeight + 18, lbBot = () => stage.clientHeight - $('#bar').offsetHeight - 26;
// Width the label columns take on each side, worst case (every column as wide as the widest label), so fit() keeps the model clear of them.
function labelSide() {
  const ids = Object.keys(lbs).filter(id => Object.keys(nodes).some(k => D.instances[k].part === id && nodes[k].n.visible));
  if (!S.labels || !ids.length) return 16;
  let w = 0; for (const id of ids) { const b = lbs[id], d = b.style.display; b.style.display = 'flex'; w = Math.max(w, b.offsetWidth); b.style.display = d; }
  return 10 + Math.ceil(Math.ceil(ids.length / 2) / rows_(lbTop(), lbBot())) * (w + GAP) + 8;
}
D.parts.filter(p => p.kind !== 'assembly').forEach(p => { const b = el('button', 'lb'); b.append(el('b', '', tags[p.id]), el('span', '', p.name)); b.title = p.name; b.setAttribute('aria-label', p.name); b.onclick = () => select(p.id); box2.append(b); lbs[p.id] = b; });
function labels() {
  svg.replaceChildren(); const W = stage.clientWidth, H = stage.clientHeight, top = lbTop(), bot = lbBot(), L = [], Rr = [];
  const full = {};
  for (const id in lbs) {
    lbs[id].style.display = 'none'; if (!S.labels) continue;
    const ks = Object.keys(nodes).filter(k => D.instances[k].part === id && nodes[k].n.visible); if (!ks.length) continue;
    const v = new THREE.Box3().setFromObject(nodes[ks[0]].n).getCenter(new THREE.Vector3());
    if (S.mode === 'section' && plane.distanceToPoint(v) < -1) continue;
    const q = v.clone().project(cam); if (q.z > 1) continue;
    full[id] = { id, x: (q.x + 1) / 2 * W, y: (1 - q.y) / 2 * H };
  }
  // balance the two columns so neither overflows
  const all = Object.values(full).sort((a, b) => a.x - b.x), half = Math.ceil(all.length / 2); all.forEach((a, i) => (i < half ? L : Rr).push(a));
  for (const [col, right] of [[L, false], [Rr, true]]) {
    col.sort((a, b) => a.y - b.y); const h = 26, room = rows_(top, bot), cols = Math.ceil(col.length / room);
    col.forEach((a, i) => { a.c = i % cols; });
    for (let c = 0, off = 10; c < cols; c++) {
      const list = col.filter(a => a.c === c); let y = top;
      list.forEach((a, i) => { a.ly = Math.max(y, Math.min(a.y - 12, bot - h * (list.length - i))); y = a.ly + h; });
      let w = 0; list.forEach(a => { const b = lbs[a.id]; b.style.display = 'flex'; w = Math.max(w, b.offsetWidth); });
      list.forEach(a => { const b = lbs[a.id], bw = b.offsetWidth, x = right ? W - off - bw : off; b.style.left = x + 'px'; b.style.top = a.ly + 'px'; b.classList.toggle('on', S.sel === a.id);
        const ln = document.createElementNS(svg.namespaceURI, 'line'), dot = document.createElementNS(svg.namespaceURI, 'circle'), on = S.sel === a.id ? 'on' : '';
        for (const [k, v] of Object.entries({ x1: right ? x : x + bw, y1: a.ly + 12, x2: a.x, y2: a.y, class: on })) ln.setAttribute(k, v);
        for (const [k, v] of Object.entries({ cx: a.x, cy: a.y, r: on ? 4 : 2.5, class: on })) dot.setAttribute(k, v); svg.append(ln, dot); });
      off += w + GAP;
    }
  }
}

// ---- side panel
const safe = u => /^https:\/\//.test(u) ? u : null;
function buys(list) {
  const w = el('div', 'buy');
  for (const o of list || []) {
    const a = el('a', o.type), tel = o.type === 'phone', href = tel ? 'tel:' + o.tel : safe(o.url); if (!href) continue;
    a.href = href; if (!tel) { a.target = '_blank'; a.rel = 'noopener noreferrer'; }
    const n = tel ? o.tel.replace(/^\+1(\d{3})(\d{3})(\d{4})$/, '1-$1-$2-$3') : '';
    a.append(el('b', '', tel ? `Call ${n}` : o.type === 'direct' ? `Order from ${o.vendor}` : o.vendor === 'Web search' ? 'Search the web for it' : `Check at ${o.vendor}`));
    a.append(el('small', '', [tel ? `${o.vendor}. Ask for ${o.sku}` : o.type === 'direct' ? `SKU ${o.sku}` : o.sku, o.note, o.verified && (o.verified.in_stock === false ? 'OUT OF STOCK when checked' : o.verified.in_stock ? 'in stock' : null), o.verified && `checked ${o.verified.checked_at.slice(0, 10)}`].filter(Boolean).join(' · '))); w.append(a);
  } return w;
}
function card() {
  const c = $('#card'); c.replaceChildren(); const p = parts[S.sel];
  if (!p) {
    const i = el('img', 'ph'); i.src = $('#photo').src; i.alt = 'Source photo'; c.append(i, el('h2', '', D.product.name), el('p', 'mute', `${D.product.brand} ${D.product.model}. Tap a part for its number and where to order it.`));
    if (D.identity.notes) c.append(el('p', 'mute', D.identity.notes)); if (D.photo_credit) c.append(el('p', 'mute', 'Photo: ' + D.photo_credit)); c.append(buys(D.product.order)); return;
  }
  c.append(el('h2', '', p.name), el('p', 'mute', [p.callout && 'Item ' + p.callout, 'qty ' + p.qty, p.material].filter(Boolean).join(' · ')));
  if (p.part_number) { const r = el('div', 'pn'), b = el('button', '', 'Copy'); b.onclick = async () => { try { await navigator.clipboard.writeText(p.part_number); } catch { const s = getSelection(); s.selectAllChildren(r.firstChild); document.execCommand('copy'); } b.textContent = 'Copied'; }; r.append(el('code', '', p.part_number), b); c.append(r); }
  if (p.basis) c.append(el('span', 'bad ' + p.basis, { documented: 'Documented size', scaled: 'Scaled from images', estimated: 'Estimated' }[p.basis]));
  if (p.bbox_mm) c.append(el('span', 'bad', p.bbox_mm.map(v => +v.toFixed(1)).join(' × ') + ' mm'));
  if (p.basis_note) c.append(el('p', 'mute', p.basis_note)); if (p.notes) c.append(el('p', '', p.notes));
  for (const s of p.sold_in || []) { const r = el('p', '', 'Comes in: '), b = el('button', '', `${parts[s].name} (${parts[s].part_number || s})`); b.onclick = () => select(s); r.append(b); c.append(r); }
  for (const k of D.captive) if (k.mover === p.id && k.why !== 'same') c.append(el('p', 'mute', 'Assembly note: ' + k.why + '.'));
  c.append(buys(p.order)); for (const s of p.source_links) { const q = el('p', 'mute', 'Source: '), a = el('a', 'src', s.title); if (safe(s.url)) { a.href = s.url; a.target = '_blank'; a.rel = 'noopener noreferrer'; } q.append(a); c.append(q); }
  const acts = el('div', 'acts'), iso = el('button', '', S.solo === p.id ? 'Show all' : 'Isolate'), hid = el('button', '', S.hidden.has(p.id) ? 'Show' : 'Hide'), back = el('button', '', 'Clear');
  iso.onclick = () => { S.solo = S.solo === p.id ? null : p.id; style(); fit(); card(); }; hid.onclick = () => { S.hidden.has(p.id) ? S.hidden.delete(p.id) : S.hidden.add(p.id); style(); card(); rows(); }; back.onclick = () => { S.solo = null; S.hidden.clear(); select(null); fit(); };
  if (p.kind !== 'assembly') acts.append(iso, hid); else acts.append(iso); acts.append(back); c.append(acts);
}
function rows() {
  const l = $('#list'); l.replaceChildren();
  for (const p of D.parts) { const b = el('button', `it${p.kind === 'assembly' ? ' asm' : ''}${S.sel === p.id ? ' on' : ''}${S.hidden.has(p.id) ? ' hid' : ''}`), m = el('span', '', p.name); if (p.part_number) m.append(el('code', '', p.part_number)); b.append(el('i', '', tags[p.id]), m, el('em', '', '×' + p.qty)); b.onclick = () => select(p.id); l.append(b); }
  // one badge column for the whole list, as wide as the longest callout ("21/22/24")
  l.style.setProperty('--tw', Math.max(62, ...[...l.querySelectorAll('.it i')].map(i => i.scrollWidth + 2)) + 'px');
}
function select(id) { S.sel = id; document.body.classList.remove('shut'); style(); card(); rows(); $('#panel').scrollTop = 0; }
function mode(m) { S.mode = m; document.querySelectorAll('#modes button').forEach(b => b.classList.toggle('on', b.dataset.m === m)); $('#secrow').hidden = m !== 'section'; if (m === 'section') secDefault(); section(); style(); }

// ---- controls
$('#title h1').textContent = D.product.name; $('#title p').textContent = `${D.product.brand} · ${D.parts.filter(p => p.kind !== 'assembly').length} parts`; document.title = D.product.name + ' teardown';
document.querySelectorAll('#modes button').forEach(b => b.onclick = () => mode(b.dataset.m));
document.querySelectorAll('#axis button').forEach(b => b.onclick = () => { S.axis = b.dataset.a; document.querySelectorAll('#axis button').forEach(x => x.classList.toggle('on', x === b)); secDefault(); section(); dirty = true; });
$('#ex').oninput = e => { anim = 0; place(e.target.value / 1000); }; $('#sec').oninput = e => { S.sec = e.target.value / 1000; section(); dirty = true; };
$('#play').onclick = () => { const to = S.t > .5 ? 0 : 1; if (matchMedia('(prefers-reduced-motion:reduce)').matches) return place(to); const from = S.t, t0 = performance.now(), dur = 700 * D.stages * Math.abs(to - from), me = ++anim; const step = n => { if (me !== anim) return; const f = Math.min(1, (n - t0) / dur); place(from + (to - from) * f); if (f < 1) requestAnimationFrame(step); }; requestAnimationFrame(step); };
$('#lab').onclick = e => { S.labels = !S.labels; e.target.setAttribute('aria-pressed', S.labels); dirty = true; }; $('#fit').onclick = () => fit(); $('#grip').onclick = () => document.body.classList.toggle('shut');
ctl.addEventListener('change', () => dirty = true); let down;
canvas.addEventListener('pointerdown', e => down = [e.clientX, e.clientY]);
canvas.addEventListener('pointerup', e => { if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 6) return; const r = canvas.getBoundingClientRect(), rc = new THREE.Raycaster(); rc.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2), cam);
  const h = rc.intersectObjects(Object.values(nodes).filter(o => o.n.visible).flatMap(o => o.m), false).find(h => S.mode !== 'section' || plane.distanceToPoint(h.point) >= 0); select(h ? D.instances[h.object.userData.k].part : null); });
new ResizeObserver(() => { const w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return; R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); if (model) fit(); dirty = true; }).observe(stage);
function draw() { ctl.update(); cam.updateMatrixWorld(); R.render(scene, cam); labels(); dirty = false; }
(function loop() { requestAnimationFrame(loop); if (dirty && model) draw(); })();

const gc = new Map(), creased = g => { if (!gc.has(g)) gc.set(g, toCreasedNormals(g, Math.PI / 5)); return gc.get(g); };
const bin = Uint8Array.from(atob($('#t3d-glb').textContent.trim()), c => c.charCodeAt(0));
new GLTFLoader().parse(bin.buffer, '', g => {
  model = g.scene; model.scale.setScalar(1000); scene.add(model); model.updateMatrixWorld(true);
  for (const k in D.instances) {
    const n = model.getObjectByName(k); if (!n) throw new Error('missing node ' + k); const ms = []; n.traverse(m => { if (m.isMesh) ms.push(m); });
    for (const m of ms) {
      m.geometry = creased(m.geometry); m.material = m.material.clone(); m.material.side = THREE.FrontSide; m.material.flatShading = false; m.userData = { k, base: m.material.color.clone(), metal: m.material.metalness };
      m.material.polygonOffset = true; m.material.polygonOffsetFactor = 1; m.material.polygonOffsetUnits = 1;
      const cap = new THREE.Mesh(m.geometry, new THREE.MeshBasicMaterial({ color: m.material.color.clone().lerp(new THREE.Color('#c8440b'), .35), side: THREE.BackSide })); cap.visible = false; cap.raycast = () => { }; m.add(cap); m.userData.cap = cap;
      const e = new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry, 28), new THREE.LineBasicMaterial({ transparent: true })); e.raycast = () => { }; m.add(e); m.userData.edge = e;
    }
    nodes[k] = { n, p: n.position.clone(), m: ms };
  }
  rows(); card(); style(); place(0, false); fit(new THREE.Vector3(-.75, .55, 1)); draw();
  window.__t3d = { ready: true, tags: () => tags, ids: () => Object.keys(nodes), setExplode: t => { anim++; place(t); fit(); draw(); }, setMode: m => { mode(m); draw(); }, select: id => { select(id); draw(); },
    positions: () => Object.fromEntries(Object.entries(nodes).map(([k, o]) => [k, o.n.position.toArray()])), size: () => box().getSize(new THREE.Vector3()).toArray(), view: (x, y, z) => { fit(new THREE.Vector3(x, y, z)); draw(); },
    planeAt: () => plane.constant, modelRect: () => { draw(); const W = stage.clientWidth, H = stage.clientHeight, r = [1e9, 1e9, -1e9, -1e9]; for (const o of Object.values(nodes)) for (const m of o.m) { const a = m.geometry.attributes.position, v = new THREE.Vector3(); for (let i = 0; i < a.count; i += 3) { v.fromBufferAttribute(a, i).applyMatrix4(m.matrixWorld).project(cam); const x = (v.x + 1) / 2 * W, y = (1 - v.y) / 2 * H; r[0] = Math.min(r[0], x); r[1] = Math.min(r[1], y); r[2] = Math.max(r[2], x); r[3] = Math.max(r[3], y); } } return r; },
    labelRects: () => { draw(); return Object.values(lbs).filter(b => b.style.display !== 'none').map(b => { const r = b.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }); },
    px: () => { draw(); const g = R.getContext(), w = g.drawingBufferWidth, h = g.drawingBufferHeight, a = new Uint8Array(w * h * 4); g.readPixels(0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, a); return a; },
    pixels() { const a = this.px(); let n = 0; for (let i = 0; i < a.length; i += 4) if (Math.abs(a[i] - a[0]) + Math.abs(a[i + 1] - a[1]) + Math.abs(a[i + 2] - a[2]) > 24) n++; return n / (a.length / 4); },
    hash() { const a = this.px(); let h = 0; for (let i = 0; i < a.length; i += 4) h = (h * 31 + a[i] + a[i + 1] * 3) | 0; return h; } };
}, e => { throw e; });
