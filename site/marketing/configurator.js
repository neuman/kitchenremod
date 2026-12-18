// The configurator on the marketing page. Yours to edit.
//
// It reads assets/twin.json, which `nopekit site build` generates from
// model/kitchen.py (views/twin.py). Every cabinet position, every quantity and
// every layout answer in that file is the model's. This script draws them, looks
// options up, and adds the bill up. It is a what-if: only the RECORDED design is
// checked by nopekit's gates, and the page says so whenever you leave it.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { RectAreaLightUniformsLib } from "three/addons/lights/RectAreaLightUniformsLib.js";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { GTAOPass } from "three/addons/postprocessing/GTAOPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";

const $ = (s, r = document) => r.querySelector(s);
const el = (tag, attrs = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") n.className = v;
    else if (k === "text") n.textContent = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) n.setAttribute(k, v === true ? "" : v);
  }
  for (const k of kids.flat()) if (k != null) n.append(k);
  return n;
};
const usd = (n) => "$" + Math.round(n).toLocaleString("en-US");
const signed = (n) => (Math.abs(n) < 0.5 ? "same" : (n > 0 ? "+" : "−") + usd(Math.abs(n)));
const STORE = "edmonds-kitchen-config-v3";
const PRICE_KEY = { cab_line: "usd_lf", cab_install: "usd_lf", handles: "usd_each", counter: "usd_sqft",
  backsplash: "usd_sqft", sink: "usd", faucet: "usd", hood: "usd", knife_strip: "usd", floor: "usd_sqft", floor_removal: "usd_sqft" };
const UNIT = { cab_line: "linear ft", cab_install: "linear ft", handles: "each", counter: "sq ft",
  backsplash: "sq ft", sink: "each", faucet: "each", hood: "each", knife_strip: "each", floor: "sq ft", floor_removal: "sq ft" };
const BEGRIPA = { white: "#F4F4F0", yellow: "#F5D33B", "light blue": "#9CC4E4", "light red": "#EF6B6B", lilac: "#B79CE0" };
const BEGRIPA_MIX = ["yellow", "light blue", "light red", "lilac", "white"];     // "mixed": one colour after another along each run
const BEGRIPA_MIX_SW = "conic-gradient(" + BEGRIPA_MIX.map((n, i) => BEGRIPA[n] + " " + i * 72 + "deg " + (i + 1) * 72 + "deg").join(", ") + ")";
const FLOOR_KIND = { lvp: "LVP", hybrid: "Hybrid plank", solid: "Solid hardwood", engineered: "Engineered hardwood" };
const BASIS = { seen: "seen online", tag: "store tag", estimate: "estimate", quote: "contractor's quote" };

let T = null;          // twin.json
let S = null;          // the selection
let view = { people: "none", flow: false, doors: false, furniture: true, clutter: true, cam: "overview", begripa: "yellow", explode: 0, labels: false };

// ---------------------------------------------------------------- state
function recorded() {
  const r = T.recorded;
  return { fridge_at: r.fridge_at, pantry: r.pantry, island_len: r.island_len, island_top_d: r.island_top_d,
    island_aisle: r.island_aisle, prep_sink: r.prep_sink, island_waterfall: r.island_waterfall, microwave_at: r.microwave_at,
    cab_line: r.cab_line, lower_color: r.lower_color, upper_color: r.upper_color, handles: r.handles,
    cab_install: r.cab_install, counter: r.counter, backsplash: r.backsplash, splash_kiln: r.splash_kiln, splash_vita: r.splash_vita, splash_grout: r.splash_grout,
    sink: r.sink, faucet: r.faucet, hood: r.hood, knife_strip: r.knife_strip,
    floor: r.floor, floor_removal: r.floor_removal, managed_by: r.managed_by };
}
// the Kiln wedge's glazes and the Vita blend matter only when that backsplash is the one chosen
const SPLASH_OF = { splash_kiln: ["kiln_wedge"], splash_vita: ["vita_mosaic", "element_4in"], splash_grout: ["vita_mosaic", "element_4in"] };
// a Vita backsplash's grout: the one chosen, or the tile's own; and its price, a blend of our own at 1 in being a custom mix (model: splash_grout(), splash_price())
const splashGrout = (s) => s.splash_grout || T.catalog.backsplash[s.backsplash].grout_default || "white";
function splashPrice(s) {
  const o = T.catalog.backsplash[s.backsplash];
  return o.custom_usd_sqft && o.blends[s.splash_vita].custom ? o.custom_usd_sqft : o.usd_sqft;
}
const kilnGlazes = (s) => (s.splash_kiln || "").split(",").map((g) => g.trim()).filter(Boolean);
// the backsplash as the bill names it (model/kitchen.py, splash_label())
function splashLabel(s) {
  const o = T.catalog.backsplash[s.backsplash];
  if (s.backsplash === "kiln_wedge") {
    const n = kilnGlazes(s).map((g) => o.glazes[g].name);
    return o.label + ": " + (n.length === 1 ? n[0] : n.slice(0, -1).join(", ") + " and " + n.at(-1));
  }
  if (o.blends) return o.label + ": " + o.blends[s.splash_vita].name + " blend, " + o.grouts[splashGrout(s)].name.toLowerCase() + " grout";
  return o.label;
}
function normalise(s) {
  // keep a selection inside what the model offers
  if (s.island_len === 0) { s.prep_sink = false; s.island_waterfall = "none"; s.island_top_d = 40; s.island_aisle = 48; if (s.microwave_at === "island") s.microwave_at = "counter"; }
  // a choice saved in this browser whose option the catalog no longer offers goes back to the recorded one
  for (const k of ["cab_install", "counter", "backsplash", "sink", "faucet", "hood", "knife_strip", "floor", "floor_removal", "managed_by", "island_waterfall"])
    if (!T.catalog[k][s[k]]) s[k] = T.recorded[k];
  { const k = T.catalog.backsplash.kiln_wedge, g = [...new Set(kilnGlazes(s).filter((x) => k && k.glazes[x]))].slice(0, k ? k.max_glazes : 4);
    s.splash_kiln = g.length ? g.join(",") : T.recorded.splash_kiln; }
  if (!(T.catalog.backsplash.vita_mosaic && T.catalog.backsplash.vita_mosaic.blends[s.splash_vita])) s.splash_vita = T.recorded.splash_vita;
  if (s.splash_grout && !(T.catalog.backsplash.vita_mosaic && T.catalog.backsplash.vita_mosaic.grouts[s.splash_grout])) s.splash_grout = "";
  if (s.fridge_at === "alcove" && s.knife_strip === "fridge_panel") s.knife_strip = "backsplash";     // no housing to hang it on
  if (s.fridge_at === "alcove") { s.pantry = "open"; if (s.microwave_at === "pantry") s.microwave_at = "counter"; }
  const line = T.catalog.cab_line[s.cab_line];
  if (!line.lower.includes(s.lower_color)) s.lower_color = line.lower[0];
  if (!line.upper.includes(s.upper_color)) s.upper_color = line.upper[0];
  if (!line.handles.includes(s.handles)) s.handles = line.handles[0];
  return s;
}
// the ends of the island its top turns down at (model/kitchen.py, waterfall_ends())
const waterfallEnds = (s) => (s.island_len ? { none: [], south: ["south"], both: ["north", "south"] }[s.island_waterfall] || [] : []);
const keyOf = (s) => [s.fridge_at, s.pantry, s.island_len, s.island_top_d, s.island_aisle, s.prep_sink ? 1 : 0, s.microwave_at].join("|");
const layoutOf = (s) => T.layouts[keyOf(s)];
const isRecorded = (s) => Object.entries(recorded()).every(([k, v]) => s[k] === v || (SPLASH_OF[k] && !SPLASH_OF[k].includes(s.backsplash)));

// ---------------------------------------------------------------- money
function bill(s) {
  const L = layoutOf(s), cat = T.catalog, m = T.money;
  let lines = [];
  const add = (group, qty, label, price0) => {
    const o = cat[group][s[group]], price = price0 ?? o[PRICE_KEY[group]];
    const ext = Math.round(qty * price * 100) / 100;
    if (ext > 0) lines.push({ group, ref: group === "cab_line" ? "cabinets" : group, label: label || o.label, qty, unit: UNIT[group], price, ext, vendor: o.vendor, url: o.url, basis: o.v });
  };
  add("cab_line", L.qty.cab_line);
  add("cab_install", L.qty.cab_install, "Cabinets: " + cat.cab_install[s.cab_install].label.toLowerCase());
  add("handles", L.qty.handles);
  add("counter", L.qty.counter, "Countertop, installed: " + cat.counter[s.counter].label);
  const ends = waterfallEnds(s).length, isl = L.boxes.map((i) => T.boxes[i]).find((b) => b.id === "isl_top");
  if (ends && isl) {      // each end: the top's depth across, counter height tall, at the counter's rate; and its mitre (model: bom_lines)
    const t = cat.counter[s.counter], wf = cat.island_waterfall[s.island_waterfall];
    const qty = Math.round(ends * isl.dx * isl.z / 144 * 100) / 100;
    lines.push({ group: "island_waterfall", ref: "waterfall_slab", label: "Island waterfall ends, installed: " + t.label, qty, unit: "sq ft", price: t.usd_sqft, ext: Math.round(qty * t.usd_sqft * 100) / 100, vendor: t.vendor, url: t.url, basis: t.v });
    lines.push({ group: "island_waterfall", ref: "waterfall_mitre", label: "Waterfall mitre and fabrication, per end", qty: ends, unit: "each", price: wf.usd_end, ext: ends * wf.usd_end, vendor: wf.vendor, url: wf.url, basis: wf.v });
  }
  add("backsplash", L.qty.backsplash, "Backsplash, installed: " + splashLabel(s), splashPrice(s));
  add("sink", 1); add("faucet", 1); add("hood", 1, "Vent hood: " + cat.hood[s.hood].label); add("knife_strip", 1, "Magnetic knife strip: " + cat.knife_strip[s.knife_strip].label.toLowerCase());
  for (const [ref, label, ext, vendor, url, basis] of L.fixed) if (!ref.startsWith("floor") && ref !== "baseboard") lines.push({ group: "work", ref, label, ext, vendor, url, basis });
  const fl = cat.floor[s.floor];
  add("floor", Math.round(m.floor_area * (1 + (fl.waste ?? m.floor_waste)) * 100) / 100, (FLOOR_KIND[fl.kind || "lvp"]) + ": " + fl.label);
  for (const [ref, label, ext, vendor, url, basis] of L.fixed) if (ref.startsWith("floor") || ref === "baseboard") {
    // a floor that is not click LVP is laid at its own rate (model/kitchen.py, bom_lines)
    if (ref === "floor_labor" && fl.install) lines.push({ group: "floor_work", ref, label: fl.install.label, ext: Math.round(m.floor_area * fl.install.usd_sqft * 100) / 100, vendor, url: fl.install.url, basis });
    else lines.push({ group: "floor_work", ref, label, ext, vendor, url, basis });
  }
  add("floor_removal", m.floor_area, "Old bamboo: " + cat.floor_removal[s.floor_removal].label.toLowerCase());
  if (cat.managed_by[s.managed_by].quote_usd) lines = quoted(s, lines, cat.managed_by[s.managed_by]);
  const sub = lines.reduce((a, l) => a + l.ext, 0);
  const markup = sub * cat.managed_by[s.managed_by].markup;
  const cont = (sub + markup) * m.contingency;
  const tax = (sub + markup + cont) * m.tax;
  const total = sub + markup + cont + tax + m.permits;
  const floorGroups = ["floor", "floor_work", "floor_removal"];
  const floors = lines.filter((l) => floorGroups.includes(l.group)).reduce((a, l) => a + l.ext, 0);
  const quote = lines.filter((l) => l.group === "quote").reduce((a, l) => a + l.ext, 0);
  return { lines, sub, markup, cont, tax, permits: m.permits, total, floors, quote, kitchen: sub - floors - quote };
}
// A contractor's quote (model/kitchen.py quoted()): the quote first, as one line, then every line it does not cover.
// A backsplash it sets keeps only the tile's price.
function quoted(s, lines, q) {
  const out = [{ group: "quote", ref: "quote", label: q.quote_desc, ext: q.quote_usd, vendor: q.vendor, url: q.url, basis: q.v }];
  for (const l of lines) {
    if (q.covers.includes(l.ref) || (l.ref === "counter" && q.covers_counter.includes(s.counter))) continue;
    if (l.ref === "backsplash" && q.splash_tile.includes(s.backsplash)) {
      const o = T.catalog.backsplash[s.backsplash], price = Math.max(0, splashPrice(s) - q.splash_labour_usd_sqft);
      out.push({ ...l, label: "Backsplash tile, set by the quote's tiler: " + splashLabel(s), price, ext: Math.round(l.qty * price * 100) / 100,
        vendor: o.vendor.includes(";") ? o.vendor.split(";").at(-1).trim() : "a tile shop", url: o.url, basis: "estimate" });
      continue;
    }
    out.push(l);
  }
  return out;
}
const totalWith = (patch) => bill(normalise({ ...S, ...patch })).total;

// ---------------------------------------------------------------- what-if checks
function checks(s) {
  const L = layoutOf(s), C = T.claims, line = T.catalog.cab_line[s.cab_line], b = bill(s), out = [];
  const row = (lens, id, ok, value, note) => out.push({ lens, id, ok, statement: C[id].statement, value, note });
  const lay = (lens, id, fmt) => { const c = L.checks[id]; if (c) row(lens, id, c.ok, fmt(c.value)); };
  row("Budget", "C1", b.total <= C.C1.limit, usd(b.total) + " of " + usd(C.C1.limit));
  lay("One cook, a weeknight", "C3", (v) => v.toFixed(1) + " ft longest (max 9)");
  lay("One cook, a weeknight", "C4", (v) => v.toFixed(1) + " ft in all (max 26)");
  lay("One cook, a weeknight", "C5", (v) => v + " in (min 42)");
  lay("One cook, a weeknight", "C7", (v) => v + " in (min 21)");
  lay("Several cooks, a holiday", "C6", (v) => v + " in (min 48)");
  lay("The children", "C8", (v) => v + " seats (min 2)");
  lay("The children", "C9", (v) => v + " in (min 15)");
  lay("The children", "C10", (v) => (v <= 0 ? Math.abs(v).toFixed(1) + " in inside reach" : v.toFixed(1) + " in above reach"));
  const unmet = [];
  if (!line.gloss) unmet.push("not high gloss (" + line.sheen + ")");
  if (s.lower_color === s.upper_color) unmet.push("one colour, not two");
  row("Gloss two-tone", "C11", unmet.length === 0, unmet.length ? unmet.join("; ") : "gloss, both colours offered");
  lay("Fits the room", "C12", (v) => v + " in off (max 0.25)");
  lay("Fits the room", "C13", (v) => v + " in (min 1)");
  lay("Fits the room", "C15", (v) => (v ? v + " overlapping: " + L.hits.slice(0, 2).map((p) => p.join(" / ")).join("; ") : "nothing overlaps"));
  lay("Fits the room", "C16", (v) => (v ? v + " blocked: " + L.blocked.slice(0, 2).map((p) => p[0].replace(":", " ") + " by " + p[1]).join("; ") : "all " + L.opens.length + " open"));
  lay("Several cooks, a holiday", "C17", (v) => v + " in narrowest (min 36)");
  const wear = T.catalog.floor[s.floor].wear;
  row("Floors", "C14", wear != null && wear >= C.C14.limit, wear == null ? "wear layer not read: ask (min " + C.C14.limit + " mil)" : (T.catalog.floor[s.floor].wear_v === "estimate" ? "about " : "") + wear + " mil (min " + C.C14.limit + ")");
  const N = T.stows[L.stow].notes, some = (a, n = 2) => a.slice(0, n).join("; ") + (a.length > n ? "; and " + (a.length - n) + " more" : "");
  lay("A place for everything", "C18", (v) => (v ? v + " with no place: " + some(N.unplaced) : "all " + T.things.length + " things have a place"));
  lay("A place for everything", "C19", (v) => (v ? "together in: " + some(N.mixed) : "no cabinet holds both"));
  lay("A place for everything", "C20", (v) => (v ? v + " split: " + some(N.split) : "every kind in one place"));
  lay("A place for everything", "C21", (v) => v.toFixed(1) + " ft at most (max 5): " + N.far.split(",")[0].toLowerCase());
  lay("A place for everything", "C22", (v) => (v <= 0 ? Math.abs(v).toFixed(1) + " in under the shoulder" : v.toFixed(1) + " in above the shoulder"));
  lay("A place for everything", "C23", (v) => (v >= 0 ? v.toFixed(1) + " in above their reach" : Math.abs(v).toFixed(1) + " in inside their reach"));
  const notes = [];
  if (line.integrated === "ask") notes.push("The integrated handle on this line is seen in one image only. Ask the maker before ordering (claim A4).");
  if (line.integrated === false) notes.push("This line has no integrated handle.");
  if (line.integrated === true && s.handles !== "integrated") notes.push("You chose added handles on a line that has an integrated one.");
  if (s.prep_sink) notes.push("The island sink needs a drain through the floor. A plumber must confirm it (claim A5).");
  if (!s.prep_sink && s.fridge_at === "hall") notes.push("Without an island sink the cook walks " + L.cleanup_ft + " ft from the refrigerator to the sink.");
  if (s.island_len > 0) notes.push("The island's seat edge is " + L.east_in + " in inside the post line. Check the dining table leaves 44 in behind the stools (claim P3).");
  { const f = T.catalog.faucet[s.faucet], top = 36 + f.h_in; if (top > 54) notes.push("The " + f.label.split(",")[0] + " stands " + f.h_in.toFixed(1) + " in tall, so its top is " + (top - 54).toFixed(1) + " in above the window sill and in front of the glass; " + (84 - top).toFixed(1) + " in under the window head."); }
  if (s.fridge_at === "hall" && s.pantry === "cabinets") notes.push("Pantry cabinets need the alcove to be at least 36 in wide. It has not been measured (claim A1).");
  return { rows: out, notes };
}

// ---------------------------------------------------------------- 3D
// Inches. Model frame (x east, y south, z up) maps to three.js (x, z, y).
const G = { scene: null, cam: null, ctl: null, renderer: null, composer: null, gtao: null, root: null, over: null, shell: null,
  walls: [], fronts: [], items: [], dirty: true, host: null, pmrem: null, roomEnv: null, env: null, cube: null, cubeRT: null, tex: {} };
const M = (x, y, z) => new THREE.Vector3(x, z, y);
const std = (hex, o = {}) => new THREE.MeshStandardMaterial({ color: new THREE.Color(hex), roughness: 0.8, metalness: 0, ...o });
function rng(seed) { let s = seed; return () => (s = (s * 16807) % 2147483647) / 2147483647; }
function shade(hex, f) {
  const c = new THREE.Color(hex), h = {}; c.getHSL(h); c.setHSL(h.h, h.s, Math.min(1, Math.max(0, h.l * f)));
  return "#" + c.getHexString();
}
function canvasTex(w, h, draw, { repeat, srgb = true } = {}) {
  const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 16;
  if (repeat) t.repeat.set(repeat[0], repeat[1]);
  return t;
}
const cached = (key, make) => (G.tex[key] ||= make());

// ---- materials
function lacquer(hex, sheen) {
  const p = { gloss: [0.14, 1.0, 0.025], satin: [0.42, 0.3, 0.3], matt: [0.75, 0.0, 0.5] }[sheen] || [0.5, 0, 0.5];
  return new THREE.MeshPhysicalMaterial({ color: new THREE.Color(hex), roughness: p[0], clearcoat: p[1], clearcoatRoughness: p[2], metalness: 0, envMapIntensity: 1.0 });
}
// a wood-veneer front (`texture: "wood"`): vertical grain in world inches, the colour painted in the map
function woodFront(hex, sheen) {
  const map = cached("woodfront:" + hex, () => {
    const r = rng(23);
    return canvasTex(512, 1024, (g, w, h) => {
      g.fillStyle = hex; g.fillRect(0, 0, w, h);
      for (let k = 0; k < 14; k++) { g.fillStyle = shade(hex, 0.93 + r() * 0.12); g.globalAlpha = 0.5; g.fillRect(r() * w, 0, 8 + r() * 40, h); }
      g.globalAlpha = 1;
      for (let k = 0; k < 260; k++) {       // straight-grain streaks, a few long cathedral arcs
        g.strokeStyle = "rgba(" + (r() > 0.35 ? "90,60,30" : "255,245,225") + "," + (0.04 + r() * 0.09) + ")"; g.lineWidth = 0.5 + r() * 1.4;
        const x = r() * w, y = r() * h, len = h * (0.2 + r() * 0.6), bow = r() > 0.9 ? 10 + r() * 14 : (r() - 0.5) * 4;
        g.beginPath(); g.moveTo(x, y); g.bezierCurveTo(x + bow, y + len * 0.33, x + bow, y + len * 0.66, x, y + len); g.stroke();
        g.beginPath(); g.moveTo(x, y - h); g.bezierCurveTo(x + bow, y - h + len * 0.33, x + bow, y - h + len * 0.66, x, y - h + len); g.stroke();
      }
    });
  });
  map.repeat.set(1 / 24, 1 / 48);     // one tile is 24 in across, 48 in tall
  const m = lacquer("#ffffff", sheen); m.map = map; m.userData.world = true; return m;
}
function steelMat(dark) {
  const maps = cached("steel", () => {
    const r = rng(5);
    const rough = canvasTex(256, 256, (g, w, h) => {
      g.fillStyle = "#7a7a7a"; g.fillRect(0, 0, w, h);
      for (let i = 0; i < 900; i++) { g.strokeStyle = "rgba(" + (r() > 0.5 ? "255,255,255" : "0,0,0") + "," + (0.03 + r() * 0.07) + ")"; const x = r() * w; g.beginPath(); g.moveTo(x, 0); g.lineTo(x + (r() - 0.5) * 2, h); g.stroke(); }
    }, { srgb: false, repeat: [3, 1] });
    return { rough };
  });
  return new THREE.MeshPhysicalMaterial({ color: dark ? 0x8a8d91 : 0xcfd1d3, metalness: 1, roughness: dark ? 0.32 : 0.42, roughnessMap: maps.rough, anisotropy: 0.5, envMapIntensity: 1.1 });
}
// Herringbone, laid at 45 degrees. Unturned, a plank L x W lies at (kW + jL, kW - jL) and
// its upright partner W x L at (kW + jL, kW - jL + W); turned 45 degrees that pattern repeats
// every W*sqrt2 across and L*sqrt2 along, so a tile of m planks across by one period along wraps.
function herringboneMats(floor) {
  const [W, L] = floor.plank, m = Math.max(1, Math.round(L / W)), R = Math.SQRT2, tw = m * W * R, tl = L * R;
  const maps = cached("floorhb:" + floor.hex + W + L, () => {
    const r = rng(9), tones = [...Array(2 * m)].map(() => 0.86 + r() * 0.26), s = 1024 / tw, H = Math.round(tl * s);
    const paint = (g, mode) => {
      g.setTransform(s / R, -s / R, s / R, s / R, 0, 0);      // unturned inches to tile pixels
      for (let k = -4 * m - 8; k < 6 * m + 8; k++) for (let j = -6; j < 6; j++) {
        const x = k * W + j * L, y = k * W - j * L;
        for (const [px, py, dx, dy, t] of [[x, y, L, W, 0], [x, y + W, W, L, 1]]) {
          const cx = ((px + dx / 2) + (py + dy / 2)) / R, cy = (-(px + dx / 2) + (py + dy / 2)) / R;
          if (cx < -L || cx > tw + L || cy < -L || cy > tl + L) continue;
          const idx = 2 * (((k % m) + m) % m) + t, tone = tones[idx], r = rng(101 + idx);   // the same plank on both edges of the tile: the same grain
          if (mode === "color") {
            g.fillStyle = shade(floor.hex, tone); g.fillRect(px, py, dx, dy);
            for (let q = 0; q < 10; q++) {        // grain along the plank
              g.strokeStyle = "rgba(" + (r() > 0.4 ? "70,45,20" : "255,240,215") + "," + (0.04 + r() * 0.07) + ")"; g.lineWidth = 0.05 + r() * 0.08;
              g.beginPath(); if (dx > dy) { const yy = py + r() * dy; g.moveTo(px, yy); g.lineTo(px + dx, yy + (r() - 0.5) * 0.3); } else { const xx = px + r() * dx; g.moveTo(xx, py); g.lineTo(xx + (r() - 0.5) * 0.3, py + dy); } g.stroke();
            }
            g.strokeStyle = "rgba(40,26,12,0.5)"; g.lineWidth = 0.08; g.strokeRect(px, py, dx, dy);
          } else {
            g.fillStyle = "#" + (150 + Math.round(tone * 20)).toString(16).repeat(3); g.fillRect(px, py, dx, dy);
            g.strokeStyle = "#202020"; g.lineWidth = 0.14; g.strokeRect(px, py, dx, dy);
          }
        }
      }
    };
    return { color: canvasTex(1024, H, (g) => paint(g, "color")), bump: canvasTex(1024, H, (g) => paint(g, "bump"), { srgb: false }) };
  });
  for (const t of [maps.color, maps.bump]) t.repeat.set(1 / tw, 1 / tl);
  const mat = new THREE.MeshStandardMaterial({ map: maps.color, bumpMap: maps.bump, bumpScale: 0.6, roughness: 0.46, metalness: 0, envMapIntensity: 0.8 });
  mat.userData.world = true; return mat;
}
function floorMats(floor, W, D) {
  if (floor.lay === "herringbone") return herringboneMats(floor);
  const [pw, pl] = floor.plank, across = 8, tw = across * pw, tl = 2 * pl;
  const maps = cached("floor:" + floor.hex + pw + pl, () => {
    const r = rng(7), rows = [];
    for (let i = 0; i < across; i++) rows.push({ off: r(), tones: [0, 1, 2, 3, 4].map(() => 0.86 + r() * 0.26) });
    const paint = (g, w, h, mode) => {
      for (let i = 0; i < across; i++) for (let j = -2; j < 3; j++) {
        const x = i * w / across, y = rows[i].off * h + j * h / 2, pwid = w / across, tone = rows[i].tones[j + 2];
        if (mode === "color") {
          g.fillStyle = shade(floor.hex, tone); g.fillRect(x, y, pwid, h / 2);
          for (let k = 0; k < 46; k++) {           // grain: long soft streaks, a few cathedral arcs
            g.strokeStyle = "rgba(" + (r() > 0.4 ? "70,45,20" : "255,240,215") + "," + (0.03 + r() * 0.07) + ")"; g.lineWidth = 0.6 + r() * 1.6;
            const gx = x + r() * pwid, len = h / 2 * (0.3 + r() * 0.7), gy = y + r() * (h / 2 - len);
            g.beginPath(); g.moveTo(gx, gy); g.bezierCurveTo(gx + (r() - 0.5) * 5, gy + len * 0.33, gx + (r() - 0.5) * 5, gy + len * 0.66, gx + (r() - 0.5) * 3, gy + len); g.stroke();
          }
          if (r() > 0.55) { const kx = x + pwid * (0.25 + r() * 0.5), ky = y + r() * h / 2; g.fillStyle = "rgba(60,36,14,0.22)"; g.beginPath(); g.ellipse(kx, ky, 2 + r() * 3, 4 + r() * 7, 0, 0, 7); g.fill(); }
          g.strokeStyle = "rgba(40,26,12,0.5)"; g.lineWidth = 1.4; g.strokeRect(x, y, pwid, h / 2);
        } else {
          g.fillStyle = "#" + (150 + Math.round(tone * 20)).toString(16).repeat(3); g.fillRect(x, y, pwid, h / 2);
          for (let k = 0; k < 60; k++) { g.strokeStyle = "rgba(0,0,0," + (0.04 + r() * 0.08) + ")"; const gx = x + r() * pwid; g.beginPath(); g.moveTo(gx, y); g.lineTo(gx + (r() - 0.5) * 4, y + h / 2); g.stroke(); }
          g.strokeStyle = "#202020"; g.lineWidth = 2.5; g.strokeRect(x, y, pwid, h / 2);
        }
      }
    };
    return { color: canvasTex(1024, 2048, (g, w, h) => paint(g, w, h, "color")), bump: canvasTex(1024, 2048, (g, w, h) => paint(g, w, h, "bump"), { srgb: false }) };
  });
  for (const t of [maps.color, maps.bump]) t.repeat.set(1 / tw, 1 / tl);
  const m = new THREE.MeshStandardMaterial({ map: maps.color, bumpMap: maps.bump, bumpScale: 0.6, roughness: 0.46, metalness: 0, envMapIntensity: 0.8 });
  m.userData.world = true; return m;
}
function stoneMat(c, key) {
  // look: veined (the marble-look quartzes), concrete, soapstone, butcher, laminate
  const look = key === "butcher" || key === "laminate" ? key : c.look || "veined";
  const t = cached("stone:" + key, () => {
    const r = rng(11);
    return canvasTex(1024, 1024, (g, w, h) => {
      g.fillStyle = c.hex; g.fillRect(0, 0, w, h);
      if (look === "butcher") {
        for (let i = 0; i < 28; i++) { g.fillStyle = shade(c.hex, 0.85 + r() * 0.3); g.fillRect(0, i * h / 28, w, h / 28 + 1); }
        for (let i = 0; i < 500; i++) { g.strokeStyle = "rgba(80,50,20," + (0.04 + r() * 0.06) + ")"; const y = r() * h; g.beginPath(); g.moveTo(0, y); g.lineTo(w, y + (r() - 0.5) * 8); g.stroke(); }
        return;
      }
      const clouds = (n, light, dark, a0, a1) => {           // soft blotches, wrapped so the slab tiles without a seam
        for (let i = 0; i < n; i++) {
          const cx = r() * w, cy = r() * h, rad = 40 + r() * 170, col = r() > 0.5 ? light : dark, a = a0 + r() * a1;
          for (const ox of [-w, 0, w]) for (const oy of [-h, 0, h]) {
            const x = cx + ox, y = cy + oy; if (x + rad < 0 || x - rad > w || y + rad < 0 || y - rad > h) continue;
            const gr = g.createRadialGradient(x, y, 0, x, y, rad); gr.addColorStop(0, "rgba(" + col + "," + a + ")"); gr.addColorStop(1, "rgba(" + col + ",0)");
            g.fillStyle = gr; g.fillRect(x - rad, y - rad, 2 * rad, 2 * rad);
          }
        }
      };
      const veins = (n, widths) => {                         // one bold stroke with feathered branches
        for (let i = 0; i < n; i++) {
          let x = r() * w * 0.4 - 60, y = r() * h; const pts = [[x, y]];
          for (let k = 0; k < 9; k++) { x += 70 + r() * 110; y += (r() - 0.42) * 120; pts.push([x, y]); }
          for (const [lw, a] of widths) {
            g.strokeStyle = c.vein; g.globalAlpha = a * (0.6 + r() * 0.6); g.lineWidth = lw; g.lineJoin = "round"; g.beginPath(); g.moveTo(pts[0][0], pts[0][1]);
            for (let k = 1; k < pts.length; k++) g.quadraticCurveTo((pts[k - 1][0] + pts[k][0]) / 2, pts[k - 1][1] + (r() - 0.5) * 30, pts[k][0], pts[k][1]);
            g.stroke();
          }
          g.globalAlpha = 1;
        }
      };
      if (look === "concrete") {                             // trowelled grey: clouds, fine sand, a few pinholes, no veins
        clouds(240, "255,255,255", "45,45,42", 0.04, 0.07);
        for (let i = 0; i < 9000; i++) { g.fillStyle = "rgba(" + (r() > 0.5 ? "255,255,255" : "30,30,28") + "," + (0.03 + r() * 0.07) + ")"; g.fillRect(r() * w, r() * h, 1 + r() * 2, 1 + r() * 2); }
        for (let i = 0; i < 90; i++) { g.fillStyle = "rgba(40,40,38," + (0.12 + r() * 0.2) + ")"; g.beginPath(); g.arc(r() * w, r() * h, 0.8 + r() * 1.8, 0, 7); g.fill(); }
        return;
      }
      if (look === "soapstone") {                            // dark and soft, with a few thin pale veins
        clouds(160, "190,205,198", "0,0,0", 0.03, 0.05);
        for (let i = 0; i < 2600; i++) { g.fillStyle = "rgba(" + (r() > 0.6 ? "210,220,215" : "0,0,0") + "," + (0.02 + r() * 0.05) + ")"; g.fillRect(r() * w, r() * h, 1 + r() * 2, 1 + r() * 2); }
        veins(5, [[6, 0.04], [1.8, 0.16], [0.8, 0.45]]);
        return;
      }
      for (let i = 0; i < 2600; i++) { g.fillStyle = "rgba(" + (r() > 0.5 ? "255,255,255" : "120,110,95") + "," + (0.02 + r() * 0.04) + ")"; g.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3); }
      veins(7, [[9, 0.05], [3.5, 0.14], [1.1, 0.5]]);
    }, { repeat: [1 / 96, 1 / 96] });
  });
  const [rough, coat] = { butcher: [0.55, 0], laminate: [0.4, 0.35], concrete: [0.48, 0.08], soapstone: [0.6, 0.05] }[look] || [0.16, 0.35];
  const m = new THREE.MeshPhysicalMaterial({ map: t, roughness: rough, clearcoat: coat, clearcoatRoughness: 0.1, envMapIntensity: 0.9 });
  m.userData.world = true; return m;
}
function brickMat() {
  const m = cached("brick", () => {
    const r = rng(3), bricks = [];
    for (let row = 0; row < 24; row++) for (let i = -1; i < 5; i++) bricks.push([i * 128 + (row % 2) * 64 + 3, row * 42.6 + 3, 122, 37, 0.75 + r() * 0.5, r()]);
    const color = canvasTex(512, 1024, (g, w, h) => {
      g.fillStyle = "#b9ab9a"; g.fillRect(0, 0, w, h);
      for (const [x, y, bw, bh, tone, hue] of bricks) { g.fillStyle = shade(hue > 0.8 ? "#8a5a48" : hue > 0.6 ? "#c08a6a" : "#a8674b", tone); g.fillRect(x, y, bw, bh); for (let k = 0; k < 30; k++) { g.fillStyle = "rgba(0,0,0," + r() * 0.08 + ")"; g.fillRect(x + r() * bw, y + r() * bh, 2 + r() * 5, 1 + r() * 3); } }
    });
    const bump = canvasTex(512, 1024, (g, w, h) => { g.fillStyle = "#303030"; g.fillRect(0, 0, w, h); for (const [x, y, bw, bh] of bricks) { g.fillStyle = "#c8c8c8"; g.fillRect(x, y, bw, bh); } }, { srgb: false });
    for (const t of [color, bump]) t.repeat.set(1 / 32, 1 / 64);
    return { color, bump };
  });
  const mm = new THREE.MeshStandardMaterial({ map: m.color, bumpMap: m.bump, bumpScale: 1.2, roughness: 0.95 });
  mm.userData.world = true; return mm;
}
function tileMat(hex) {
  const m = cached("tile:" + hex, () => {
    const draw = (mode) => (g, w, h) => {
      g.fillStyle = mode ? "#404040" : "#d9d5cc"; g.fillRect(0, 0, w, h);
      for (let row = 0; row < 4; row++) for (let i = -1; i < 3; i++) { g.fillStyle = mode ? "#d0d0d0" : hex; g.beginPath(); g.roundRect(i * 256 + (row % 2) * 128 + 3, row * 128 + 3, 250, 122, 5); g.fill(); }
    };
    const color = canvasTex(512, 512, draw(false)), bump = canvasTex(512, 512, draw(true), { srgb: false });
    for (const t of [color, bump]) t.repeat.set(1 / 12, 1 / 12);
    return { color, bump };
  });
  const mm = new THREE.MeshPhysicalMaterial({ map: m.color, bumpMap: m.bump, bumpScale: 0.5, roughness: 0.14, clearcoat: 0.6, clearcoatRoughness: 0.05 });
  mm.userData.world = true; return mm;
}
// Hand-painted Spanish (Talavera) tile, 4 in square. Each tile is drawn from a few
// motifs in the usual glazes: cobalt, cream, terracotta, yellow, green and sky blue.
const TAL = { cobalt: "#1F3F9A", navy: "#16235A", cream: "#F4EFE0", terra: "#C9502B", yellow: "#F2B233", green: "#3F8F6C", sky: "#6DB3DE" };
function talaveraTile(g, x, y, s, r) {
  const u = s / 2, pal = [TAL.cobalt, TAL.cream, TAL.terra, TAL.yellow, TAL.green, TAL.sky], int = (n) => Math.floor(r() * n);
  const bg = [TAL.cream, TAL.cream, TAL.cream, TAL.cobalt, TAL.cobalt, TAL.cobalt, TAL.cobalt, TAL.yellow, TAL.terra, TAL.green][int(10)];
  const pick = (...not) => { let c; do c = pal[int(pal.length)]; while (c === bg || not.includes(c)); return c; };
  const c1 = pick(), c2 = pick(c1), c3 = pick(c1, c2);
  g.save(); g.beginPath(); g.roundRect(x, y, s, s, s * 0.035); g.clip(); g.translate(x + u, y + u);
  g.fillStyle = bg; g.fillRect(-u, -u, s, s);
  g.lineJoin = "round"; g.lineCap = "round"; g.strokeStyle = TAL.navy; g.lineWidth = s * 0.013;
  const paint = (fill) => { g.fillStyle = fill; g.fill(); g.stroke(); };
  const each = (n, draw, a0 = 0) => { for (let i = 0; i < n; i++) { g.save(); g.rotate(a0 + i * 2 * Math.PI / n); draw(); g.restore(); } };
  const petal = (len, wid, from = 0) => { g.beginPath(); g.moveTo(from, 0); g.bezierCurveTo(from + len * 0.3, -wid, from + len * 0.8, -wid, from + len, 0); g.bezierCurveTo(from + len * 0.8, wid, from + len * 0.3, wid, from, 0); };
  const corner = int(5);                                     // what sits in the four corners
  if (corner === 0) each(4, () => { g.beginPath(); g.arc(u, u, u * 0.62, 0, 7); paint(c2); g.beginPath(); g.arc(u, u, u * 0.34, 0, 7); paint(c3); }, 0);
  else if (corner === 1) each(4, () => { g.beginPath(); g.moveTo(u, u); g.lineTo(u, u * 0.3); g.lineTo(u * 0.3, u); g.closePath(); paint(c2); });
  else if (corner === 2) each(4, () => { petal(u * 0.78, u * 0.2, u * 0.55); paint(c2); }, Math.PI / 4);
  else if (corner === 3) each(4, () => { g.beginPath(); g.arc(u * 0.72, u * 0.72, u * 0.13, 0, 7); paint(c2); });
  const motif = int(6);                                      // and what sits in the middle
  if (motif === 0) { const n = r() > 0.5 ? 8 : 4; each(n, () => { petal(u * 0.74, u * (n === 8 ? 0.17 : 0.3), u * 0.08); paint(c1); }, n === 4 && corner === 2 ? 0 : Math.PI / n); }
  else if (motif === 1) { each(4, () => { g.beginPath(); g.arc(u * 0.36, 0, u * 0.36, 0, 7); paint(c1); }); g.beginPath(); g.moveTo(u * 0.34, 0); g.lineTo(0, u * 0.34); g.lineTo(-u * 0.34, 0); g.lineTo(0, -u * 0.34); g.closePath(); paint(c3); }
  else if (motif === 2) { each(12, () => { g.beginPath(); g.moveTo(u * 0.36, -u * 0.11); g.lineTo(u * 0.74, 0); g.lineTo(u * 0.36, u * 0.11); g.closePath(); paint(c1 === TAL.cobalt ? TAL.terra : c1); }); g.beginPath(); g.arc(0, 0, u * 0.42, 0, 7); paint(TAL.yellow === bg ? TAL.terra : TAL.yellow); }
  else if (motif === 3) { g.beginPath(); for (let i = 0; i < 16; i++) { const a = i * Math.PI / 8, rad = u * (i % 2 ? 0.42 : 0.8); g.lineTo(Math.cos(a) * rad, Math.sin(a) * rad); } g.closePath(); paint(c1); each(4, () => { petal(u * 0.4, u * 0.13, 0); paint(c3); }, Math.PI / 4); }
  else if (motif === 4) { g.beginPath(); g.moveTo(u * 0.74, 0); g.lineTo(0, u * 0.74); g.lineTo(-u * 0.74, 0); g.lineTo(0, -u * 0.74); g.closePath(); paint(c1); g.beginPath(); g.rect(-u * 0.27, -u * 0.27, u * 0.54, u * 0.54); paint(c3); each(4, () => { g.beginPath(); g.arc(u * 0.5, 0, u * 0.07, 0, 7); paint(c2); }); }
  else { each(4, () => { g.beginPath(); g.moveTo(u * 0.1, 0); g.bezierCurveTo(u * 0.25, -u * 0.5, u * 0.8, -u * 0.42, u * 0.62, -u * 0.05); g.lineTo(u * 0.5, 0); g.lineTo(u * 0.62, u * 0.05); g.bezierCurveTo(u * 0.8, u * 0.42, u * 0.25, u * 0.5, u * 0.1, 0); paint(c1); }); each(4, () => { petal(u * 0.5, u * 0.09, u * 0.1); paint(c3); }, Math.PI / 4); }
  g.beginPath(); g.arc(0, 0, u * 0.17, 0, 7); paint(c3 === c1 ? c2 : c3); g.beginPath(); g.arc(0, 0, u * 0.07, 0, 7); paint(c2);
  const gl = g.createLinearGradient(-u, -u, u, u); gl.addColorStop(0, "rgba(255,255,255,0.10)"); gl.addColorStop(0.5, "rgba(255,255,255,0)"); gl.addColorStop(1, "rgba(0,0,20,0.08)");
  g.fillStyle = gl; g.fillRect(-u, -u, s, s);                // the glaze pools toward one edge
  g.restore();
}
// A field of square tiles, `inches` on a side, some of them patterned: every tile ("full"), every other tile
// ("half": a checkerboard with the plain field), one here and there ("sparse"), never two side by side, or
// every fourth tile of one course ("stripe": the course whose bottom is `z0` in above the floor, all else plain).
// `paint(g, x, y, s, r, i, j)` draws one patterned tile; `plain` is the field's colour; a matte tile has no glaze.
function patternMat(name, sparse, { paint, inches, plain, grout, matte, seeds, density = 0.2, z0 = 0 }) {
  const m = cached(name + ":" + sparse + ":" + z0, () => {
    const n = sparse === true || sparse === "stripe" ? 12 : 10, px = 2040 / n, r = rng(seeds[sparse === true ? 0 : 1]), cells = [];
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const near = [[i - 1, j], [i, j - 1], [i - 1, j - 1], [i + 1, j - 1]].some(([a, b]) => cells[((b + n) % n) * n + ((a + n) % n)] === true);
      cells.push(!sparse || (sparse === "stripe" ? j === n - 1 && i % 4 === 3 : sparse === "half" ? (i + j) % 2 === 0 : r() < density && !near && !(j === n - 1 && cells[i]) && !(i === n - 1 && cells[j * n])));
    }
    const color = canvasTex(2040, 2040, (g) => {
      g.fillStyle = grout; g.fillRect(0, 0, 2040, 2040);
      cells.forEach((painted, k) => {
        const i = k % n, j = Math.floor(k / n), x = i * px + 2.5, y = j * px + 2.5, sz = px - 5;
        if (painted) paint(g, x, y, sz, r, i, j);
        else { g.fillStyle = shade(plain, 0.965 + r() * 0.04); g.beginPath(); g.roundRect(x, y, sz, sz, sz * 0.035); g.fill(); }
      });
    });
    const bump = canvasTex(1020, 1020, (g) => { g.fillStyle = "#404040"; g.fillRect(0, 0, 1020, 1020); g.fillStyle = "#d0d0d0"; for (let k = 0; k < n * n; k++) { g.beginPath(); g.roundRect((k % n) * px / 2 + 1.5, Math.floor(k / n) * px / 2 + 1.5, px / 2 - 3, px / 2 - 3, 3); g.fill(); } }, { srgb: false });
    // v is height in inches; the canvas's bottom row (the texture is flipped) starts at z0
    for (const t of [color, bump]) { t.repeat.set(1 / (n * inches), 1 / (n * inches)); t.offset.set(0, -z0 / (n * inches)); }
    return { color, bump };
  });
  const mm = matte ? new THREE.MeshPhysicalMaterial({ map: m.color, bumpMap: m.bump, bumpScale: 0.5, roughness: 0.62 })
    : new THREE.MeshPhysicalMaterial({ map: m.color, bumpMap: m.bump, bumpScale: 0.5, roughness: 0.16, clearcoat: 0.6, clearcoatRoughness: 0.06 });
  mm.userData.world = true; return mm;
}
function talaveraMat(sparse) {
  return patternMat("talavera", sparse, { paint: talaveraTile, inches: 4, plain: "#F4F2EC", grout: "#e9e5db", seeds: [31, 17] });
}
// Edward Martin's Merrick 8x8 matte porcelain in Color Mix: nine designs, one to a tile (stripes, colour blocks
// and chevrons in charcoal, olive, sky blue, ochre and brick on cream), drawn from the maker's photograph of
// the nine side by side. Each is laid out on a 640 unit square, the photograph's tile, top-left origin.
const MER = { cream: "#DCD5C4", char: "#545350", olive: "#8D8E6F", oliveDk: "#737757", sky: "#9DC0C7", teal: "#7A9DA6",
  ochre: "#E5B26A", brick: "#C35F4B", orange: "#CD6B4E", salmon: "#E08066", red: "#A6463A" };
const MERRICK = [
  // 1: vertical stripes, charcoal, olive and sky blue
  { rects: [[0, 0, 38, 640, "char"], [80, 0, 243, 640, "char"], [243, 0, 345, 640, "olive"], [435, 0, 484, 640, "char"], [484, 0, 640, 640, "sky"]] },
  // 2: an ochre block over a charcoal band, a brick bar under it
  { rects: [[250, 0, 640, 218, "ochre"], [0, 218, 640, 395, "char"], [0, 395, 392, 507, "brick"]] },
  // 3: brick and orange blocks over charcoal chevrons
  { rects: [[133, 0, 313, 218, "brick"], [477, 0, 640, 218, "orange"]], clip: [0, 218, 640, 640],
    vees: [["v", 224, 370], ["v", 224, 547], ["vl", 224, 728], ["vr", 224, 906]] },
  // 4: salmon, brick and olive blocks stepping down to charcoal ones
  { rects: [[0, 0, 110, 296, "salmon"], [211, 0, 331, 296, "brick"], [428, 0, 640, 296, "olive"], [211, 296, 428, 467, "char"], [0, 467, 211, 640, "char"]] },
  // 5: a charcoal square over an ochre field
  { rects: [[0, 0, 259, 276, "char"], [0, 276, 640, 640, "ochre"]] },
  // 6: orange and charcoal bands, an olive block
  { rects: [[0, 0, 155, 640, "orange"], [192, 0, 321, 640, "char"], [321, 0, 640, 320, "oliveDk"]] },
  // 7: an ochre band beside diagonal charcoal stripes
  { rects: [[0, 0, 147, 640, "ochre"]], clip: [147, 0, 640, 640], diag: { x0: 278, step: 177 } },
  // 8: chevrons beside a teal and a brick band
  { rects: [[445, 0, 551, 640, "teal"], [604, 0, 640, 640, "brick"]], clip: [0, 0, 445, 640],
    vees: [["v", 358, 65], ["v", 358, 240], ["v", 358, 415], ["v", 358, 590], ["v", 358, 765]] },
  // 9: chevrons pointing left, two red blocks
  { rects: [[419, 133, 640, 313, "red"], [419, 477, 640, 640, "brick"]], clip: [0, 0, 419, 640],
    vees: [["<", -83, 247], ["<", 94, 247], ["<", 271, 247]] },
];
// Merrick's plain colours that go with the Color Mix: Acoustic Amber, New-Age Terracotta, Ska Blue and Folk Green.
// Their pages could not be read; these are the Color Mix's own ochre, terracotta, blue and green, taken to be the same glazes.
const MERRICK_SOLIDS = [{ solid: "#E2AE62" }, { solid: "#C8654A" }, { solid: "#8FB6C4" }, { solid: "#86896A" }];
function merrickTile(g, x, y, s, r, i, j) {
  // a design unlike the tiles left of and above it, turned a quarter turn at random as a setter would lay them;
  // with merrickTile.solids set, two in five are one of the plain colours instead
  const picks = merrickTile.picks || (merrickTile.picks = new Map()), solids = merrickTile.solids || [];
  const pick = () => solids.length && r() < 0.4 ? MERRICK.length + Math.floor(r() * solids.length) : Math.floor(r() * MERRICK.length);
  let d; do d = pick(); while (d === picks.get((i - 1) + "," + j) || d === picks.get(i + "," + (j - 1)) || d === picks.get((i - 4) + "," + j));
  picks.set(i + "," + j, d);
  if (d >= MERRICK.length) {
    g.save(); g.fillStyle = shade(solids[d - MERRICK.length].solid, 0.97 + r() * 0.05); g.beginPath(); g.roundRect(x, y, s, s, s * 0.02); g.fill(); g.restore(); return;
  }
  const t = MERRICK[d], k = s / 640, BIG = 2000;
  g.save(); g.beginPath(); g.roundRect(x, y, s, s, s * 0.02); g.clip();
  g.translate(x + s / 2, y + s / 2); g.rotate(Math.floor(r() * 4) * Math.PI / 2); g.translate(-s / 2, -s / 2); g.scale(k, k);
  g.fillStyle = MER.cream; g.fillRect(0, 0, 640, 640);
  for (const [x0, y0, x1, y1, c] of t.rects) { g.fillStyle = MER[c]; g.fillRect(x0, y0, x1 - x0, y1 - y0); }
  if (t.vees || t.diag) {
    g.save(); const [cx0, cy0, cx1, cy1] = t.clip; g.beginPath(); g.rect(cx0, cy0, cx1 - cx0, cy1 - cy0); g.clip();
    g.strokeStyle = MER.char; g.lineWidth = 37; g.lineCap = "butt"; g.lineJoin = "miter";
    for (const [kind, c, a] of t.vees || []) {
      g.beginPath();
      if (kind === "<") { g.moveTo(c + BIG, a - BIG); g.lineTo(c, a); g.lineTo(c + BIG, a + BIG); }
      else { if (kind !== "vr") g.moveTo(c - BIG, a - BIG); if (kind === "vr") g.moveTo(c, a); g.lineTo(c, a); if (kind !== "vl") g.lineTo(c + BIG, a - BIG); }
      g.stroke();
    }
    if (t.diag) for (let x0 = t.diag.x0 - 6 * t.diag.step; x0 < 640; x0 += t.diag.step) { g.beginPath(); g.moveTo(x0, 0); g.lineTo(x0 + BIG, BIG); g.stroke(); }
    g.restore();
  }
  const gl = g.createLinearGradient(0, 0, 640, 640); gl.addColorStop(0, "rgba(255,255,255,0.05)"); gl.addColorStop(1, "rgba(0,0,20,0.05)");
  g.fillStyle = gl; g.fillRect(0, 0, 640, 640);
  g.restore();
}
function merrickMat(sparse, withSolids = false, z0 = 0) {
  // with the plain colours mixed in, a few more tiles in the white field carry colour: about 3 in 10, not 2
  merrickTile.picks = new Map(); merrickTile.solids = withSolids ? MERRICK_SOLIDS : [];
  return patternMat(withSolids ? "merrick+solids" : "merrick", sparse, { paint: merrickTile, inches: 8, plain: "#EEEAE0", grout: "#e4e0d6", matte: true,
    seeds: withSolids ? [47, 29] : [43, 29], density: withSolids ? 0.3 : 0.2, z0 });
}
// A rounded polygon: pts [[x, y], ...], rad the corner radius at each point.
function roundPoly(g, pts, rad) {
  const n = pts.length, a = pts[n - 1], b = pts[0];
  g.beginPath(); g.moveTo((a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
  for (let i = 0; i < n; i++) { const p = pts[i], q = pts[(i + 1) % n]; g.arcTo(p[0], p[1], q[0], q[1], rad[i]); }
  g.closePath();
}
// Modwalls' Kiln ceramic wedge, 4 in across the wide end and 6 in tall, with a 3/16 in joint: laid point up and
// point down by turns in level rows, every row the same, so the round tip of one wedge sits on the wide end of the
// one below and the grout opens into a small diamond where four corners meet (the maker's photographs). Each wedge
// is one of the chosen glazes at random, never the glaze of the wedge beside it if there is another to take, nor
// with three or more glazes the one under it. The pattern repeats every 24 wedges and 6 rows; rows start at z0.
function kilnWedgeMat(hexes, z0 = 36) {
  const m = cached("kiln:" + hexes.join(",") + ":" + z0, () => {
    const J = 3 / 16, ROW = 6 + J, STEP = 2 + J / Math.cos(Math.atan2(2, 6)), NX = 24, NY = 6, PX = 32;
    const W = NX * STEP, H = NY * ROW, r = rng(53 + 7 * hexes.length), picks = [];
    for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
      const left = i ? picks[j * NX + i - 1] : null, under = j ? picks[(j - 1) * NX + i] : null;
      let k, tries = 0;
      do k = Math.floor(r() * hexes.length); while (hexes.length > 1 && tries++ < 30 && (k === left || (hexes.length > 2 && k === under) || (i === NX - 1 && k === picks[j * NX])));
      picks.push(k);
    }
    const tiles = picks.map((k, n) => {
      const i = n % NX, j = Math.floor(n / NX), cx = i * STEP + 1, y0 = j * ROW + J / 2, y1 = y0 + 6, up = i % 2 === 0;
      // up: the narrow end at the top of the canvas, which is up on the wall
      const pts = up ? [[cx, y0], [cx + 2, y1], [cx - 2, y1]] : [[cx, y1], [cx - 2, y0], [cx + 2, y0]];
      return { pts, rad: [0.55, 0.3, 0.3], hex: hexes[k], tone: 0.95 + r() * 0.07 };
    });
    const paint = (g, bump) => {
      g.scale(PX, PX);
      g.fillStyle = bump ? "#404040" : "#d6d2c8"; g.fillRect(0, 0, W, H);
      for (const t of tiles) for (const dx of [-W, 0, W]) {
        const pts = t.pts.map(([x, y]) => [x + dx, y]);
        if (Math.max(...pts.map((p) => p[0])) < 0 || Math.min(...pts.map((p) => p[0])) > W) continue;
        roundPoly(g, pts, t.rad);
        if (bump) { g.fillStyle = "#d0d0d0"; g.fill(); continue; }
        g.fillStyle = shade(t.hex, t.tone); g.fill();
        // a hand-dipped glaze pools thinner and darker at the edges
        g.save(); g.clip(); g.strokeStyle = shade(t.hex, 0.82); g.globalAlpha = 0.45; g.lineWidth = 0.22; g.stroke(); g.restore();
      }
    };
    const color = canvasTex(Math.round(W * PX), Math.round(H * PX), (g) => paint(g, false));
    const bump = canvasTex(Math.round(W * PX / 2), Math.round(H * PX / 2), (g) => { g.scale(0.5, 0.5); paint(g, true); }, { srgb: false });
    for (const t of [color, bump]) { t.repeat.set(1 / W, 1 / H); t.offset.set(0, -z0 / H); }
    return { color, bump };
  });
  const mm = new THREE.MeshPhysicalMaterial({ map: m.color, bumpMap: m.bump, bumpScale: 0.6, roughness: 0.15, clearcoat: 0.7, clearcoatRoughness: 0.05 });
  mm.userData.world = true; return mm;
}
// Modwalls' Vita glossy porcelain mosaic, 15/16 in tiles on a 1 in grid: a white field with the blend's
// coloured tiles among it at random, `share` of them coloured, on the blend's own white (`field`) if it has one. The pattern repeats every 36 in.
// The 4 in variant (Element 4 x 4) is the same blend on a 4 in grid in charcoal grout, with fewer coloured tiles
// (the catalog's `density_drop`, never under half the blend's share, or the blend's own `share_4in`), spread
// evenly along the wall as a setter lays them (spreadBand); it repeats every 16 ft.
const blendShare = (o, b) => (o.density_drop ? b.share_4in ?? Math.max(b.share - o.density_drop, b.share / 2) : b.share);
// The 4 in tiles are laid out by the setter, not mixed on a sheet: the coloured ones spread evenly over the wall
// (each placed as far as it can be from those already placed, best of several tries, the pattern wrapping at its
// edges as the texture does), the colours in equal numbers, each tile taking the colour whose nearest twin is
// farthest away.
function spreadCells(blend, n, seed) {
  // a square that wraps both ways: for the blend pictures
  const r = rng(seed), out = new Array(n * n).fill(null), count = Math.round(blend.share * n * n), placed = [];
  const d2 = (a, b) => { let dx = Math.abs(a % n - b % n), dy = Math.abs(Math.floor(a / n) - Math.floor(b / n)); dx = Math.min(dx, n - dx); dy = Math.min(dy, n - dy); return dx * dx + dy * dy; };
  for (let c = 0; c < count; c++) {
    let best = -1, bestD = -1;
    for (let t = 0; t < 24; t++) { const k = Math.floor(r() * n * n); if (placed.includes(k)) continue; const d = nearest(k, placed, d2); if (d > bestD) { bestD = d; best = k; } }
    if (best >= 0) placed.push(best);
  }
  return colourise(blend, placed, d2, r, out);
}
// The wall itself: a band `rows` tiles high and `nc` long that wraps along its length, row 0 at the counter;
// `usable(x, y)` says which cells are tiled and whole (higher rows only over the range). The coloured tiles are
// laid as a setter walks the wall: the tiled cells, counted column by column, are cut into as many equal slots as
// there are coloured tiles, and each goes in its own slot, in the cell farthest from those already laid. So no
// stretch of wall has more colour than another, and none is bare.
function spreadBand(blend, nc, rows, seed, usable = () => true) {
  const r = rng(seed), out = new Array(nc * rows).fill(null), cum = [0];
  const cells = []; for (let x = 0; x < nc; x++) { const col = []; for (let y = 0; y < rows; y++) if (usable(x, y)) col.push(y * nc + x); cells.push(col); cum.push(cum[x] + col.length); }
  const total = cum[nc], count = Math.round(blend.share * total), step = total / count, placed = [];
  const d2 = (a, b) => { let dx = Math.abs(a % nc - b % nc); dx = Math.min(dx, nc - dx); const dy = Math.floor(a / nc) - Math.floor(b / nc); return dx * dx + dy * dy * 1.2; };
  const colAt = (pos) => { pos = ((pos % total) + total) % total; let x = 0; while (cum[x + 1] <= pos) x++; return x; };
  const start = r() * step;
  for (let c = 0; c < count; c++) {
    const a = colAt(start + c * step), b = colAt(start + (c + 1) * step - 1e-6), cand = [];
    for (let x = a; ; x = (x + 1) % nc) { cand.push(...cells[x]); if (x === b) break; }
    let best = -1, bestD = -1;
    for (const k of cand) { if (placed.includes(k)) continue; const d = nearest(k, placed, d2) + r() * 0.8; if (d > bestD) { bestD = d; best = k; } }
    if (best >= 0) placed.push(best);
  }
  return colourise(blend, placed, d2, r, out);
}
const nearest = (k, list, d2) => list.reduce((m, q) => Math.min(m, d2(k, q)), Infinity);
// the colours in equal numbers, each tile taking the colour whose nearest twin is farthest away
function colourise(blend, placed, d2, r, out) {
  const left = blend.mix.map(() => Math.ceil(placed.length / blend.mix.length)), byColour = blend.mix.map(() => []);
  for (const k of placed) {
    let pick = -1, pickD = -1;
    blend.mix.forEach((_, i) => { if (!left[i]) return; const d = nearest(k, byColour[i], d2) + r() * 0.5; if (d > pickD) { pickD = d; pick = i; } });
    left[pick]--; byColour[pick].push(k); out[k] = blend.mix[pick];
  }
  return out;
}
function vitaCells(blend, n, seed) {
  const r = rng(seed), out = [];
  for (let k = 0; k < n * n; k++) out.push(r() < blend.share ? blend.mix[Math.floor(r() * blend.mix.length)] : null);
  return out;
}
function vitaMat(key, blend, o, grout, z0 = 36, over = null) {
  const inches = o.inches || 1, share = blendShare(o, blend), big = inches > 1;
  // the whole tile columns of the panel over the range, which is tiled up to the hood (rows 4 to 6)
  const oc = big && over && over.length ? [Math.ceil(over[0] / inches), Math.floor(over[1] / inches) - 1, Math.floor((over[3] - z0) / inches)] : null;
  const m = cached("vita:" + key + ":" + inches + ":" + grout + ":" + share + ":" + oc, () => {
    // 1 in: 36 tiles a side, random as Modwalls mixes its sheets. 4 in: a band 48 tiles (16 ft) long and 8 high
    // from the counter up, coloured only in the four full rows (the 2 in cut row under the uppers is white) and,
    // over the range, in the whole rows up to the hood; laid out by spreadBand. The joint is 1/16 in at 1 in and 1/8 in at 4 in.
    const NC = big ? 48 : 36, NR = big ? 8 : 36, PX = big ? 64 : 48, joint = (big ? 1 / 8 : 1 / 16) / inches * PX, round = PX * (big ? 0.04 : 0.08);
    let cells;
    if (big) {
      const band = spreadBand({ ...blend, share }, NC, 7, 71, (x, y) => y < 4 || (oc && x >= oc[0] && x <= oc[1] && y < oc[2]));
      cells = new Array(NC * NR).fill(null);
      band.forEach((c, k) => { const row = Math.floor(k / NC); cells[(NR - 1 - row) * NC + (k % NC)] = c; });   // canvas rows run top down
    } else cells = vitaCells({ ...blend, share }, NC, 71);
    const r = rng(19);
    const color = canvasTex(NC * PX, NR * PX, (g) => {
      g.fillStyle = grout; g.fillRect(0, 0, NC * PX, NR * PX);
      cells.forEach((c, k) => {
        const x = (k % NC) * PX + joint / 2, y = Math.floor(k / NC) * PX + joint / 2, sz = PX - joint, hex = c || blend.field || o.white;
        g.fillStyle = shade(hex, 0.97 + r() * 0.04); g.beginPath(); g.roundRect(x, y, sz, sz, round); g.fill();
        // a glazed square is a touch darker at its rolled edge
        if (big) { g.save(); g.clip(); g.strokeStyle = shade(hex, 0.86); g.globalAlpha = 0.35; g.lineWidth = PX * 0.05; g.stroke(); g.restore(); }
      });
    });
    const B = PX / 2, bj = joint / 2;
    const bump = canvasTex(NC * B, NR * B, (g) => { g.fillStyle = "#404040"; g.fillRect(0, 0, NC * B, NR * B); g.fillStyle = "#d0d0d0"; for (let k = 0; k < NC * NR; k++) { g.beginPath(); g.roundRect((k % NC) * B + bj / 2, Math.floor(k / NC) * B + bj / 2, B - bj, B - bj, round / 2); g.fill(); } }, { srgb: false });
    for (const t of [color, bump]) { t.repeat.set(1 / (NC * inches), 1 / (NR * inches)); if (big) t.offset.set(0, -z0 / (NR * inches)); }
    // the sink wall's tile starts halfway along the band, so the two walls do not mirror each other from the corner
    const half = [color, bump].map((t) => { const c = t.clone(); c.offset.x += 0.5; c.needsUpdate = true; return c; });
    return { color, bump, half };
  });
  const mat = (color, bump) => { const mm = new THREE.MeshPhysicalMaterial({ map: color, bumpMap: bump, bumpScale: 0.5, roughness: 0.12, clearcoat: 0.7, clearcoatRoughness: 0.05 }); mm.userData.world = true; return mm; };
  const mm = mat(m.color, m.bump);
  if (big) mm.userData.otherWall = () => mat(m.half[0], m.half[1]);
  return mm;
}
// a small picture of a Vita blend for its button: 8 x 8 tiles
const vitaThumbs = new Map();
function vitaThumb(key, blend, o, grout) {
  const big = (o.inches || 1) > 1, id = key + (big ? ":4" : "") + ":" + grout;
  if (!vitaThumbs.has(id)) {
    const c = document.createElement("canvas"), N = big ? 5 : 8, P = big ? 10 : 6, j = big ? 1.5 : 1; c.width = c.height = N * P; const g = c.getContext("2d");
    g.fillStyle = grout; g.fillRect(0, 0, N * P, N * P);
    // a blend with few coloured tiles still shows some in so small a sample
    (big ? spreadCells : vitaCells)({ ...blend, share: Math.max(blendShare(o, blend), 0.12) }, N, 5).forEach((col, k) => { g.fillStyle = col || blend.field || o.white; g.fillRect((k % N) * P + j / 2, Math.floor(k / N) * P + j / 2, P - j, P - j); });
    vitaThumbs.set(id, c.toDataURL());
  }
  return vitaThumbs.get(id);
}
function woodMat(hex) {
  const t = cached("wood:" + hex, () => {
    const r = rng(21);
    return canvasTex(512, 512, (g, w, h) => {
      g.fillStyle = hex; g.fillRect(0, 0, w, h);
      for (let i = 0; i < 9; i++) { g.fillStyle = shade(hex, 0.88 + r() * 0.24); g.fillRect(i * w / 9, 0, w / 9 + 1, h); }
      for (let i = 0; i < 700; i++) { g.strokeStyle = "rgba(70,40,15," + (0.03 + r() * 0.07) + ")"; const x = r() * w; g.beginPath(); g.moveTo(x, 0); g.lineTo(x + (r() - 0.5) * 10, h); g.stroke(); }
    }, { repeat: [1 / 40, 1 / 60] });
  });
  const m = new THREE.MeshPhysicalMaterial({ map: t, roughness: 0.3, clearcoat: 0.5, clearcoatRoughness: 0.15 });
  m.userData.world = true; return m;
}
function skyTex() {
  return cached("sky", () => { const r = rng(9); return canvasTex(1024, 512, (g, w, h) => {
    const s = g.createLinearGradient(0, 0, 0, h); s.addColorStop(0, "#a9cdea"); s.addColorStop(0.55, "#e4eef5"); s.addColorStop(0.62, "#9fb89a"); s.addColorStop(1, "#5f7d57");
    g.fillStyle = s; g.fillRect(0, 0, w, h);
    g.filter = "blur(16px)";
    for (let i = 0; i < 90; i++) { const x = r() * w, rad = 30 + r() * 70, y = h * 0.62 - r() * 120; g.fillStyle = shade(r() > 0.25 ? "#55774d" : "#b79a45", 0.7 + r() * 0.5); g.globalAlpha = 0.7; g.beginPath(); g.ellipse(x, y, rad * 0.7, rad, 0, 0, 7); g.fill(); }
    g.globalAlpha = 1; g.filter = "none";
  }); });
}

// ---- geometry helpers. Every position is in the model's frame.
function place(mesh, x, y, z, dx, dy, dz, o = {}) {
  mesh.position.copy(M(x + dx / 2, y + dy / 2, z + dz / 2));
  mesh.castShadow = o.cast !== false; mesh.receiveShadow = o.receive !== false;
  (o.parent || G.root).add(mesh);
  return mesh;
}
function worldUV(geo, ox, oy, oz) {
  // u, v in inches from the model origin, picked by which way each face looks
  const p = geo.attributes.position, n = geo.attributes.normal, uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    const X = p.getX(i) + ox, Y = p.getY(i) + oy, Z = p.getZ(i) + oz, ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i)), az = Math.abs(n.getZ(i));
    if (ay >= ax && ay >= az) { uv[2 * i] = X; uv[2 * i + 1] = Z; } else if (ax >= az) { uv[2 * i] = Z; uv[2 * i + 1] = Y; } else { uv[2 * i] = X; uv[2 * i + 1] = Y; }
  }
  geo.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
}
function box(parent, x, y, z, dx, dy, dz, material, o = {}) {
  dx = Math.max(dx, 0.02); dy = Math.max(dy, 0.02); dz = Math.max(dz, 0.02);
  const r = o.r ? Math.min(o.r, dx / 2.01, dy / 2.01, dz / 2.01) : 0;
  const geo = r ? new RoundedBoxGeometry(dx, dz, dy, r >= 0.5 ? 3 : r >= 0.2 ? 2 : 1, r) : new THREE.BoxGeometry(dx, dz, dy);   // a small round needs few segments: 3 is 588 triangles a box, 1 is 108
  if (material.userData && material.userData.world) worldUV(geo, x + dx / 2, z + dz / 2, y + dy / 2);
  return place(new THREE.Mesh(geo, material), x, y, z, dx, dy, dz, { ...o, parent });
}
function cyl(parent, x, y, z, radius, len, axis, material, o = {}) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(radius, o.r2 ?? radius, len, 20), material);
  if (axis === "x") m.rotation.z = Math.PI / 2; else if (axis === "y") m.rotation.x = Math.PI / 2;
  m.position.copy(M(x, y, z)); m.castShadow = o.cast !== false; m.receiveShadow = true; parent.add(m);
  return m;
}
function label(text, color = "#111") {
  const c = document.createElement("canvas"), g = c.getContext("2d");
  g.font = "600 44px system-ui, sans-serif"; const w = Math.ceil(g.measureText(text).width) + 36;
  c.width = w; c.height = 64; g.font = "600 44px system-ui, sans-serif"; g.fillStyle = "rgba(255,255,255,0.94)";
  g.beginPath(); g.roundRect(0, 0, w, 64, 16); g.fill(); g.fillStyle = color; g.textBaseline = "middle"; g.fillText(text, 18, 34);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, depthTest: false, transparent: true, toneMapped: false }));
  s.scale.set(w / 64 * 9, 9, 1); s.renderOrder = 10;
  return s;
}
// a front on a box face: u along the face, z up, standing t proud, with a hairline gap all round
function panel(parent, b, u0, u1, z0, z1, t, material, o = {}) {
  const g = o.gap ?? 0.09; u0 += g; u1 -= g; z0 += g; z1 -= g;
  const q = { r: o.r ?? 0.11, ...o };
  if (b.face === "E") return box(parent, b.x + b.dx + (o.off || 0), b.y + u0, z0, t, u1 - u0, z1 - z0, material, q);
  if (b.face === "W") return box(parent, b.x - t - (o.off || 0), b.y + u0, z0, t, u1 - u0, z1 - z0, material, q);
  if (b.face === "S") return box(parent, b.x + u0, b.y + b.dy + (o.off || 0), z0, u1 - u0, t, z1 - z0, material, q);
  return box(parent, b.x + u0, b.y - t - (o.off || 0), z0, u1 - u0, t, z1 - z0, material, q);
}
// a point on a face: u along, z up, d out from the face
function onFace(b, u, z, d) {
  if (b.face === "E") return [b.x + b.dx + d, b.y + u, z];
  if (b.face === "W") return [b.x - d, b.y + u, z];
  if (b.face === "S") return [b.x + u, b.y + b.dy + d, z];
  return [b.x + u, b.y - d, z];
}
const faceW = (b) => (b.face === "E" || b.face === "W" ? b.dy : b.dx);
const alongAxis = (b) => (b.face === "E" || b.face === "W" ? "y" : "x");

// TERRSJÖ's waves: shallow half-round flutes about 1.6 in apart, standing on the front's face
function flutes(parent, b, u0, u1, z0, z1, mat) {
  const g = 0.2, w = u1 - u0 - 2 * g, h = z1 - z0 - 2 * g, n = Math.max(2, Math.round(w / 1.6)), p = w / n;
  const turn = { E: 0, W: Math.PI, S: -Math.PI / 2, N: Math.PI / 2 }[b.face];
  const geo = cached("flute:" + p.toFixed(2) + ":" + h.toFixed(2), () => { const q = new THREE.CylinderGeometry(p / 2, p / 2, h, 14, 1, false, 0, Math.PI); q.scale(0.32, 1, 1); return q; });
  for (let i = 0; i < n; i++) {
    const m = new THREE.Mesh(geo, mat);
    m.position.copy(M(...onFace(b, u0 + g + p * (i + 0.5), z0 + g + h / 2, 0.8)));
    m.rotation.y = turn; m.castShadow = true; m.receiveShadow = true; parent.add(m);
  }
}

// A diamond wine lattice filling a wall cabinet behind its glass door, with bottles lying in some of its cells,
// necks out. Boards run at 45 degrees across the opening, as deep as the cabinet. Drawn for a cabinet on wall 1
// or the alcove (face E or W): the only one the model has.
function wineLattice(parent, b, z0, z1, mats) {
  if (b.face !== "E" && b.face !== "W") return;
  const S2 = 6.0, th = 0.5, back = b.face === "E" ? b.x + 0.75 : b.x + 1.0, d = b.dx - 1.75, U0 = b.y + 0.75, U1 = b.y + b.dy - 0.75;
  const wood = woodMat("#c9a57a"), xc = back + d / 2;
  for (const sl of [1, -1]) {                  // z = sl * u + c: the two families of boards
    const cs = sl > 0 ? [z0 - U1, z1 - U0] : [z0 + U0, z1 + U1];
    for (let c = cs[0] + S2 / 2; c < cs[1]; c += S2) {
      const ua = Math.max(U0, sl > 0 ? z0 - c : c - z1), ub = Math.min(U1, sl > 0 ? z1 - c : c - z0);
      if (ub - ua < 0.4) continue;
      const len = (ub - ua) * Math.SQRT2, um = (ua + ub) / 2, zm = sl * um + c;
      const m = new THREE.Mesh(new THREE.BoxGeometry(d, th, len), wood);
      m.position.copy(M(xc, um, zm)); m.rotation.x = -Math.atan2(sl, 1); m.castShadow = true; m.receiveShadow = true; parent.add(m);
    }
  }
  const r = rng(Math.round(b.y * 7 + b.z)), cols = ["#4a0f1a", "#1f3b24", "#5a1424", "#2b2a1c", "#c9b77a"];
  const bmats = cols.map((c) => std(c, { roughness: 0.15, metalness: 0.1 })), foil = std("#7a1d2a", { roughness: 0.4, metalness: 0.5 });
  const out = b.face === "E" ? 1 : -1, x1 = b.face === "E" ? b.x + b.dx - 0.9 : b.x + 0.9;
  for (let A = z0 - U1 + S2; A < z1 - U0; A += S2) for (let B = z0 + U0 + S2; B < z1 + U1; B += S2) {
    const u = (B - A) / 2, z = (A + B) / 2;        // the middle of a diamond: between two boards of each family
    if (u < U0 + 2 || u > U1 - 2 || z < z0 + 2 || z > z1 - 2 || r() > 0.7) continue;
    const bl = 7.5, nl = 2.6, bodyC = x1 - out * (nl + bl / 2), neckC = x1 - out * nl / 2;
    cyl(parent, bodyC, u, z, 1.5, bl, "x", bmats[Math.floor(r() * cols.length)], { cast: false });
    cyl(parent, neckC, u, z, 0.55, nl, "x", foil, { cast: false });
  }
}
// A diagonal corner wall cabinet (model: fronts "diag", face "SE"; Pius WDC24xx): in plan a pentagon, a wing
// side_d deep along each wall and one door across the corner between the wings' ends. The carcass is drawn
// here; the door is an ordinary front, drawn by drawCabinet in a frame turned to the diagonal, hinged at its
// sink-wall end as the model sweeps it.
function drawDiagCorner(parent, b, mats, s, line, bays) {
  const sd = b.side_d || 12, W = b.dx, t = 0.75, z0 = b.z, z1 = b.z + b.dz, H = z1 - z0, inside = mats.carcassUp;
  const shape = new THREE.Shape([[0, 0], [W, 0], [W, sd], [sd, W], [0, W]].map(([x, y]) => new THREE.Vector2(x, y)));
  const slab = (z, th, mat) => {       // the outline extruded upward from z: local x, y are plan x, y
    const m = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: th, bevelEnabled: false }), mat);
    m.rotation.x = Math.PI / 2; m.position.set(b.x, z + th, b.y); m.castShadow = true; m.receiveShadow = true; parent.add(m);
  };
  slab(z0, t, inside); slab(z1 - t, t, inside);
  box(parent, b.x, b.y, z0, t, W, H, inside); box(parent, b.x, b.y, z0, W, t, H, inside);              // backs, against both walls
  box(parent, b.x, b.y + W - t, z0, sd, t, H, inside); box(parent, b.x + W - t, b.y, z0, t, sd, H, inside);  // the wings' ends
  for (const z of [...new Set((bays || []).filter((y) => y.host === b.id).map((y) => y.z))].sort((p, q) => p - q).slice(1)) slab(z - 0.75, 0.75, mats.shelf);
  const dw = b.door_w || sd * Math.SQRT2, g = new THREE.Group();
  g.position.copy(M(b.x + W, b.y + sd, 0)); g.rotation.y = -3 * Math.PI / 4; parent.add(g);   // local +x runs from (W, sd) to (sd, W); local -y is out of the corner
  drawCabinet(g, { ...b, x: 0, y: 0, dx: dw, dy: 1, face: "N", fronts: "door1", rects: [[0, dw, z0, z1, "door"]] }, mats, s, line, [], true);
}
// A square frustum against wall 1 (face E): the canopy of a pyramid hood. bot and top are [out from the wall, along it].
function frustumE(parent, x0, yc, z0, h, bot, top, material) {
  const g = new THREE.BoxGeometry(1, 1, 1), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const t = p.getY(i) > 0 ? top : bot; p.setXYZ(i, x0 + (p.getX(i) + 0.5) * t[0], z0 + (p.getY(i) + 0.5) * h, yc + p.getZ(i) * t[1]); }
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, material); m.castShadow = true; m.receiveShadow = true; parent.add(m);
  return m;
}
// The sink run's sink base follows the sink chosen here, not the one the model was built with: an
// apron-front sink's apron comes down the top of the box and the doors stop under it (model/kitchen.py,
// front_rects "door2+apron"); any other sink leaves a 5 in false front over the doors ("door2+false").
function sinkBaseRects(b, s) {
  const sk = T.catalog.sink[s.sink], w = faceW(b), z0 = b.z + 4.5, z1 = b.z + b.dz;
  const a = sk.style === "apron" ? (sk.apron_h || 9.4) - 1.5 : 5;     // the apron is flush with the 1.5 in counter's top
  const top = z1 - a;
  const doors = w >= 21 ? [[0, w / 2, z0, top, "door"], [w / 2, w, z0, top, "door"]] : [[0, w, z0, top, "door"]];
  return doors.concat([[0, w, top, z1, sk.style === "apron" ? "apron" : "false"]]);
}
function drawCabinet(parent, b, mats, s, line, bays, frontsOnly = false) {
  if (b.fronts === "diag" && !frontsOnly) return drawDiagCorner(parent, b, mats, s, line, bays);
  const body = b.role === "upper" ? mats.upper : mats.lower, inside = b.role === "upper" ? mats.carcassUp : mats.carcass;
  const sinkBase = b.fronts === "door2+false" || b.fronts === "door2+apron", ew = b.face === "E" || b.face === "W", t = 0.75;
  // the carcass, hollow: a bottom, a back, two sides and, on a wall or tall cabinet, a top. The counter covers a base
  const z0 = b.kind === "base" ? b.z + 4.5 : b.z, z1 = b.z + b.dz - (sinkBase ? 10.5 : 0), H = z1 - z0;
  if (!frontsOnly) {
  box(parent, b.x, b.y, z0, b.dx, b.dy, t, inside);
  if (b.kind !== "base") box(parent, b.x, b.y, z1 - t, b.dx, b.dy, t, inside);
  if (ew) { box(parent, b.face === "E" ? b.x : b.x + b.dx - t, b.y, z0, t, b.dy, H, inside); box(parent, b.x, b.y, z0, b.dx, t, H, inside); box(parent, b.x, b.y + b.dy - t, z0, b.dx, t, H, inside); }
  else { box(parent, b.x, b.face === "S" ? b.y : b.y + b.dy - t, z0, b.dx, t, H, inside); box(parent, b.x, b.y, z0, t, b.dy, H, inside); box(parent, b.x + b.dx - t, b.y, z0, t, b.dy, H, inside); }
  if (b.kind === "base") {
    const k = 3;
    const kx = b.face === "E" ? [b.x, b.dx - k] : b.face === "W" ? [b.x + k, b.dx - k] : [b.x, b.dx];
    const ky = b.face === "S" ? [b.y, b.dy - k] : b.face === "N" ? [b.y + k, b.dy - k] : [b.y, b.dy];
    box(parent, kx[0], ky[0], b.z, kx[1], ky[1], 4.5, mats.toe);
  }
  }
  // a shelf under every compartment the model gives it, but the lowest and the drawers
  const mine = (bays || []).filter((y) => y.host === b.id).sort((p, q) => p.z - q.z);
  if (!frontsOnly) mine.forEach((y, i) => { if (i && y.kind !== "drawer" && y.kind !== "undersink") box(parent, y.x - 0.4, y.y - 0.4, y.z - 0.75, y.dx + 0.8, y.dy + 0.8, 0.75, mats.shelf, { cast: false }); });
  const n = { E: [1, 0], W: [-1, 0], S: [0, 1], N: [0, -1] }[b.face], w = faceW(b);
  if (!frontsOnly && b.fronts === "corner" && w > 13) panel(parent, b, 0, w - 12, z0, z1, 0.6, body, { gap: 0, r: 0.05 });    // the blind end of a corner cabinet: closed
  if (!frontsOnly && b.insert === "wine") wineLattice(parent, b, z0 + t, z1 - t, mats);
  (b.id === "w2_sink" ? sinkBaseRects(b, s) : (b.rects || [])).forEach(([u0, u1, z0, z1, kind], i) => {
    if (kind === "apron") return;      // the sink's own apron: drawn with the sink
    const fg = new THREE.Group();
    if (kind === "mw") { panel(fg, b, u0, u1, z0, z1, 0.8, mats.blackGlass); panel(fg, b, u0 + 2, u1 - 2, z1 - 2.2, z1 - 1.4, 1.5, mats.steelDark, { off: 0.8, gap: 0, r: 0.3 }); parent.add(fg); return; }
    const lowerish = b.role !== "upper" && !(b.kind === "tall" && z0 > 50);   // the upper door of a tall cabinet is handled at its bottom edge
    const jpull = s.handles === "integrated" && line.door !== "shaker", lip = jpull ? 1.25 : 0;
    const [pz0, pz1] = lowerish ? [z0, z1 - lip] : [z0 + lip, z1];
    if (line.door === "shaker" || b.glass) {
      // rail: a slim shaker's frame width. A glass front is the same frame round a pane, in any line
      const f = line.door === "shaker" ? (line.rail || 2.25) : 2.0;
      if (b.glass) panel(fg, b, u0 + f - 0.3, u1 - f + 0.3, z0 + f - 0.3, z1 - f + 0.3, 0.2, mats.doorGlass, { off: 0.25, gap: 0, r: 0 });
      else panel(fg, b, u0, u1, z0, z1, 0.4, body, { r: 0.05 });
      panel(fg, b, u0, u0 + f, z0, z1, 0.8, body, { r: 0.06 }); panel(fg, b, u1 - f, u1, z0, z1, 0.8, body, { r: 0.06 });
      panel(fg, b, u0 + f - 0.2, u1 - f + 0.2, z0, z0 + f, 0.8, body, { r: 0.06 }); panel(fg, b, u0 + f - 0.2, u1 - f + 0.2, z1 - f, z1, 0.8, body, { r: 0.06 });
    } else {
      panel(fg, b, u0, u1, pz0, pz1, 0.8, body);
      if (T.colors[b.role === "upper" ? s.upper_color : s.lower_color].texture === "wave" && kind !== "corner") flutes(fg, b, u0, u1, pz0, pz1, body);
      if (jpull) panel(fg, b, u0, u1, lowerish ? z1 - lip : z0, lowerish ? z1 : z0 + lip, 0.2, lowerish ? mats.recess : mats.recessUp, { r: 0 });
    }
    const mid = (u0 + u1) / 2, ax = alongAxis(b);
    // the corner's leaves are the two halves of the Pius LSB's bi-fold door: each has a pull, as the bill counts
    if (kind === "false") { /* no pull on a false front */ }
    else if (s.handles === "begripa") {
      const h = new THREE.Mesh(new THREE.CylinderGeometry(2.56, 2.56, 0.45, 32, 1, false, 0, Math.PI), mats.begripa());
      h.position.copy(M(...onFace(b, mid, lowerish ? z1 - 0.5 : z0 + 0.5, 1.05)));
      // the half disc lies flat on the front, straight edge along the door's edge, round side toward the door's middle
      if (ax === "y") { h.rotation.z = Math.PI / 2; h.rotation.x = lowerish ? Math.PI : 0; } else h.rotation.set(0, -Math.PI / 2, lowerish ? -Math.PI / 2 : Math.PI / 2);
      h.castShadow = true; fg.add(h);
    } else if (s.handles === "cup_black") {
      // a 3.5 in crescent, 1 in tall, standing 0.8 in off the front: flat edge toward the door's edge
      const h = new THREE.Mesh(new THREE.CylinderGeometry(1.75, 1.75, 0.8, 32, 1, false, 0, Math.PI), mats.pullBlack);
      h.scale.x = 0.57;
      const drawer = kind === "drawer" && z1 - z0 < 14;
      h.position.copy(M(...onFace(b, mid, drawer ? (z0 + z1) / 2 + 0.5 : (lowerish ? z1 - 2 : z0 + 2), 1.2)));
      const up = drawer || lowerish;
      if (ax === "y") { h.rotation.z = Math.PI / 2; h.rotation.x = up ? Math.PI : 0; } else h.rotation.set(0, -Math.PI / 2, up ? -Math.PI / 2 : Math.PI / 2);
      h.castShadow = true; fg.add(h);
    } else if (s.handles === "bar_black") {
      // 160 mm centres, about 6.9 in over all, square section; shortened on a front too narrow for it
      const horiz = kind === "drawer", len = horiz ? Math.min(6.9, (u1 - u0) - 3) : Math.min(6.9, (z1 - z0) - 3);
      const hu = horiz ? mid : (u0 < 0.5 && u1 < w - 0.5 ? u1 - 2 : u0 + 2), hz = horiz ? (z0 + z1) / 2 : (lowerish ? z1 - 2.5 - len / 2 : z0 + 2.5 + len / 2);
      const bar = (u, z, d, lu, lz, ld) => { const m = new THREE.Mesh(ax === "y" ? new THREE.BoxGeometry(ld, lz, lu) : new THREE.BoxGeometry(lu, lz, ld), mats.pullBlack); m.position.copy(M(...onFace(b, u, z, d))); m.castShadow = true; fg.add(m); };
      bar(hu, hz, 1.75, horiz ? len : 0.5, horiz ? 0.5 : len, 0.4);
      for (const e of [-1, 1]) bar(horiz ? hu + e * (len / 2 - 0.25) : hu, horiz ? hz : hz + e * (len / 2 - 0.25), 1.2, 0.5, 0.5, 0.8);
    } else if (s.handles === "knob_match") {
      // a 1.2 in knob in the front's own colour, near the opening edge; centred on a drawer
      const horiz = kind === "drawer", hu = horiz ? mid : (u0 < 0.5 && u1 < w - 0.5 ? u1 - 2 : u0 + 2), hz = horiz ? (z0 + z1) / 2 : (lowerish ? z1 - 3 : z0 + 3);
      const nax = ax === "y" ? "x" : "y";
      cyl(fg, ...onFace(b, hu, hz, 1.2), 0.25, 0.9, nax, body);
      cyl(fg, ...onFace(b, hu, hz, 1.85), 0.6, 0.45, nax, body);
    } else if (s.handles === "bar") {
      const horiz = kind === "drawer", len = horiz ? Math.min(7, (u1 - u0) * 0.45) : 6;
      const hu = horiz ? mid : (u0 < 0.5 && u1 < w - 0.5 ? u1 - 2 : u0 + 2), hz = horiz ? (z0 + z1) / 2 : (lowerish ? z1 - 6 : z0 + 6);
      cyl(fg, ...onFace(b, hu, hz, 1.9), 0.28, len, horiz ? ax : "z", mats.steel);
      for (const e of [-1, 1]) cyl(fg, ...onFace(b, horiz ? hu + e * (len / 2 - 0.6) : hu, horiz ? hz : hz + e * (len / 2 - 0.6), 1.3), 0.2, 1.2, ax === "y" ? "x" : "y", mats.steel);
    }
    // how it opens, for the exploded view: a door turns on its outer edge, a drawer slides with its box
    if (kind === "door" || kind === "corner") {
      const hinge = kind === "corner" || (u1 > w - 0.01 && u0 > 0.01) ? u1 : u0, d = hinge === u0 ? 1 : -1, dir = ew ? [0, d] : [d, 0];
      const [hx, hy] = onFace(b, hinge, 0, 0.4), pivot = new THREE.Group();
      pivot.position.copy(M(hx, hy, 0)); fg.position.copy(M(-hx, -hy, 0)); pivot.add(fg); parent.add(pivot);
      G.fronts.push({ kind: "door", pivot, sign: Math.sign(dir[1] * n[0] - dir[0] * n[1]) });
    } else if (kind === "drawer") {
      const y = mine.find((q) => q.front === i);
      if (y) {
        const hs = Math.min(y.dz * 0.75, 6), m = mats.drawer, o = { cast: false };
        box(fg, y.x - 0.5, y.y - 0.5, y.z - 0.5, y.dx + 1, y.dy + 1, 0.5, m, o);
        box(fg, y.x - 0.5, y.y - 0.5, y.z, 0.5, y.dy + 1, hs, m, o); box(fg, y.x + y.dx, y.y - 0.5, y.z, 0.5, y.dy + 1, hs, m, o);
        box(fg, y.x, y.y - 0.5, y.z, y.dx, 0.5, hs, m, o); box(fg, y.x, y.y + y.dy, y.z, y.dx, 0.5, hs, m, o);
      }
      parent.add(fg); G.fronts.push({ kind: "drawer", group: fg, e: y ? y.e : [n[0] * 20, n[1] * 20, 0, 0, 0, 0, 1] });
    } else parent.add(fg);
  });
}

// ---- the things in the cabinets (twin.json: things, bays, puts, stows; from model/inventory.py and stow())
// A thing is drawn from its parts, in its own frame: x across as you face it, y from its front to its back, z up.
function drawThings(root, ST, s) {
  const geo = {}, mat = {}, G0 = (k, make) => (geo[k] ||= make());
  const M0 = (hex, cls) => (mat[hex + cls] ||= cls === "glass" ? new THREE.MeshPhysicalMaterial({ color: new THREE.Color(hex), transparent: true, opacity: 0.4, roughness: 0.05, depthWrite: false, envMapIntensity: 1.2 })
    : std(hex, { metal: { metalness: 0.9, roughness: 0.35 }, iron: { metalness: 0.35, roughness: 0.8 }, wood: { roughness: 0.7 }, paper: { roughness: 0.9 }, soft: { roughness: 1 } }[cls] || { roughness: 0.5 }));
  const turn = { S: 0, E: Math.PI / 2, N: Math.PI, W: -Math.PI / 2 };
  for (const pi of ST.items) {
    const [ti, bi, x, y, z, rot] = T.puts[pi], th = T.things[ti], bay = T.bays[bi], g = new THREE.Group();
    g.position.copy(M(x, y, z)); g.rotation.y = turn[bay.face] + (rot ? Math.PI / 2 : 0);
    for (const [k, a, b, c, ...r] of th.parts) {
      let m;
      if (k === "b") { const [dx, dy, dz, col, cls] = r; m = new THREE.Mesh(G0("b" + [dx, dy, dz], () => new THREE.BoxGeometry(dx, dz, dy)), M0(col, cls)); m.position.set(a + dx / 2, c + dz / 2, -(b + dy / 2)); }
      else if (k === "c") { const [rad, h, col, cls, r2] = r; m = new THREE.Mesh(G0("c" + [rad, h, r2], () => new THREE.CylinderGeometry(r2 ?? rad, rad, h, 20)), M0(col, cls)); m.position.set(a, c + h / 2, -b); }
      else if (k === "h") { const [rad, len, axis, col, cls] = r; m = new THREE.Mesh(G0("h" + [rad, len], () => new THREE.CylinderGeometry(rad, rad, len, 12)), M0(col, cls)); if (axis === "x") m.rotation.z = Math.PI / 2; else m.rotation.x = Math.PI / 2; m.position.set(a, c, -b); }
      else { const [rad, col, cls] = r; m = new THREE.Mesh(G0("s" + rad, () => new THREE.SphereGeometry(rad, 12, 10)), M0(col, cls)); m.position.set(a, c, -b); }
      m.castShadow = r.at(-1) !== "glass" && r.at(-2) !== "glass"; m.receiveShadow = true; g.add(m);
    }
    g.userData.tip = th.label + " · " + bay.place + ", " + bay.words;
    root.add(g);
    // shut away behind a door or in a drawer: not drawn until the cabinets start to open
    G.items.push({ g, home: [x, y, z], e: bay.e, shut: bay.kind !== "counter" && !bay.seen && !(bay.kind === "pantry" && s.pantry === "open" && bay.host.startsWith("pantry_shelf")) });
  }
}
// The exploded view, t from 0 to 1. Doors swing open first. Then each compartment's contents slide out of the
// cabinet and rise to where they can be seen, a base cabinet from the bottom drawer up (views/twin.py explode()).
const ease = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
function phases(e, t) {
  const n = e[6] || 1, len = 0.76 / n, t0 = 0.2 + len * e[5];
  return [ease((t - t0) / (0.4 * len)), ease((t - t0 - 0.4 * len) / (0.6 * len))];
}
function applyExplode(t) {
  const open = ease((t - 0.01) / 0.2);
  for (const f of G.fronts) {
    if (f.kind === "door") f.pivot.rotation.y = f.sign * open * 1.8;
    else { const [p1] = phases(f.e, t); f.group.position.copy(M(f.e[0] * p1, f.e[1] * p1, 0)); }
  }
  for (const it of G.items) {
    const [p1, p2] = phases(it.e, t), e = it.e;
    it.g.position.copy(M(it.home[0] + e[0] * p1 + e[2] * p2, it.home[1] + e[1] * p1 + e[3] * p2, it.home[2] + e[4] * p2));
    it.g.visible = !it.shut || t > 0.005;
  }
  G.t = t; G.dirty = true; shadowsDirty();
}
function shadowsDirty() { if (G.renderer) G.renderer.shadowMap.needsUpdate = true; }

// ---- the cabinet labels (an overlay): what is kept in each drawer and behind each door, as a tag on its front.
// A drawer has one tag. Behind doors and in the pantry there is one for each set of kinds, over the shelves that hold it;
// a cabinet or drawer the plan leaves bare says so. The names are each kind's `short` in model/inventory.py.
function buildLabels(ST, L) {
  const host = G.labelHost; if (!host) return;
  host.replaceChildren(); G.labels = []; host.hidden = !view.labels;
  if (!view.labels) return;
  const vol = new Map();
  for (const pi of ST.items) { const [ti, bi] = T.puts[pi], th = T.things[ti]; if (!vol.has(bi)) vol.set(bi, {}); const m = vol.get(bi); m[th.group] = (m[th.group] || 0) + th.w * th.d * th.h; }
  const N = { E: [1, 0], W: [-1, 0], S: [0, 1], N: [0, -1] }, tags = new Map(), full = new Set();
  for (const bi of ST.bays) {
    const bay = T.bays[bi]; if (bay.kind === "counter") continue;
    const kinds = Object.entries(vol.get(bi) || {}).sort((a, b) => b[1] - a[1]).map(([g]) => T.kinds[g].short);     // the bulkiest kind first
    const text = kinds.slice(0, 3).join(" · ") + (kinds.length > 3 ? " +" + (kinds.length - 3) : ""), drawer = bay.kind === "drawer";
    if (text && !drawer) full.add(bay.unit);
    const key = drawer ? bay.id : bay.unit + "|" + text, n = N[bay.face];
    if (!tags.has(key)) tags.set(key, { text, unit: bay.unit, drawer, pts: [] });
    // the tag hangs 3 in proud of the compartment's open side, and goes where its contents go in the exploded view
    tags.get(key).pts.push({ a: [bay.x + bay.dx / 2 + n[0] * (bay.dx / 2 + 3), bay.y + bay.dy / 2 + n[1] * (bay.dy / 2 + 3), bay.z + bay.dz / 2], e: bay.e });
  }
  for (const tag of tags.values()) {
    if (!tag.text && (tag.unit === "pantry" || (!tag.drawer && full.has(tag.unit)))) continue;      // a bare shelf beside full ones needs no tag
    const node = el("div", { class: "cfg-label" + (tag.text ? "" : " is-empty"), text: tag.text || "Empty" });
    host.append(node); G.labels.push({ node, pts: tag.pts, w: node.offsetWidth, h: node.offsetHeight });
  }
  // what can stand between the eye and a tag, as boxes: the cabinets, the appliances, the counters, and the walls,
  // posts and brick inside the room (an outside wall counts only while it is not faded away: see placeLabels)
  G.occ = L.boxes.map((i) => T.boxes[i]).filter((b) => ["base", "upper", "tall", "appliance", "counter", "panel", "filler"].includes(b.kind))
    .concat(T.room.filter((b) => b.kind === "post" || b.kind === "brick" || (b.kind === "wall" && b.inner))).map((b) => [b.x, b.y, b.z, b.x + b.dx, b.y + b.dy, b.z + b.dz]);
}
function behind(eye, q, boxes) {      // does the sight line from the eye to q pass through one of the boxes?
  const d = [q[0] - eye[0], q[1] - eye[1], q[2] - eye[2]];
  for (const b of boxes) {
    let t0 = 0, t1 = 1;
    for (let i = 0; i < 3 && t0 <= t1; i++) {
      const lo = b[i] + 0.4, hi = b[i + 3] - 0.4;
      if (Math.abs(d[i]) < 1e-9) { if (eye[i] < lo || eye[i] > hi) t0 = 2; continue; }
      const u = (lo - eye[i]) / d[i], v = (hi - eye[i]) / d[i];
      t0 = Math.max(t0, Math.min(u, v)); t1 = Math.min(t1, Math.max(u, v));
    }
    if (t0 <= t1) return true;
  }
  return false;
}
const _lv = new THREE.Vector3();
function placeLabels() {      // every frame: each tag to where its compartment is on screen; hidden when out of sight or under a nearer tag
  if (!G.labels || !G.labels.length || !view.labels) return;
  const W = G.host.clientWidth, H = G.host.clientHeight, c = G.cam.position, eye = [c.x, c.z, c.y], t = G.t || 0, rows = [], shown = [];
  const occ = G.occ.concat(G.walls.filter((w) => w.box && !w.hidden).map((w) => w.box));
  G.cam.updateMatrixWorld();
  for (const lb of G.labels) {
    let x = 0, y = 0, z = 0;
    for (const { a, e } of lb.pts) { const [p1, p2] = phases(e, t); x += a[0] + e[0] * p1 + e[2] * p2; y += a[1] + e[1] * p1 + e[3] * p2; z += a[2] + e[4] * p2; }
    const n = lb.pts.length; x /= n; y /= n; z /= n;
    _lv.copy(M(x, y, z)).project(G.cam);
    if (!lb.w) { lb.w = lb.node.offsetWidth; lb.h = lb.node.offsetHeight; }
    rows.push({ lb, sx: (_lv.x + 1) / 2 * W, sy: (1 - _lv.y) / 2 * H, dist: Math.hypot(x - eye[0], y - eye[1], z - eye[2]),
      ok: _lv.z < 1 && Math.abs(_lv.x) < 1 && Math.abs(_lv.y) < 1 && !behind(eye, [x, y, z], occ) });
  }
  for (const r of rows.sort((p, q) => p.dist - q.dist)) {
    // a tag near the edge of the view is pushed back inside it rather than cut off
    const w = r.lb.w, h = r.lb.h, x = Math.max(4, Math.min(W - w - 4, r.sx - w / 2)), y = Math.max(4, Math.min(H - h - 4, r.sy - h / 2)), box = [x - 3, y - 1, x + w + 3, y + h + 1];
    const ok = r.ok && !shown.some((o) => o[0] < box[2] && o[2] > box[0] && o[1] < box[3] && o[3] > box[1]);
    if (ok) { shown.push(box); r.lb.node.style.transform = "translate(" + Math.round(x) + "px," + Math.round(y) + "px)"; }
    r.lb.node.style.visibility = ok ? "visible" : "hidden";
  }
}

function drawAppliance(parent, b, mats) {
  const w = faceW(b), ax = alongAxis(b);
  const bar = (u, z, len, axis, d = 2.2) => { cyl(parent, ...onFace(b, u, z, d), 0.36, len, axis, mats.steelDark); for (const e of [-1, 1]) cyl(parent, ...onFace(b, axis === "z" ? u : u + e * (len / 2 - 1), axis === "z" ? z + e * (len / 2 - 1) : z, d - 0.7), 0.26, 1.4, ax === "y" ? "x" : "y", mats.steelDark); };
  if (b.role === "fridge") {
    const body = { ...b, ...(b.face === "E" ? { dx: b.dx - 3 } : b.face === "W" ? { x: b.x + 3, dx: b.dx - 3 } : b.face === "N" ? { y: b.y + 3, dy: b.dy - 3 } : { dy: b.dy - 3 }) };
    box(parent, body.x, body.y, body.z + 0.5, body.dx, body.dy, body.dz - 0.5, mats.fridgeSide, { r: 0.3 });
    panel(parent, body, 0, w / 2, 29, 70, 3, mats.steel, { r: 0.5, gap: 0.12 }); panel(parent, body, w / 2, w, 29, 70, 3, mats.steel, { r: 0.5, gap: 0.12 });
    panel(parent, body, 0, w, 2, 29, 3, mats.steel, { r: 0.5, gap: 0.12 });
    bar(w / 2 - 2, 49, 26, "z", 4.6); bar(w / 2 + 2, 49, 26, "z", 4.6); bar(w / 2, 25.5, 24, ax, 4.6);
  } else if (b.role === "range") {
    box(parent, b.x, b.y, b.z, b.dx - 1.5, b.dy, b.dz - 0.4, mats.steel, { r: 0.2 });
    box(parent, b.x + 0.5, b.y + 0.3, 35.6, b.dx - 1.2, b.dy - 0.6, 0.5, mats.blackGlass, { r: 0.1 });
    for (const [bx, by, rad] of [[8, 8, 4.2], [8, 22, 3.2], [17, 8, 3.2], [17, 22, 4.2]]) {
      const ring = new THREE.Mesh(new THREE.RingGeometry(rad - 0.25, rad, 48), new THREE.MeshBasicMaterial({ color: 0x4a4d52 })); ring.rotation.x = -Math.PI / 2; ring.position.copy(M(b.x + bx, b.y + by, 36.13)); parent.add(ring);
    }
    const f = { ...b, dx: b.dx - 1.5 };
    panel(parent, f, 0, w, 3.5, 9, 1.2, mats.steel, { r: 0.2, gap: 0.1 });
    panel(parent, f, 0, w, 9, 30.5, 1.5, mats.steel, { r: 0.25, gap: 0.1 });
    panel(parent, f, 3.5, w - 3.5, 12, 26, 0.12, mats.blackGlass, { off: 1.5, gap: 0, r: 0 });
    panel(parent, f, 0, w, 30.5, 35.4, 1.5, mats.steel, { r: 0.25, gap: 0.1 });
    for (let i = 0; i < 5; i++) cyl(parent, ...onFace(f, 4 + i * (w - 8) / 4, 33, 2.1), 0.75, 1.2, ax === "y" ? "x" : "y", mats.steelDark);
    bar(w / 2, 28.6, w - 5, ax, 3.4);
  } else if (b.role === "dishwasher") {
    box(parent, b.x, b.y, 4.5, b.dx, b.dy, b.dz - 4.5, mats.carcass);
    panel(parent, b, 0, w, 4.5, b.dz, 0.9, mats.steel, { r: 0.2 });
    panel(parent, b, 2.5, w - 2.5, 31.2, 32.4, 0.25, mats.steelDark, { off: 0.9, gap: 0, r: 0.1 });
    const k = b.face === "S" ? [b.x, b.y, b.dx, b.dy - 3] : [b.x, b.y, b.dx - 3, b.dy]; box(parent, k[0], k[1], 0, k[2], k[3], 4.5, mats.toe);
  } else if (b.role === "hood") {
    // a chimney hood (catalog.hood): the canopy in its style, the flue cover up to the ceiling
    const spec = T.catalog.hood[S.hood] || {}, steel = !spec.hex || spec.hex === "#C9CBCD";
    const fin = steel ? mats.steel : std(spec.hex, { roughness: 0.55 }), shell = spec.shell ? std(spec.shell, { roughness: 0.55 }) : fin;
    const flue = T.boxes.find((o) => o.id === "hood_flue") || { dx: 10, dy: 11 };
    if (b.id === "hood_flue") { box(parent, b.x, b.y, b.z, b.dx, b.dy, b.dz, shell, { r: 0.15 }); return; }
    const band = 2.5, yc = b.y + b.dy / 2;
    box(parent, b.x, b.y, b.z, b.dx, b.dy, band, fin, { r: 0.25 });
    box(parent, b.x + 1.5, b.y + 1.5, b.z - 0.05, b.dx - 3, b.dy - 3, 0.1, mats.steelDark, { cast: false });     // the filters underneath
    if (spec.style === "slab") box(parent, b.x, yc - flue.dy / 2, b.z + band, flue.dx, flue.dy, b.dz - band, shell, { r: 0.15 });
    else if (spec.style === "glass") {
      box(parent, b.x, yc - flue.dy / 2, b.z + band, flue.dx, flue.dy, b.dz - band, shell, { r: 0.15 });
      const gx0 = b.dx - 1, gz0 = b.z + band + 0.3, gx1 = flue.dx, gz1 = b.z + b.dz - 0.5, len = Math.hypot(gx1 - gx0, gz1 - gz0);
      const pane = new THREE.Mesh(new THREE.BoxGeometry(len, 0.3, b.dy - 1), mats.hoodGlass);
      pane.position.copy(M(b.x + (gx0 + gx1) / 2, yc, (gz0 + gz1) / 2)); pane.rotation.z = Math.atan2(gz1 - gz0, gx1 - gx0); parent.add(pane);
    } else frustumE(parent, b.x, yc, b.z + band, b.dz - band, [b.dx, b.dy], [flue.dx, flue.dy], shell);
  } else if (b.role === "microwave") {
    box(parent, b.x, b.y, b.z, b.dx, b.dy, b.dz, std("#1b1d20", { roughness: 0.35, metalness: 0.4 }), { r: 0.4 });
    const f = { ...b, face: b.face || "S" }; panel(parent, f, 1, faceW(f) - 5, b.z + 1, b.z + b.dz - 1, 0.15, mats.blackGlass, { gap: 0, r: 0 });
  } else box(parent, b.x, b.y, b.z, b.dx, b.dy, b.dz, mats.steel, { r: 0.3 });
}

// a counter slab with a real opening and a steel bowl in it
function slabWithSink(parent, b, sk, mats, apron) {
  const sh = new THREE.Shape(); sh.moveTo(0, 0); sh.lineTo(b.dx, 0); sh.lineTo(b.dx, b.dy); sh.lineTo(0, b.dy); sh.closePath();
  const hx = sk.x - b.x, hy = sk.y - b.y, r = 1.2, hole = new THREE.Path();
  hole.moveTo(hx + r, hy); hole.lineTo(hx + sk.dx - r, hy); hole.quadraticCurveTo(hx + sk.dx, hy, hx + sk.dx, hy + r); hole.lineTo(hx + sk.dx, hy + sk.dy - r);
  hole.quadraticCurveTo(hx + sk.dx, hy + sk.dy, hx + sk.dx - r, hy + sk.dy); hole.lineTo(hx + r, hy + sk.dy); hole.quadraticCurveTo(hx, hy + sk.dy, hx, hy + sk.dy - r); hole.lineTo(hx, hy + r); hole.quadraticCurveTo(hx, hy, hx + r, hy);
  sh.holes.push(hole);
  const geo = new THREE.ExtrudeGeometry(sh, { depth: b.dz - 0.2, bevelEnabled: true, bevelThickness: 0.1, bevelSize: 0.1, bevelSegments: 2 });
  geo.rotateX(Math.PI / 2);                    // shape (x, y) -> (x, z); thickness goes down
  worldUV(geo, b.x, b.z + b.dz - 0.1, b.y);
  const m = new THREE.Mesh(geo, mats.counter); m.position.copy(M(b.x, b.y, b.z + b.dz - 0.1)); m.castShadow = m.receiveShadow = true; parent.add(m);
  const bowl = apron ? std("#f6f6f2", { roughness: 0.12 }) : mats.steelDark, d = sk.dz - 0.1, t = 0.3, top = b.z + b.dz - 0.2;
  box(parent, sk.x, sk.y, top - d, sk.dx, sk.dy, t, bowl, { cast: false });
  box(parent, sk.x - t, sk.y, top - d, t, sk.dy, d, bowl, { cast: false }); box(parent, sk.x + sk.dx, sk.y, top - d, t, sk.dy, d, bowl, { cast: false });
  box(parent, sk.x, sk.y - t, top - d, sk.dx, t, d, bowl, { cast: false }); box(parent, sk.x, sk.y + sk.dy, top - d, sk.dx, t, d, bowl, { cast: false });
  cyl(parent, sk.x + sk.dx / 2, sk.y + sk.dy / 2, top - d + t + 0.05, 1.7, 0.1, "z", std("#55585c", { metalness: 1, roughness: 0.3 }), { cast: false });
}
// A faucet to the maker's stated height and reach (catalog.faucet: style, h_in,
// reach_in, body, arm). "gooseneck": a plain high arc with a pull-down head.
// "spring": a riser, an exposed coil over the arc, the hose inside it, and the
// spray head docked at the end of a side arm, the commercial look.
class HelixCurve extends THREE.Curve {
  constructor(path, radius, turns, axis) { super(); this.path = path; this.radius = radius; this.turns = turns; this.axis = axis; }
  getPoint(t, target = new THREE.Vector3()) {
    const p = this.path.getPoint(t), tan = this.path.getTangent(t).normalize();
    const n = new THREE.Vector3().crossVectors(this.axis, tan).normalize(), a = 2 * Math.PI * this.turns * t;
    return target.copy(p).addScaledVector(n, Math.cos(a) * this.radius).addScaledVector(this.axis, Math.sin(a) * this.radius);
  }
}
function faucet(parent, x, y, z, dirY, mats, spec) {
  const f = spec || { style: "gooseneck", h_in: 15.6, reach_in: 8.6, body: "round", arm: false };
  const h = f.h_in, reach = f.reach_in, P = (a, b2, c) => M(x + a, y + b2, z + c);
  const lever = (lz, len) => { cyl(parent, x + 1.6, y, z + lz, 0.28, len, "x", mats.steel); cyl(parent, x + 1.6 + len / 2, y, z + lz, 0.34, 0.6, "x", mats.steel); };
  if (f.style !== "spring") {
    const k = h / 15.6, r = reach / 8.6;
    const pts = [[0, 0, 0], [0, 0, 11 * k], [0, dirY * 1.5 * r, 14.5 * k], [0, dirY * 5 * r, 15.6 * k], [0, dirY * 8 * r, 14 * k], [0, dirY * 8.6 * r, 11 * k]].map(([a, b2, c]) => P(a, b2, c));
    const tube = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 48, 0.55, 16), mats.steel); tube.castShadow = true; parent.add(tube);
    cyl(parent, x, y, z + 1.2, 0.95, 2.4, "z", mats.steel); lever(2.2, 3.2);
    cyl(parent, x, y + dirY * 8.6 * r, z + 10.4 * k, 0.7, 1.6, "z", mats.steelDark);
    return;
  }
  // the riser: a round or square body to a little over half the height, on a flange
  const riserH = 0.52 * h, bodyR = 0.95;
  if (f.body === "square") { box(parent, x - 0.9, y - 0.9, z, 1.8, 1.8, riserH, mats.steel, { r: 0.15 }); box(parent, x - 1.5, y - 1.5, z, 3, 3, 0.4, mats.steel, { r: 0.2 }); }
  else { cyl(parent, x, y, z + riserH / 2, bodyR, riserH, "z", mats.steel); cyl(parent, x, y, z + 0.2, 1.5, 0.4, "z", mats.steel); }
  lever(riserH - 1.8, 3.4);
  // the arc the coil follows: from the riser's top, up to the stated height, over and down to the dock
  const dock = riserH - 1.5, apex = h - 0.9;
  const arc = new THREE.CatmullRomCurve3([P(0, 0, riserH - 0.5), P(0, 0, riserH + 0.3 * (apex - riserH)), P(0, dirY * reach * 0.12, apex - 0.6), P(0, dirY * reach * 0.5, apex),
    P(0, dirY * reach * 0.9, apex - 0.35 * (apex - dock)), P(0, dirY * reach, dock + 1.6)]);
  const hose = new THREE.Mesh(new THREE.TubeGeometry(arc, 64, 0.42, 12), mats.hose); hose.castShadow = true; parent.add(hose);
  const coilLen = arc.getLength(), turns = Math.round(coilLen / 0.42);      // about 0.42 in of pitch, like the real coils
  const coil = new THREE.Mesh(new THREE.TubeGeometry(new HelixCurve(arc, 0.78, turns, new THREE.Vector3(1, 0, 0)), Math.min(2400, turns * 14), 0.1, 6), mats.steel);
  coil.castShadow = true; parent.add(coil);
  cyl(parent, x, y, z + riserH - 0.3, 1.0, 0.7, "z", mats.steel);
  // the spray head, docked at the arc's end, and the side arm that holds it
  const hx = x, hy = y + dirY * reach;
  cyl(parent, hx, hy, z + dock + 0.9, 0.78, 1.8, "z", mats.steel);
  cyl(parent, hx, hy, z + dock - 1.1, 0.8, 2.2, "z", mats.steelDark);
  if (f.body === "square") cyl(parent, hx, hy, z + dock - 2.9, 0.5, 1.6, "z", mats.steel, { r2: 1.5 });
  else cyl(parent, hx, hy, z + dock - 2.7, 0.75, 1.2, "z", mats.steel, { r2: 1.0 });
  if (f.arm) {
    const armZ = z + dock - 0.3;
    const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, reach - 1.6, 10), mats.steel);
    arm.rotation.x = Math.PI / 2; arm.position.copy(M(x, y + dirY * (reach - 1.6) / 2 + dirY * 0.8, armZ)); arm.castShadow = true; parent.add(arm);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.95, 0.16, 8, 24), mats.steel); ring.rotation.x = Math.PI / 2; ring.position.copy(M(hx, hy, armZ)); parent.add(ring);
  }
}
function chair(parent, x, y, rot, m) {
  const g = new THREE.Group(); g.position.copy(M(x, y, 0)); g.rotation.y = rot; parent.add(g);
  const add = (mesh, px, py, pz) => { mesh.position.set(px, pz, py); mesh.castShadow = true; mesh.receiveShadow = true; g.add(mesh); };
  add(new THREE.Mesh(new RoundedBoxGeometry(15, 0.8, 15, 2, 0.35), m), 0, 0, 17.5);
  add(new THREE.Mesh(new RoundedBoxGeometry(14, 9, 0.7, 2, 0.3), m), 0, 7.2, 29);
  for (const [lx, ly] of [[-6.5, -6.5], [6.5, -6.5], [-6.5, 6.5], [6.5, 6.5]]) add(new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.6, 17.3, 10), m), lx, ly, 8.6);
  for (const lx of [-6.5, 6.5]) add(new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 16, 10), m), lx, 7.2, 25);
}
function person(parent, x, y, h, color, name) {
  const g = new THREE.Group(), m = std(color, { roughness: 0.6 }), r = h * 0.105, bodyH = h * 0.56, legH = h * 0.30, headR = h * 0.068;
  const leg = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.75, r * 0.6, legH, 16), std(shade(color, 0.6))); leg.position.y = legH / 2;
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(r, bodyH - 2 * r, 6, 16), m); body.position.y = legH + bodyH / 2;
  const head = new THREE.Mesh(new THREE.SphereGeometry(headR, 20, 16), std("#e9c9a8")); head.position.y = h - headR;
  for (const p of [leg, body, head]) { p.castShadow = true; g.add(p); }
  g.position.copy(M(x, y, 0)); const tag = label(name, "#222"); tag.position.set(0, h + 7, 0); tag.scale.multiplyScalar(0.8); g.add(tag); parent.add(g);
}

// The house as it is lived in, from the five photographs (inputs/references/photo-*.jpg):
// what stands on the counters, the table and the floor on an ordinary day. A layer,
// not a measurement: nothing here is in the model and no check reads it. Counter
// things stay on the wall runs, which every layout keeps.
function drawClutter(root, s, byId, mats) {
  const c = (hex, o) => std(hex, { roughness: 0.75, ...o }), Z = 36;
  const pot = (x, y, z, r, h, hex = "#6f7479") => cyl(root, x, y, z + h / 2, r, h, "z", c(hex), { r2: r * 0.8 });
  const leaves = (x, y, z, n, h, spread, hex = "#3f7d48") => { for (let i = 0; i < n; i++) { const a = i * 2.4, m = cyl(root, x + Math.cos(a) * spread * 0.4, y + Math.sin(a) * spread * 0.4, z + h / 2, 0.15, h * (0.7 + 0.3 * ((i * 7) % 5) / 5), "z", c(hex), { r2: 1.3, cast: false }); m.rotation.z += Math.cos(a) * 0.22; m.rotation.x += Math.sin(a) * 0.22; } };
  const bush = (x, y, z, r, hex = "#3f8a4f") => { for (const [dx, dy, dz, k] of [[0, 0, 0, 1], [r * 0.6, 0.2 * r, 0.3 * r, 0.7], [-r * 0.5, 0.4 * r, 0.2 * r, 0.75], [0.1 * r, -r * 0.6, 0.4 * r, 0.65]]) { const m = new THREE.Mesh(new THREE.SphereGeometry(r * k, 10, 8), c(hex)); m.position.copy(M(x + dx, y + dy, z + r + dz)); m.castShadow = true; root.add(m); } };
  // ---- the long wall's counter, north of the range: the stand mixer and a mug
  cyl(root, 14, 50, Z + 2.2, 1.7, 4.4, "z", c("#2f4a46"));
  // ---- south of the range: papers and a child's craft. (The toaster oven, the espresso machine, the soap and
  // everything else the kitchen keeps are no longer clutter: the model places them, see drawThings.)
  box(root, 6, 116, Z, 9, 11, 1.6, c("#f1efe6")); box(root, 7, 117, Z + 1.6, 8, 9, 1.2, c("#d9c7a0")); box(root, 13, 112, Z, 10, 12, 0.15, c("#f08fc0"), { cast: false });
  // ---- the sink wall: a shopping bag left on the counter
  box(root, 121, 6, Z, 13, 7, 14, c("#2a63b8", { roughness: 0.9 }), { r: 0.8 });
  const win = byId.window; if (win) { cyl(root, win.x + win.dx * 0.3, 3.5, 75, 0.06, 14, "z", c("#444"), { cast: false }); pot(win.x + win.dx * 0.3, 3.5, 62, 3, 5, "#b9643c"); bush(win.x + win.dx * 0.3, 3.5, 64, 4.2); }
  for (const [x, y, z] of [[6, 12, 84], [6, 40, 84], [122, 6, 84]]) { pot(x, y, z, 1.8, 3, "#f3f1ea"); bush(x, y, z + 2, 2.2, "#5a9a52"); }
  // ---- the island, if there is one: the mail and a fruit bowl at the seats' end
  const isl = byId.isl_top; if (isl) { box(root, isl.x + isl.dx - 14, isl.y + 6, isl.z + isl.dz, 9, 11, 0.5, c("#f3f1ea")); cyl(root, isl.x + isl.dx - 12, isl.y + isl.dy - 12, isl.z + isl.dz + 1.6, 5.5, 3.2, "z", c("#d9d3c3"), { r2: 3 }); for (const [dx, dy, hex] of [[-1.5, 0, "#e0a22a"], [1.6, 0.8, "#c5402c"], [0, -1.8, "#e98a1f"]]) { const m = new THREE.Mesh(new THREE.SphereGeometry(1.6, 10, 8), c(hex)); m.position.copy(M(isl.x + isl.dx - 12 + dx, isl.y + isl.dy - 12 + dy, isl.z + isl.dz + 3.4)); root.add(m); } }
  // ---- by the pillar and the office wall: the two steel bins, a shoebox on a carton
  cyl(root, 167, 84, 13, 6.5, 26, "z", mats.steel); box(root, 176, 77, 0, 17, 13, 26, mats.steel, { r: 1 }); box(root, 147, 79, 0, 11, 9, 9, c("#b58a5a")); box(root, 148, 80, 9, 9, 6, 3.5, c("#c8302c"));
  if (!view.furniture) return;                          // the rest sits on, or beside, the furniture
  // ---- the dining table: flowers, tissues, napkins, glasses, the post
  const ty = T.table_y ?? 118, tz = 30.25;
  cyl(root, 216, ty + 70, tz + 4, 2.4, 8, "z", c("#e4c33a")); bush(216, ty + 70, tz + 7, 4.5, "#c7463a"); leaves(216, ty + 70, tz + 6, 5, 9, 5, "#3f7d48");
  box(root, 210, ty + 40, tz, 4.5, 4.5, 5, c("#e7ded0"), { r: 0.4 }); box(root, 222, ty + 52, tz, 6, 5, 1.6, c("#b3202c"), { r: 0.7 }); box(root, 206, ty + 84, tz, 6, 5, 1.6, c("#b3202c"), { r: 0.7 });
  for (const [x, y] of [[204, ty + 22], [208, ty + 25]]) cyl(root, x, y, tz + 2.6, 1.4, 5.2, "z", mats.glass, { cast: false });
  box(root, 220, ty + 92, tz, 9, 11, 0.6, c("#f3f1ea")); box(root, 221, ty + 93, tz + 0.6, 8, 10, 0.3, c("#d7dde6"));
  // ---- the east wall: the children's pictures between the shelves and the brick, things on the shelves, the monstera
  for (const [y, z, w, h, hex] of [[128, 62, 9, 8, "#3c6fb0"], [139, 63, 9, 7, "#d9a13a"], [128, 51, 9, 8, "#4a8f6a"], [139, 51, 8, 9, "#d4552c"]]) { box(root, 271.2, y, z, 0.8, w, h, c("#1b1b1d")); box(root, 271, y + 1, z + 1, 0.3, w - 2, h - 2, c(hex), { cast: false }); }
  for (const b of T.room.filter((r) => r.kind === "wallshelf")) { for (let i = 0; i < Math.max(1, Math.floor(b.dy / 9)); i++) { const y = b.y + 3 + i * 9; if (i % 3 === 1) { pot(b.x + 4, y, b.z + b.dz, 1.6, 2.6, "#e9e4d2"); leaves(b.x + 4, y, b.z + b.dz + 2, 4, 6, 3, "#5a9a52"); } else box(root, b.x + 2, y - 1.5, b.z + b.dz, 3.5, 3, 3 + (i % 2) * 2, c(["#7a4a2c", "#d9c7a0", "#3c6fb0"][i % 3]), { r: 0.3 }); } }
  pot(262, 100, 0, 6, 9, "#b9643c"); bush(262, 100, 9, 8, "#2f7a45"); leaves(262, 100, 8, 6, 16, 9, "#2f7a45");
  // ---- the couch and the rug: a blanket, two cushions, toys, an open carton, things on the coffee table
  const sb = T.room.find((b) => b.id === "f_sofa_seat");
  if (sb) { box(root, sb.x + sb.dx - 24, sb.y - 0.5, 14, 20, sb.dy * 0.8, 19.5, c("#efe8d8", { roughness: 1 }), { r: 2 }); box(root, sb.x + 14, sb.y + 12, 18, 13, 5, 12, c("#f2f2ee"), { r: 2 }); box(root, sb.x + 30, sb.y + 13, 18, 12, 5, 11, c("#22262c"), { r: 2 }); }
  const toys = ["#e23b3b", "#2f7fd6", "#f2b430", "#3aa860", "#8a4fc0", "#f08fc0"];
  [[156, 334, 3], [171, 344, 2], [188, 331, 4], [204, 348, 2.4], [221, 338, 3], [196, 352, 2], [163, 352, 2.6], [230, 326, 2]].forEach(([x, y, k], i) => { if (i % 2) { const m = new THREE.Mesh(new THREE.SphereGeometry(k * 0.8, 10, 8), c(toys[i % 6])); m.position.copy(M(x, y, 0.5 + k * 0.8)); m.castShadow = true; root.add(m); } else box(root, x, y, 0.5, k * 1.6, k * 1.2, k, c(toys[i % 6]), { r: 0.3 }); });
  box(root, 206, 328, 0.5, 14, 11, 0.4, c("#b58a5a")); box(root, 206, 327.4, 0.5, 14, 0.6, 5, c("#b58a5a")); box(root, 205.4, 328, 0.5, 0.6, 11, 5, c("#b58a5a"));
  box(root, 156, 304, 15.2, 9, 7, 0.5, c("#f3f1ea")); box(root, 170, 309, 15.2, 5, 2, 1, c("#e9e9e4"), { r: 0.3 }); cyl(root, 182, 306, 17.2, 1.2, 4, "x", c("#f08fc0"));
  // ---- at the stair rail: the snake plant in its grey pot, and a carton with two cushions on it
  pot(98, 286, 0, 8, 13, "#70757a"); leaves(98, 286, 12, 9, 34, 8, "#3c6b3a");
  box(root, 92, 256, 0, 22, 15, 7, c("#b58a5a")); box(root, 93, 257, 7, 12, 9, 3.5, c("#6a55b5"), { r: 1.2 }); box(root, 104, 259, 7, 10, 11, 4.5, c("#2e3f5c"), { r: 1.6 });
  // ---- by the south windows: the low bookshelf; a pumpkin on the hearth side; the guitar painting over the stairs
  box(root, 100, 360, 0, 34, 12, 20, woodMat("#d8b97a"), { r: 0.3 }); for (let i = 0; i < 9; i++) box(root, 102 + i * 3.3, 361, 2, 2.6, 9, 9 + (i % 3) * 2, c(toys[i % 6]), { cast: false });
  { const m = new THREE.Mesh(new THREE.SphereGeometry(4, 12, 8), c("#e07a1f")); m.scale.y = 0.75; m.position.copy(M(256, 210, 3)); m.castShadow = true; root.add(m); }
  box(root, 0.1, 318, 44, 0.6, 26, 26, c("#f2efe8")); for (const [dy, dz, w, h, hex] of [[2, 2, 10, 22, "#2f7fd6"], [12, 2, 12, 12, "#e2852a"], [12, 14, 12, 10, "#c5402c"], [24, 2, 0.1, 0.1, "#fff"]]) box(root, 0.05, 318 + dy, 44 + dz, 0.75, w, h, c(hex), { cast: false });
}

function initScene(host) {
  G.host = host;
  const r = (G.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true, powerPreference: "high-performance" }));
  // A browser that has lost its GPU draws WebGL in software, where every frame takes about a second: there,
  // draw at 1x and leave out the ambient-occlusion pass (?quality=full puts them back).
  const gl = r.getContext(), dbg = gl.getExtension("WEBGL_debug_renderer_info");
  G.soft = !/[?&]quality=full\b/.test(location.search) && /swiftshader|llvmpipe|softpipe|software|basic render/i.test(dbg ? String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : "");
  r.setPixelRatio(G.soft ? 1 : Math.min(devicePixelRatio, 2));
  r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
  r.shadowMap.autoUpdate = false;     // the sun is fixed: the shadow map is redrawn when the scene changes (shadowsDirty), not each frame
  r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 0.8;
  host.append(r.domElement);
  RectAreaLightUniformsLib.init();
  G.scene = new THREE.Scene();
  G.pmrem = new THREE.PMREMGenerator(r);
  G.roomEnv = G.pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  G.scene.environment = G.roomEnv; G.scene.environmentIntensity = 0.3;
  G.cubeRT = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType });
  G.cube = new THREE.CubeCamera(2, 3000, G.cubeRT); G.cube.position.copy(M(96, 112, 56)); G.scene.add(G.cube);
  G.cam = new THREE.PerspectiveCamera(42, 1, 3, 4000);
  G.ctl = new OrbitControls(G.cam, r.domElement);
  Object.assign(G.ctl, { enableDamping: true, dampingFactor: 0.08, maxPolarAngle: Math.PI / 2 - 0.02, minDistance: 12, maxDistance: 900 });
  G.ctl.addEventListener("change", () => { G.dirty = true; G.camMoved = true; });
  // daylight: sun through the south gable, sky from each window, the skylight, and a little bounce
  G.scene.add(new THREE.HemisphereLight(0xdfe9f5, 0xc9b79c, 0.22));
  const sun = new THREE.DirectionalLight(0xfff0dc, 1.7);
  sun.position.copy(M(250, 640, 330)); sun.target.position.copy(M(130, 200, 0));
  sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.5; sun.shadow.radius = 5;
  Object.assign(sun.shadow.camera, { left: -340, right: 340, top: 340, bottom: -340, near: 50, far: 1600 });
  G.scene.add(sun, sun.target);
  const area = (color, intensity, w, h, pos, look) => { const l = new THREE.RectAreaLight(color, intensity, w, h); l.position.copy(M(...pos)); l.lookAt(M(...look)); G.scene.add(l); };
  area(0xe8f1ff, 2.2, 180, 100, [176, 374, 75], [176, 0, 40]);     // south gable windows
  area(0xeaf2ff, 2.4, 49, 40, [78.5, 1, 64], [78.5, 100, 40]);     // sink window
  area(0xffffff, 2.6, 32, 36, [82, 38, 95], [82, 38, 0]);         // skylight over the sink run
  area(0xfff3e2, 0.8, 52, 80, [228, 78, 40], [228, 200, 40]);      // office slider
  for (const [x, y] of [[9, 40], [9, 105], [9, 137], [38, 9], [122, 9]]) { const p = new THREE.PointLight(0xffe2b8, 140, 60, 2); p.position.copy(M(x, y, 52.5)); G.scene.add(p); }
  if (!G.soft) try {
    const rt = new THREE.WebGLRenderTarget(4, 4, { samples: 4, type: THREE.HalfFloatType });
    G.composer = new EffectComposer(r, rt);
    G.composer.addPass(new RenderPass(G.scene, G.cam));
    G.gtao = new GTAOPass(G.scene, G.cam, 4, 4);
    G.gtao.updateGtaoMaterial({ radius: 9, distanceExponent: 1.4, thickness: 1.2, scale: 1.25, samples: 16, distanceFallOff: 1, screenSpaceRadius: false });
    G.gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 5, radiusExponent: 1, rings: 2, samples: 16 });
    G.composer.addPass(G.gtao);
    G.composer.addPass(new OutputPass());
  } catch (e) { G.composer = null; }
  new ResizeObserver(resize).observe(host);
  resize(); setCamera(view.cam in CAMS ? view.cam : "overview");
  const tip = el("div", { class: "cfg-tip", hidden: true }), ray = new THREE.Raycaster(), at = new THREE.Vector2();
  G.labelHost = el("div", { class: "cfg-labels", hidden: true });
  host.append(G.labelHost, tip);
  let pending = null;
  r.domElement.addEventListener("pointermove", (ev) => {
    if (ev.buttons) { tip.hidden = true; return; }
    pending = ev;
    requestAnimationFrame(() => {
      if (!pending) return; const e = pending; pending = null;
      const box = r.domElement.getBoundingClientRect();
      at.set(((e.clientX - box.left) / box.width) * 2 - 1, -((e.clientY - box.top) / box.height) * 2 + 1);
      ray.setFromCamera(at, G.cam);
      const hit = ray.intersectObjects(G.items.filter((it) => it.g.visible).map((it) => it.g), true)[0];
      let o = hit && hit.object; while (o && !o.userData.tip) o = o.parent;
      tip.hidden = !o; if (o) { tip.textContent = o.userData.tip; tip.style.left = e.clientX - box.left + 14 + "px"; tip.style.top = e.clientY - box.top + 14 + "px"; }
    });
  });
  r.domElement.addEventListener("pointerleave", () => { tip.hidden = true; });
  let visible = true;
  new IntersectionObserver((e) => (visible = e[0].isIntersecting)).observe(host);
  (function loop() {
    requestAnimationFrame(loop);
    if (!visible || document.hidden) return;
    const moving = G.ctl.update() || G.camMoved, now = performance.now(); G.camMoved = false;
    if (moving) { frame(true); G.dirty = false; G.settle = now; }
    else if (G.dirty) { frame(false); G.dirty = false; G.settle = 0; }
    else if (G.settle && now - G.settle > 150) { frame(false); G.settle = 0; }
  })();
}
function frame(fast) {
  fadeWalls(); placeLabels();
  if (G.composer && !fast) { try { G.composer.render(); return; } catch (e) { G.composer = null; } }
  G.renderer.render(G.scene, G.cam);
}
function resize() {
  const w = G.host.clientWidth, h = G.host.clientHeight;
  if (!w || !h) return;
  G.renderer.setSize(w, h, false); G.cam.aspect = w / h; G.cam.updateProjectionMatrix();
  if (G.composer) G.composer.setSize(w, h);
  G.dirty = true;
}
const CAMS = {
  overview: { label: "Overview", pos: [380, 400, 270], look: [100, 115, 15], fov: 38 },
  plan: { label: "Plan", pos: [120, 150.5, 640], look: [120, 150, 0], fov: 38 },
  living: { label: "From the living room", pos: [168, 248, 62], look: [56, 92, 42], fov: 60 },
  hall: { label: "From the hallway", pos: [84, 214, 61], look: [72, 30, 40], fov: 66 },
  cook: { label: "At the range", pos: [118, 150, 62], look: [14, 66, 44], fov: 62 },
  prep: { label: "At the prep counter", pos: [70, 126, 60], look: [2, 108, 46], fov: 52 },
  sink: { label: "At the sink", pos: [112, 78, 56], look: [78, 4, 44], fov: 42 },
  pantry: { label: "Facing the alcove", pos: [84, 56, 60], look: [170, 49, 46], fov: 58 },
  child: { label: "5-year-old's eyes", pos: [150, 150, 39], look: [20, 80, 34], fov: 66 },
};
const inside = () => { const p = G.cam.position; return p.y < 150 && p.x > -5 && p.x < 277 && p.z > -5 && p.z < 381; };
function setCamera(name) {
  const c = CAMS[name]; view.cam = name;
  if (!G.scene) return;
  G.cam.position.copy(M(...c.pos)); G.ctl.target.copy(M(...c.look)); G.cam.fov = c.fov;
  G.cam.updateProjectionMatrix(); G.ctl.update(); G.dirty = true;
}
function fadeWalls() {
  // seen from outside, a wall between the camera and the room goes faint and the ceiling comes off
  const out = !inside() || G.cam.position.y > 96;
  if (G.shell) G.shell.visible = !out;
  for (const w of G.walls) {
    const hide = out && G.cam.position.clone().sub(w.center).dot(w.out) > 0;
    if (w.hidden === hide) continue;
    // `transparent` is compiled into the wall's shader: without needsUpdate a wall that was solid when the scene
    // was built stays solid when it should fade, and walls come and go with the order things were clicked in
    w.hidden = hide; w.mesh.material.opacity = hide ? 0.06 : 1; w.mesh.material.transparent = hide; w.mesh.material.depthWrite = !hide; w.mesh.material.needsUpdate = true; w.mesh.castShadow = !hide; shadowsDirty();
  }
}
function captureEnv() {
  // the gloss fronts reflect THIS room: its windows, its floor, its brick
  try {
    G.over.visible = false; if (G.shell) G.shell.visible = true;
    for (const w of G.walls) { w.hidden = null; w.mesh.material.opacity = 1; w.mesh.material.transparent = false; w.mesh.material.depthWrite = true; w.mesh.material.needsUpdate = true; w.mesh.castShadow = true; }
    G.scene.environment = G.roomEnv; G.scene.environmentIntensity = 0.3;
    G.cube.update(G.renderer, G.scene);
    if (G.env) G.env.dispose();
    G.env = G.pmrem.fromCubemap(G.cubeRT.texture).texture;
    G.scene.environment = G.env; G.scene.environmentIntensity = 0.75;
  } catch (e) { G.scene.environment = G.roomEnv; }
  G.over.visible = true;
}

function rebuild() {
  if (!G.scene) return;
  const s = S, L = layoutOf(s), cat = T.catalog, line = cat.cab_line[s.cab_line];
  for (const g of [G.root, G.over]) if (g) { G.scene.remove(g); g.traverse((o) => { if (o.geometry) o.geometry.dispose(); }); }
  const root = (G.root = new THREE.Group()), over = (G.over = new THREE.Group()), shell = (G.shell = new THREE.Group());
  G.scene.add(root, over); root.add(shell); G.walls = [];
  const lowerHex = T.colors[s.lower_color].hex, upperHex = T.colors[s.upper_color].hex;
  const counter = cat.counter[s.counter], floor = cat.floor[s.floor], splash = cat.backsplash[s.backsplash];
  const begripaMats = Object.fromEntries(Object.entries(BEGRIPA).map(([n, hex]) => [n, std(hex, { roughness: 0.45 })]));
  let begripaN = 0;
  if (view.begripa !== "mixed" && !BEGRIPA[view.begripa]) view.begripa = "yellow";
  const mats = {
    lower: T.colors[s.lower_color].texture === "wood" ? woodFront(lowerHex, line.sheen) : lacquer(lowerHex, line.sheen),
    upper: T.colors[s.upper_color].texture === "wood" ? woodFront(upperHex, line.sheen) : lacquer(upperHex, line.sheen),
    carcass: std(shade(lowerHex, 0.92), { roughness: 0.5 }), carcassUp: std(shade(upperHex, 0.97), { roughness: 0.5 }),
    toe: std("#1c1c1c", { roughness: 0.7 }), recess: std(shade(lowerHex, 0.3), { roughness: 0.9 }), recessUp: std(shade(upperHex, 0.5), { roughness: 0.9 }),
    shelf: std("#eeece6", { roughness: 0.6 }), drawer: std("#e4e2dc", { roughness: 0.55 }),
    pipe: std("#1d1d1f", { metalness: 0.6, roughness: 0.4 }),     hose: std("#2a2b2e", { roughness: 0.55, metalness: 0.15 }),     pullBlack: std("#1b1b1d", { roughness: 0.6 }),     steel: steelMat(false), steelDark: steelMat(true), fridgeSide: std("#5e6165", { metalness: 0.6, roughness: 0.5 }),
    blackGlass: new THREE.MeshPhysicalMaterial({ color: 0x0b0c0e, roughness: 0.06, clearcoat: 1, clearcoatRoughness: 0.02 }),
    counter: stoneMat(counter, s.counter), begripa: () => begripaMats[view.begripa === "mixed" ? BEGRIPA_MIX[begripaN++ % BEGRIPA_MIX.length] : view.begripa],
    wall: () => std("#f3f0e9", { roughness: 0.93 }), trim: std("#f7f5f0", { roughness: 0.6 }),
    glass: new THREE.MeshPhysicalMaterial({ color: 0xdfeef6, transparent: true, opacity: 0.16, roughness: 0.02, metalness: 0, envMapIntensity: 1.4 }),
    doorGlass: new THREE.MeshPhysicalMaterial({ color: 0xe6f0f2, transparent: true, opacity: 0.14, roughness: 0.03, metalness: 0, envMapIntensity: 1.6, depthWrite: false }),
    hoodGlass: new THREE.MeshPhysicalMaterial({ color: 0xcfdfe4, transparent: true, opacity: 0.4, roughness: 0.04, metalness: 0, envMapIntensity: 1.6 }),
  };
  // ---- the room
  const V = T.vault || [[-5, 96], [185, 150], [277, 120]], WH = T.wall_h || 96;
  const zc = (x) => (x <= V[1][0] ? V[0][1] + (x - V[0][0]) * (V[1][1] - V[0][1]) / (V[1][0] - V[0][0]) : V[1][1] + (x - V[1][0]) * (V[2][1] - V[1][1]) / (V[2][0] - V[1][0]));
  const beamX = V[1][0], beamZ = V[1][1] - 9;              // the ridge beam's centre line and underside
  const center = M(136, 188, 48);
  for (const b of T.room) {
    if (b.kind === "furniture" || b.kind === "rug" || b.kind === "sofa") continue;
    if (b.kind === "floor") { box(root, b.x, b.y, b.z, b.dx, b.dy, b.dz, floorMats(floor, b.dx, b.dy), { cast: false }); continue; }
    if (b.kind === "wall") {
      const m = box(root, b.x, b.y, b.z, b.dx, b.dy, b.dz, mats.wall());
      const c = M(b.x + b.dx / 2, b.y + b.dy / 2, 48), out = c.clone().sub(center);
      if (b.dx < b.dy) out.set(Math.sign(out.x) || 1, 0, 0); else out.set(0, 0, Math.sign(out.z) || 1);
      if (!b.inner) G.walls.push({ mesh: m, center: c, out, box: [b.x, b.y, b.z, b.x + b.dx, b.y + b.dy, b.z + b.dz] });   // a wall inside the room is never faded away
      continue;
    }
    if (b.kind === "glass") {
      box(root, b.x, b.y, b.z, b.dx, b.dy, b.dz, mats.glass, { cast: false });
      const n = Math.max(1, Math.round(b.dx / 45));    // mullions and a frame
      for (let i = 0; i <= n; i++) box(root, b.x + i * (b.dx - 2) / n, b.y - 0.5, b.z, 2, 3, b.dz, mats.trim, { cast: true });
      box(root, b.x, b.y - 0.5, b.z + b.dz - 2, b.dx, 3, 2, mats.trim); box(root, b.x, b.y - 0.5, b.z + b.dz * 0.52, b.dx, 3, 2, mats.trim);
      continue;
    }
    if (b.kind === "rail") {
      box(root, b.x, b.y, b.z + b.dz - 2.5, b.dx, b.dy, 2.5, woodMat("#7a4a2c"));
      const horiz = b.dx > b.dy, len = horiz ? b.dx : b.dy, n = Math.max(2, Math.round(len / 40));
      for (let i = 0; i <= n; i++) box(root, horiz ? b.x + i * (len - 1.5) / n : b.x + 0.25, horiz ? b.y + 0.25 : b.y + i * (len - 1.5) / n, 0, 1.5, 1.5, b.dz - 2.5, std("#1d1d1f", { metalness: 0.6, roughness: 0.4 }));
      for (let k = 1; k < 7; k++) cyl(root, b.x + b.dx / 2, b.y + b.dy / 2, k * 4.8, 0.09, len, horiz ? "x" : "y", mats.steelDark, { cast: false });
      continue;
    }
    if (b.kind === "post") {
      // floor to the vaulted ceiling. What stands above the wall plate comes off with the ceiling when the room is seen from outside
      const top = Math.min(b.z + b.dz, b.x < beamX + 4 && b.x + b.dx > beamX - 4 ? beamZ : 1e9);
      box(root, b.x, b.y, b.z, b.dx, b.dy, Math.min(top, WH) - b.z, mats.wall(), { r: 0.15 });
      if (top > WH) box(shell, b.x, b.y, WH, b.dx, b.dy, top - WH, mats.wall(), { r: 0.15 });
      continue;
    }
    if (b.kind === "wallshelf") {
      box(root, b.x, b.y, b.z, b.dx, b.dy, b.dz, woodMat("#9a5a2e"), { r: 0.1 });
      for (const y of [b.y + 3, b.y + b.dy - 3]) { cyl(root, b.x + b.dx / 2, y, b.z - 0.4, 0.4, b.dx - 1, "x", mats.pipe, { cast: false }); cyl(root, b.x + b.dx - 0.6, y, b.z - 2, 0.4, 3.2, "z", mats.pipe, { cast: false }); }
      continue;
    }
    const look = { brick: brickMat(), stair: std("#2c2622", { roughness: 0.95 }), firebox: std("#6e5a40", { roughness: 0.95 }) }[b.kind];
    box(root, b.x, b.y, b.z, b.dx, b.dy, b.dz, look);
  }
  // backdrops seen through the windows
  const sky = new THREE.MeshBasicMaterial({ map: skyTex(), toneMapped: false });
  const bd = (x, y, z, w, h, ry) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), sky); m.position.copy(M(x, y, z)); m.rotation.y = ry; shell.add(m); };
  bd(176, 470, 60, 520, 260, Math.PI); bd(78, -40, 70, 200, 120, 0);
  // furniture, as it stands in the photographs
  if (view.furniture) {
    const top = woodMat("#c98f52"), teal = std("#1f7f8a", { roughness: 0.5 }), tolix = steelMat(false);
    const ty = T.table_y ?? 118;          // the table's north end, from the model: clear of the office's sliding door
    box(root, 196, ty, 28.5, 40, 108, 1.75, top, { r: 0.3 });
    for (const [lx, ly] of [[199, ty + 4], [230, ty + 4], [199, ty + 101], [230, ty + 101]]) box(root, lx, ly, 0, 3.5, 3.5, 28.5, teal);
    box(root, 199, ty + 6, 22, 3, 96, 3.5, teal); box(root, 230.5, ty + 6, 22, 3, 96, 3.5, teal);
    for (const dy of [20, 54, 88]) { chair(root, 186, ty + dy, -Math.PI / 2, tolix); chair(root, 246, ty + dy, Math.PI / 2, tolix); }
    const sb = T.room.find((b) => b.id === "f_sofa_seat"), bb = T.room.find((b) => b.id === "f_sofa_back");
    if (sb && bb) {     // the new couch: square arms, a low square back, block cushions, in a spice colour. It faces south
      const spice = std("#B4532A", { roughness: 0.96 }), cushion = std("#BC5B30", { roughness: 0.98 }), arm = 10, top = bb.z + bb.dz, seat = sb.z + sb.dz;
      const inW = sb.dx - 2 * arm, half = inW / 2;
      for (const [lx, ly] of [[1.5, 1.5], [sb.dx - 4.5, 1.5], [1.5, sb.dy - 4.5], [sb.dx - 4.5, sb.dy - 4.5]]) box(root, sb.x + lx, sb.y + ly, 0, 3, 3, 2.5, std("#2a211c", { roughness: 0.6 }));
      box(root, sb.x, sb.y, 2.5, sb.dx, sb.dy, 9, spice, { r: 0.8 });                                   // the base
      box(root, sb.x, sb.y, 2.5, sb.dx, bb.dy, top - 2.5, spice, { r: 1 });                              // the back
      for (const x of [sb.x, sb.x + sb.dx - arm]) box(root, x, sb.y, 2.5, arm, sb.dy, seat + 6.5, spice, { r: 1 });   // square arms
      for (const i of [0, 1]) {
        box(root, sb.x + arm + i * half + 0.2, sb.y + bb.dy, 11.5, half - 0.4, sb.dy - bb.dy + 0.5, seat - 11.5 + 1, cushion, { r: 1.2 });       // seat cushions
        box(root, sb.x + arm + i * half + 0.2, sb.y + bb.dy - 0.5, seat + 1, half - 0.4, 7.5, top - seat - 1.5, cushion, { r: 1.4 });           // back cushions
      }
    }
    const rug = cached("rug", () => { const r = rng(4); return canvasTex(256, 256, (g, w, h) => { g.fillStyle = "#a7adb0"; g.fillRect(0, 0, w, h); for (let i = 0; i < 26; i++) { g.fillStyle = ["#d8d6cf", "#7f878c", "#c9b24a", "#8f959a"][Math.floor(r() * 4)]; g.fillRect(Math.floor(r() * 8) * 32, Math.floor(r() * 8) * 32, 32 + Math.floor(r() * 3) * 32, 32); } }); });
    box(root, 140, 290, 0, 100, 70, 0.5, std("#ffffff", { map: rug, roughness: 1 }), { cast: false });
    for (const x of [150, 200]) { const arm = std("#5a3d66", { roughness: 0.95 }); box(root, x, 338, 4, 30, 28, 12, arm, { r: 3 }); box(root, x, 358, 12, 30, 8, 16, arm, { r: 3 }); }
    box(root, 269.5, 215, 44, 1.6, 42, 24, mats.blackGlass, { r: 0.3 });        // the television south of the fireplace
    box(root, 150, 300, 0, 42, 22, 15, woodMat("#b5773f"), { r: 0.4 });         // coffee table
  }
  // ---- the kitchen
  const byId = {}; for (const i of L.boxes) byId[T.boxes[i].id] = T.boxes[i];
  const ST = T.stows[L.stow], bays = ST.bays.map((i) => T.bays[i]);
  G.fronts = []; G.items = [];
  for (const i of L.boxes) {
    const b = T.boxes[i];
    if (b.kind === "base" || b.kind === "upper" || b.kind === "tall") drawCabinet(root, b, mats, s, line, bays);
    else if (b.kind === "panel" || b.kind === "filler") box(root, b.x, b.y, b.z, b.dx, b.dy, b.dz, b.role === "upper" ? mats.upper : mats.lower, { r: 0.08 });
    else if (b.kind === "appliance") drawAppliance(root, b, mats);
    else if (b.kind === "counter") {
      const sk = b.id === "top_w2" ? byId.sink : b.id === "isl_top" ? byId.prep_sink : null;
      if (sk) slabWithSink(root, b, sk, mats, sk.id === "sink" && cat.sink[s.sink].style === "apron"); else box(root, b.x, b.y, b.z, b.dx, b.dy, b.dz, mats.counter, { r: 0.18 });
    } else if (b.kind === "window") {
      box(root, b.x - 2.5, 0, b.z - 2.5, b.dx + 5, 1.2, 2.5, mats.trim); box(root, b.x - 2.5, 0, b.z + b.dz, b.dx + 5, 1.2, 2.5, mats.trim);
      box(root, b.x - 2.5, 0, b.z, 2.5, 1.2, b.dz, mats.trim); box(root, b.x + b.dx, 0, b.z, 2.5, 1.2, b.dz, mats.trim); box(root, b.x + b.dx / 2 - 0.75, 0, b.z, 1.5, 1.0, b.dz, mats.trim);
      const pane = new THREE.Mesh(new THREE.PlaneGeometry(b.dx, b.dz), new THREE.MeshBasicMaterial({ map: skyTex(), toneMapped: false })); pane.position.copy(M(b.x + b.dx / 2, 0.25, b.z + b.dz / 2)); root.add(pane);
    } else if (b.kind === "shelf") box(root, b.x, b.y, b.z, b.dx, b.dy, b.dz, woodMat("#d8c7a6"), { r: 0.1 });
    else if (b.kind === "openshelf") box(root, b.x, b.y, b.z, b.dx, b.dy, b.dz, T.colors[s.upper_color].texture === "wood" ? mats.upper : woodMat("#c9a57a"), { r: 0.12 });
    else if (b.kind === "door") {       // the pantry door, hinged at its north edge: it opens west, into the kitchen
      const fg = new THREE.Group(), pivot = new THREE.Group(), hx = b.x + b.dx / 2, hy = b.y;
      pivot.position.copy(M(hx, hy, 0)); fg.position.copy(M(-hx, -hy, 0)); pivot.add(fg); root.add(pivot);
      box(fg, b.x, b.y, b.z, b.dx, b.dy, b.dz, mats.trim, { r: 0.1 }); cyl(fg, b.x - 1.2, b.y + b.dy - 3, 36, 0.5, 4, "y", mats.steel);
      G.fronts.push({ kind: "door", pivot, sign: -1 });
    }
    else if (b.kind === "stool") {
      const cx = b.x + 7.5, cy = b.y + 7.5, m = steelMat(true);
      box(root, cx - 6.5, cy - 6.5, 24.2, 13, 13, 0.9, m, { r: 0.4 });
      for (const [ex, ey] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.55, 25, 10), m); leg.position.copy(M(cx + ex * 6.6, cy + ey * 6.6, 12.2)); leg.rotation.set(ey * 0.07, 0, -ex * 0.07); leg.castShadow = true; root.add(leg); }
      for (const e of [-1, 1]) { cyl(root, cx, cy + e * 7, 8, 0.3, 14, "x", m); cyl(root, cx + e * 7, cy, 8, 0.3, 14, "y", m); }
    } else if (b.kind === "sink") {
      const wall = b.id === "sink";
      if (wall && cat.sink[s.sink].style === "apron") { const ah = cat.sink[s.sink].apron_h || 9.4; box(root, b.x - 0.5, 23.3, 35.9 - ah, b.dx + 1, 2.9, ah, std("#f6f6f2", { roughness: 0.12 }), { r: 0.6 }); }
      faucet(root, b.x + b.dx / 2, wall ? b.y - 1.4 : b.y + b.dy + 1.6, 36, wall ? 1 : -1, mats, wall ? cat.faucet[s.faucet] : cat.faucet.macksjon);
    }
  }
  // the magnetic knife strip, where the model puts it, with five knives on it
  const ks = (T.knife_strips || {})[s.knife_strip];
  if (ks && !(s.knife_strip === "fridge_panel" && s.fridge_at !== "hall")) {
    box(root, ks.x, ks.y, ks.z, ks.dx, ks.dy, ks.dz, std("#1c1c1e", { roughness: 0.5, metalness: 0.4 }), { r: 0.12 });
    const alongY = ks.face === "E", len = alongY ? ks.dy : ks.dx, handle = std("#2a2420", { roughness: 0.7 });
    [[2.2, 8, 1.7], [5.6, 6.5, 1.3], [9, 7.5, 1.9], [12.4, 5, 1.0], [15.4, 3.6, 0.8]].forEach(([u, blade, w]) => {
      if (u > len - 1) return;
      const top = ks.z + ks.dz + 3.6, bz = ks.z + ks.dz - blade;       // handle above the strip, blade hanging below it
      if (alongY) { box(root, ks.x + ks.dx, ks.y + u - w / 2, bz, 0.08, w, blade, mats.steel, { cast: false }); box(root, ks.x + ks.dx - 0.1, ks.y + u - 0.45, ks.z + ks.dz, 0.7, 0.9, top - ks.z - ks.dz, handle, { r: 0.2 }); }
      else { box(root, ks.x + u - w / 2, ks.y - 0.08, bz, w, 0.08, blade, mats.steel, { cast: false }); box(root, ks.x + u - 0.45, ks.y - 0.6, ks.z + ks.dz, 0.9, 0.7, top - ks.z - ks.dz, handle, { r: 0.2 }); }
    });
  }
  drawThings(root, ST, s); buildLabels(ST, L);
  if (view.clutter) drawClutter(root, s, byId, mats);
  // backsplash and the light strips under the uppers
  const w1End = s.fridge_at === "hall" ? 153 : 189;
  if (splash.usd_sqft > 0) {
    const sm = s.backsplash === "quartz_slab" ? mats.counter : splash.look === "talavera" ? talaveraMat(false) : splash.look === "talavera_half" ? talaveraMat("half") : splash.look === "talavera_sparse" ? talaveraMat(true) : splash.look === "merrick" ? merrickMat(false) : splash.look === "merrick_half" ? merrickMat("half") : splash.look === "merrick_sparse" ? merrickMat(true) : splash.look === "merrick_sparse_solids" ? merrickMat(true, true) : splash.look === "merrick_stripe" ? merrickMat("stripe", false, splash.stripe_z0 || 41.5)
      : splash.look === "kiln_wedge" ? kilnWedgeMat(kilnGlazes(s).map((g) => splash.glazes[g].hex))
      : splash.look === "vita" ? vitaMat(s.splash_vita, splash.blends[s.splash_vita], splash, splash.grouts[splashGrout(s)].hex, 36, L.splash_hood) : tileMat(splash.hex);
    box(root, 0, 0, 36, 0.35, w1End, 18, sm, { cast: false });
    // over the range the tile goes on up to the hood, between the wall cabinets either side (model: splash_over_range())
    const sh = L.splash_hood; if (sh && sh.length) box(root, 0, sh[0], sh[2], 0.35, sh[1] - sh[0], sh[3] - sh[2], sm, { cast: false });
    const sm2 = sm.userData.otherWall ? sm.userData.otherWall() : sm;      // a laid-out pattern starts elsewhere in its run on the sink wall
    const win = byId.window, sill = win ? Math.min(54, win.z - 2.5) : 54;      // on the sink wall the tile runs under the window and up each side of it, not across it
    box(root, 0, 0, 36, 138, 0.35, sill - 36, sm2, { cast: false });
    if (win && sill < 54) { box(root, 0, 0, sill, win.x - 2.5, 0.35, 54 - sill, sm2, { cast: false }); box(root, win.x + win.dx + 2.5, 0, sill, 138 - (win.x + win.dx + 2.5), 0.35, 54 - sill, sm2, { cast: false }); }
  }
  const glow = new THREE.MeshBasicMaterial({ color: 0xfff0d8, toneMapped: false });
  { const isl = byId.isl_top; if (isl) for (const end of waterfallEnds(s)) box(root, isl.x, end === "north" ? isl.y : isl.y + isl.dy - isl.dz, 0, isl.dx, isl.dz, isl.z + 0.02, mats.counter, { r: 0.18 }); }
  for (const i of L.boxes) { const b = T.boxes[i]; if (b.kind === "upper" && b.z < 60 && b.id !== "w1_u_hood") { if (b.face === "E") box(root, 2, b.y + 1.5, b.z - 0.25, 0.8, b.dy - 3, 0.2, glow, { cast: false }); else box(root, b.x + 1.5, 2, b.z - 0.25, b.dx - 3, 0.8, 0.2, glow, { cast: false }); } }
  // ---- the ceiling: a vault rising from the long wall to a ridge beam, with the skylight. Indoors only.
  const ceil = std("#f5f2eb", { roughness: 0.95, side: THREE.DoubleSide });
  const quad = (pts, material) => { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pts.flatMap((p) => M(...p).toArray()), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.computeVertexNormals(); const m = new THREE.Mesh(g, material); m.receiveShadow = true; shell.add(m); return m; };
  quad([[-5, -5, zc(-5)], [185, -5, 150], [185, 381, 150], [-5, 381, zc(-5)]], ceil); quad([[185, -5, 150], [277, -5, zc(277)], [277, 381, zc(277)], [185, 381, 150]], ceil);
  for (const y of [-5, 376]) { const sh = new THREE.Shape(); sh.moveTo(-5, 96); sh.lineTo(-5, zc(-5)); sh.lineTo(185, 150); sh.lineTo(277, zc(277)); sh.lineTo(277, 96); sh.closePath(); const g = new THREE.ExtrudeGeometry(sh, { depth: 5, bevelEnabled: false }); const m = new THREE.Mesh(g, mats.wall()); m.position.set(0, 0, y); shell.add(m); }
  box(shell, 272, -5, 96, 5, 386, zc(277) - 96, mats.wall(), { cast: false });
  box(shell, -75, 204, 96, 70, 59, 1, mats.wall(), { cast: false });
  box(shell, 181, -5, 141, 8, 386, 9, woodMat("#6b3a2a"), { cast: false });        // the ridge beam
  const gable = new THREE.Shape(); gable.moveTo(95, 100); gable.lineTo(95, zc(95) - 4); gable.lineTo(185, 144); gable.lineTo(262, zc(262) - 4); gable.lineTo(262, 100); gable.closePath();
  const gm = new THREE.Mesh(new THREE.ShapeGeometry(gable), new THREE.MeshBasicMaterial({ map: skyTex(), toneMapped: false, side: THREE.DoubleSide })); gm.position.set(0, 0, 375.6); shell.add(gm);
  for (const x of [95, 140, 185, 224, 262]) box(shell, x - 1.5, 374.5, 100, 3, 1.6, zc(x) - 104, mats.trim, { cast: false });
  // ---- over the sink run the ceiling is flat, with the skylight in it. Where it stops, a wall parallel to the sink wall
  // rises to the vault: a triangle over the kitchen, with three cube sconces, and the office's front wall east of the pillar.
  const SF = T.soffit, skyMat = new THREE.MeshBasicMaterial({ color: 0xf4f9ff, toneMapped: false, side: THREE.DoubleSide });
  if (SF) {
    box(shell, SF.x0, -5, SF.z, SF.x1 + 5 - SF.x0, SF.y + 5, 1, ceil, { cast: false });
    quad([[66, 20, SF.z - 0.2], [98, 20, SF.z - 0.2], [98, 56, SF.z - 0.2], [66, 56, SF.z - 0.2]], skyMat);
    const sh = new THREE.Shape(); sh.moveTo(SF.x0, SF.z); sh.lineTo(SF.x0, zc(SF.x0)); sh.lineTo(V[1][0], V[1][1]); sh.lineTo(277, zc(277)); sh.lineTo(277, SF.z); sh.closePath();
    const tw = new THREE.Mesh(new THREE.ExtrudeGeometry(sh, { depth: SF.t, bevelEnabled: false }), mats.wall()); tw.position.set(0, 0, SF.y); tw.receiveShadow = true; shell.add(tw);
    const glow = new THREE.MeshBasicMaterial({ color: 0xffe9b0, toneMapped: false });
    for (const [x, z, hex] of T.sconces || []) {
      box(shell, x - 2.5, SF.y + SF.t, z - 2.5, 5, 4, 5, std(hex, { roughness: 0.5, emissive: new THREE.Color(hex), emissiveIntensity: 0.25 }), { cast: false });
      box(shell, x - 2, SF.y + SF.t + 0.4, z + 2.5, 4, 3.2, 0.2, glow, { cast: false }); box(shell, x - 2, SF.y + SF.t + 0.4, z - 2.7, 4, 3.2, 0.2, glow, { cast: false });
    }
  } else quad([[58, 38, zc(58) - 0.3], [102, 38, zc(102) - 0.3], [102, 82, zc(102) - 0.3], [58, 82, zc(58) - 0.3]], skyMat);
  // ---- overlays: never in the reflections
  if (view.doors) {
    const hit = new Set(L.blocked.map((p) => p[0]));
    for (const i of L.opens) { const o = T.boxes[i], bad = hit.has(o.id); const m = box(over, o.x, o.y, o.z, o.dx, o.dy, o.dz, new THREE.MeshBasicMaterial({ color: bad ? 0xd03b3b : 0x2a78d6, transparent: true, opacity: bad ? 0.5 : 0.16, depthWrite: false }), { cast: false, receive: false }); m.renderOrder = 5; }
  }
  if (view.flow) {
    const f = L.flow, wet = f.pt_prep || f.pt_sink, pts = [wet, f.pt_range, f.pt_fridge, wet], ok = L.checks.C3.ok && L.checks.C4.ok, col = ok ? 0x2e9d5f : 0xe04545;
    for (let i = 0; i < 3; i++) {
      const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.LineCurve3(M(pts[i][0], pts[i][1], 0.8), M(pts[i + 1][0], pts[i + 1][1], 0.8)), 1, 0.75, 8), new THREE.MeshBasicMaterial({ color: col, depthTest: false, toneMapped: false })); m.renderOrder = 9; over.add(m);
      const t = label(L.legs[i].toFixed(1) + " ft", ok ? "#1f6a3f" : "#b3261e"); t.position.copy(M((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2, 5)); over.add(t);
    }
    if (f.island_rect) { const a = label(L.checks.C5.value + " in aisle", L.checks.C6.ok ? "#1f6a3f" : L.checks.C5.ok ? "#8a5a00" : "#b3261e"); a.position.copy(M((26 + f.island_rect[0]) / 2, f.island_rect[1] + 12, 40)); over.add(a); }
  }
  if (view.people !== "none") {
    const f = L.flow, k = T.people, isl = f.island_rect, wet = f.pt_prep || f.pt_sink, east = isl ? isl[2] + 10 : 110, hall = s.fridge_at === "hall";
    if (view.people === "weeknight") {
      person(over, wet[0] - 13, wet[1], 67, "#3f6fae", "cook"); person(over, east, isl ? isl[1] + 20 : 100, k.kid_big, "#d07a3a", "8 yr"); person(over, east, isl ? isl[3] - 20 : 130, k.kid_small, "#c7559a", "5 yr");
    } else {
      person(over, f.pt_range[0] + 13, f.pt_range[1], 70, "#3f6fae", "cook"); person(over, wet[0] - 13, f.pt_prep ? wet[1] : wet[1] + 13, 64, "#3d8f6b", "prep");
      person(over, f.pt_sink[0] + 28, f.pt_sink[1] + 13, 66, "#8a63b5", "dishes"); person(over, f.pt_fridge[0] + (hall ? 14 : -16), f.pt_fridge[1], 68, "#b0503f", "guest");
      person(over, east, isl ? isl[1] + 20 : 100, k.kid_big, "#d07a3a", "8 yr");
      const p = s.microwave_at === "pantry" && hall; person(over, p ? 128 : east, p ? 52 : (isl ? isl[3] - 20 : 130), k.kid_small, "#c7559a", "5 yr");
    }
  }
  applyExplode(0); captureEnv();      // the room is reflected with its cabinets shut
  applyExplode(view.explode);
}

// ---------------------------------------------------------------- controls
// Each group folds: the page opens with all of them closed, its heading showing what is chosen in it. Which are
// open is kept while the controls are redrawn after a choice, not between visits.
const openGroups = new Set();
let groupNow = {};
function group(title, hint, ...kids) {
  const d = el("details", { class: "cfg-group", ontoggle: (e) => { if (e.target.open) openGroups.add(title); else openGroups.delete(title); } },
    el("summary", {}, el("h3", { text: title }), groupNow[title] ? el("span", { class: "cfg-group-now", text: groupNow[title] }) : null),
    el("div", { class: "cfg-group-body" }, hint ? el("p", { class: "cfg-hint", text: hint }) : null, ...kids));
  d.open = openGroups.has(title);
  return d;
}
function foldAll(open) {
  for (const d of document.querySelectorAll("#cfg-controls details.cfg-group")) { d.open = open; const t = d.querySelector("h3").textContent; if (open) openGroups.add(t); else openGroups.delete(t); }
}
// The Kiln wedge's glazes: click to add one (up to the maker's four) or take it out; the number on a swatch is its order.
function kilnPicker() {
  const o = T.catalog.backsplash.kiln_wedge, chosen = kilnGlazes(S), full = chosen.length >= o.max_glazes;
  const toggle = (g) => { const next = chosen.includes(g) ? chosen.filter((x) => x !== g) : full ? chosen : [...chosen, g]; if (next.length) set({ splash_kiln: next.join(",") }); };
  return el("div", { class: "cfg-sub" },
    el("h4", { text: "Glazes · " + chosen.length + " of " + o.max_glazes }),
    el("p", { class: "cfg-hint", text: chosen.map((g) => o.glazes[g].name).join(" · ") + (chosen.length > 1 ? ", in equal parts at random. " : ". ") + (full ? "Take one out to add another." : "Click a swatch to add it; click a chosen one to take it out.") }),
    el("div", { class: "cfg-swatches is-dense" }, Object.entries(o.glazes).map(([k, c]) => {
      const n = chosen.indexOf(k) + 1;
      return el("button", { class: "cfg-swatch" + (n ? " is-on" : ""), type: "button", title: c.name, "aria-label": c.name, "aria-pressed": String(!!n), "data-n": n ? String(n) : null,
        disabled: full && !n, style: "--sw:" + c.hex, onclick: () => toggle(k) });
    })),
    el("p", { class: "cfg-note", text: "Made to order: " + o.lead + "; 20 sq ft is the least order and 5 sq ft the least of a colour. The colours here are read off photographs: order the $4 chips before choosing." }));
}
// The Vita blends, each with a small picture of a sheet; for the 4 in variant, of a few tiles in charcoal grout.
function vitaPicker() {
  const o = T.catalog.backsplash[S.backsplash], big = (o.inches || 1) > 1, gr = splashGrout(S), grHex = o.grouts[gr].hex;
  return el("div", { class: "cfg-sub" }, el("h4", { text: "Blend" }),
    el("div", { class: "cfg-choices cfg-blends", role: "radiogroup" }, Object.entries(o.blends).map(([k, b]) => {
      const on = S.splash_vita === k;
      return el("button", { class: "cfg-choice cfg-blend" + (on ? " is-on" : ""), type: "button", role: "radio", "aria-checked": String(on), onclick: () => set({ splash_vita: k }) },
        el("img", { class: "cfg-blend-img", src: vitaThumb(k, b, o, grHex), alt: "" }),
        el("span", { class: "cfg-choice-label", text: b.name }),
        el("span", { class: "cfg-choice-sub", text: (big ? Math.round(blendShare(o, b) * 100) + "% coloured, from " + Math.round(b.share * 100) + "% in the 1 in blend" : b.recipe || "about " + Math.round(b.share * 100) + "% coloured, read off the photograph")
          + (b.custom ? (big ? " · our own mix" : " · our own mix: a Vita custom mix, $" + o.custom_usd_sqft + "/sq ft installed") : "") }));
    })),
    el("h4", { text: "Grout · " + o.grouts[gr].name + (S.splash_grout ? "" : ", this tile's own") }),
    el("div", { class: "cfg-swatches" }, Object.entries(o.grouts).map(([k, g]) => el("button", { class: "cfg-swatch cfg-grout" + (gr === k ? " is-on" : ""), type: "button", title: g.name + " grout", "aria-label": g.name + " grout",
      "aria-pressed": String(gr === k), style: "--sw:" + g.hex, onclick: () => set({ splash_grout: k }) }))),
    el("p", { class: "cfg-note", text: big
      ? "4 in Element tiles in the blend's colours, laid out by the setter: there is no premixed 4 in sheet, and whether Element has every colour of every blend was not read. " + o.lead[0].toUpperCase() + o.lead.slice(1) + "."
      : "In stock: " + o.lead + ". MCM is drawn to the maker's recipe; the other blends' recipes were not read, and are drawn from their sheet photographs." }));
}
function set(patch) { S = normalise({ ...S, ...patch }); save(); render(); }
function save() { try { localStorage.setItem(STORE, JSON.stringify({ S, view })); } catch (e) { /* private window */ } }
function choice(field, options, { delta = true, sub = null } = {}) {
  const now = bill(S).total;
  return el("div", { class: "cfg-choices", role: "radiogroup" }, options.map(([value, label, disabled]) => {
    const on = S[field] === value, fresh = !!(T.catalog[field] && T.catalog[field][value] && T.catalog[field][value].new);
    const d = delta && !on && !disabled ? totalWith({ [field]: value }) - now : null;
    return el("button", { class: "cfg-choice" + (on ? " is-on" : ""), type: "button", role: "radio", "aria-checked": String(on), disabled: !!disabled,
      onclick: () => set({ [field]: value }) },
      el("span", { class: "cfg-choice-label" }, fresh ? el("span", { class: "cfg-new", text: "New" }) : null, label),
      sub ? el("span", { class: "cfg-choice-sub", text: sub(value) }) : null,
      d != null ? el("span", { class: "cfg-delta " + (d > 0.5 ? "up" : d < -0.5 ? "down" : ""), text: signed(d) }) : null);
  }));
}
function swatches(field, ids) {
  const one = (id) => {
    const c = T.colors[id], on = S[field] === id, name = c.name + (c.ral ? " · " + c.ral : "") + (c.upcharge ? " · " + c.upcharge : "");
    return el("button", { class: "cfg-swatch" + (on ? " is-on" : "") + (c.finish ? " is-pearl" : ""), type: "button", title: name, "aria-label": name, "aria-pressed": String(on),
      style: "--sw:" + c.hex, onclick: () => set({ [field]: id }) });
  };
  if (ids.length <= 40) return el("div", { class: "cfg-swatches" }, ids.map(one));
  const fams = new Map();
  for (const id of [...ids].sort((a, b) => (T.colors[a].ral || "").localeCompare(T.colors[b].ral || ""))) {
    const f = T.colors[id].family || "Other"; if (!fams.has(f)) fams.set(f, []); fams.get(f).push(id);
  }
  return el("div", { class: "cfg-families" }, [...fams].map(([f, list]) => {
    const d = el("details", { class: "cfg-family" }, el("summary", {}, el("span", { text: f }), el("span", { class: "cfg-family-n", text: String(list.length) })),
      el("div", { class: "cfg-swatches is-dense" }, list.map(one)));
    if (list.includes(S[field])) d.open = true;
    return d;
  }));
}
const catOpts = (g) => Object.entries(T.catalog[g]).map(([k, o]) => [k, o.label]);

function renderControls() {
  const cat = T.catalog, line = cat.cab_line[S.cab_line], host = $("#cfg-controls");
  const lc = T.colors[S.lower_color], uc = T.colors[S.upper_color];
  const noIsland = S.island_len === 0, alcove = S.fridge_at === "alcove";
  const short = (t) => (t.length > 46 ? t.slice(0, 44).replace(/[\s,;:(]+\S*$/, "") + "…" : t);
  groupNow = {
    "Cabinets": short(line.label), "Lower colour": lc.name, "Upper colour": uc.name, "Handles": short(cat.handles[S.handles].label),
    "Refrigerator": short(cat.fridge_at[S.fridge_at].label), "Island": S.island_len ? S.island_len + " x " + S.island_top_d + " in" + (S.prep_sink ? ", prep sink" : "") : "None",
    "Old refrigerator alcove": short(cat.pantry[S.pantry].label), "Microwave": short(cat.microwave_at[S.microwave_at].label),
    "Countertop": short(cat.counter[S.counter].label),
    "Backsplash": S.backsplash === "kiln_wedge" ? "Kiln wedge: " + kilnGlazes(S).map((g) => cat.backsplash.kiln_wedge.glazes[g].name).join(", ")
      : S.backsplash === "vita_mosaic" ? "Vita mosaic: " + cat.backsplash.vita_mosaic.blends[S.splash_vita].name
      : S.backsplash === "element_4in" ? "4 in tile: " + cat.backsplash.element_4in.blends[S.splash_vita].name + ", " + cat.backsplash.element_4in.grouts[splashGrout(S)].name.toLowerCase() + " grout" : short(cat.backsplash[S.backsplash].label),
    "Sink and faucet": short(cat.faucet[S.faucet].label), "Vent hood": short(cat.hood[S.hood].label), "Magnetic knife strip": short(cat.knife_strip[S.knife_strip].label),
    "Upstairs floor": short(cat.floor[S.floor].label), "Who does the work": short(cat.managed_by[S.managed_by].label),
  };
  host.replaceChildren(
    el("div", { class: "cfg-foldbar" },
      el("button", { class: "cfg-link", type: "button", text: "Open all", onclick: () => foldAll(true) }),
      el("button", { class: "cfg-link", type: "button", text: "Close all", onclick: () => foldAll(false) })),
    group("Cabinets", "Each line offers its own colours. Prices are per linear foot of run, as IKEA quotes them.",
      choice("cab_line", catOpts("cab_line"), { sub: (k) => cat.cab_line[k].sheen + (cat.cab_line[k].integrated === true ? " · integrated handle" : cat.cab_line[k].integrated === "ask" ? " · integrated handle to confirm" : " · pulls") }),
      el("p", { class: "cfg-note", text: line.note })),
    group("Lower colour", lc.name + (lc.ral ? " · " + lc.ral : "") + (lc.upcharge ? " · " + lc.upcharge + ", not in the price" : ""), swatches("lower_color", line.lower)),
    group("Upper colour", uc.name + (uc.ral ? " · " + uc.ral : "") + (uc.upcharge ? " · " + uc.upcharge + ", not in the price" : ""), swatches("upper_color", line.upper)),
    group("Handles", S.handles === "begripa" ? "BEGRIPA colour: " + (view.begripa === "mixed" ? "mixed, all five" : view.begripa) : null,
      choice("handles", line.handles.map((h) => [h, cat.handles[h].label])),
      S.handles === "begripa" ? el("div", { class: "cfg-swatches" }, [["mixed", BEGRIPA_MIX_SW], ...Object.entries(BEGRIPA)].map(([n, sw]) => el("button", { class: "cfg-swatch" + (view.begripa === n ? " is-on" : ""), type: "button", title: "BEGRIPA " + (n === "mixed" ? "mixed colours" : n), "aria-label": "BEGRIPA " + (n === "mixed" ? "mixed colours" : n), "aria-pressed": String(view.begripa === n), style: "--sw:" + sw, onclick: () => { view.begripa = n; save(); render(); } }))) : null),
    group("Refrigerator", null, choice("fridge_at", catOpts("fridge_at"))),
    group("Island", "64 in is the contractor's. 40 in deep gives the seats knee room; 48 in of aisle lets two cooks pass.",
      choice("island_len", [[64, "64 in, two seats"], [76, "76 in, three seats"], [0, "No island"]]),
      el("div", { class: "cfg-row" },
        el("div", {}, el("h4", { text: "Top depth" }), choice("island_top_d", [[40, "40 in", noIsland], [36, "36 in", noIsland]], { delta: false })),
        el("div", {}, el("h4", { text: "Aisle to the range" }), choice("island_aisle", [[48, "48 in", noIsland], [42, "42 in", noIsland]], { delta: false }))),
      el("h4", { text: "Island prep sink" }), choice("prep_sink", [[true, "Yes", noIsland], [false, "No"]]),
      el("h4", { text: "Waterfall ends" }), choice("island_waterfall", [["none", cat.island_waterfall.none.label], ["south", cat.island_waterfall.south.label, noIsland], ["both", cat.island_waterfall.both.label, noIsland]])),
    group("Old refrigerator alcove", alcove ? "The refrigerator is still in it." : "No wall comes down: the alcove stays the size of the refrigerator. Assumed 40 in wide and 34 in deep. Measure it.",
      choice("pantry", [["open", cat.pantry.open.label, alcove], ["door", cat.pantry.door.label, alcove], ["cabinets", cat.pantry.cabinets.label, alcove]])),
    group("Microwave", null, choice("microwave_at", [["pantry", cat.microwave_at.pantry.label, alcove], ["island", cat.microwave_at.island.label, noIsland], ["counter", cat.microwave_at.counter.label]])),
    group("Countertop", null, choice("counter", catOpts("counter"), { sub: (k) => "$" + cat.counter[k].usd_sqft + " / sq ft installed" })),
    group("Backsplash", null, choice("backsplash", catOpts("backsplash")),
      S.backsplash === "kiln_wedge" ? kilnPicker() : cat.backsplash[S.backsplash].blends ? vitaPicker() : null),
    group("Sink and faucet", null, choice("sink", catOpts("sink"), { sub: (k) => usd(cat.sink[k].usd) }), choice("faucet", catOpts("faucet"), { sub: (k) => { const f = cat.faucet[k]; return usd(f.usd) + " · " + (f.style === "spring" ? "spring coil" : "gooseneck") + " · " + Math.round(f.h_in) + " in tall"; } }),
      el("p", { class: "cfg-note", text: cat.faucet[S.faucet].note || "" })),
    group("Vent hood", "A wall-mount chimney hood, its flue cover up to the ceiling, in place of the old hood and the short cabinet over it. Each is 30 in and ducted; the install is on the bill as a fixed line.",
      choice("hood", catOpts("hood"), { sub: (k) => { const h = cat.hood[k]; return usd(h.usd) + " · " + ({ pyramid: "pyramid canopy", glass: "glass canopy", slab: "flat canopy" }[h.style] || h.style) + (h.cfm ? " · " + h.cfm + " CFM" : ""); } }),
      el("p", { class: "cfg-note", text: cat.hood[S.hood].note || "" })),
    group("Magnetic knife strip", "Today it hangs by the microwave in the corner. Both new homes are over the counter south of the range, on the range-to-refrigerator leg of the cook's triangle, 47 in up: above both children's shoulders.",
      choice("knife_strip", [["backsplash", cat.knife_strip.backsplash.label], ["fridge_panel", cat.knife_strip.fridge_panel.label, alcove], ["none", cat.knife_strip.none.label]])),
    group("Upstairs floor", T.money.floor_area.toLocaleString() + " sq ft of floor, " + T.money.floor_order.toLocaleString() + " sq ft ordered with waste.",
      choice("floor", catOpts("floor"), { sub: (k) => { const f = cat.floor[k]; return "$" + f.usd_sqft.toFixed(2) + " / sq ft · " + (f.kind && f.kind !== "lvp" ? FLOOR_KIND[f.kind].toLowerCase() + " · " : "") + (f.wear == null ? "wear layer not read" : (f.wear_v === "estimate" ? "~" : "") + f.wear + " mil") + " · " + f.plank[0] + " x " + f.plank[1] + " in" + (f.lay === "herringbone" ? " herringbone" : "") + " · " + f.vendor.split(",")[0]; } }),
      cat.floor[S.floor].note ? el("p", { class: "cfg-note", text: cat.floor[S.floor].note }) : null),
    group("Who does the work", null,
      el("h4", { text: "Cabinet assembly" }), choice("cab_install", catOpts("cab_install")),
      el("h4", { text: "Old bamboo floor" }), choice("floor_removal", catOpts("floor_removal")),
      el("h4", { text: "Running the job" }), choice("managed_by", catOpts("managed_by")),
      cat.managed_by[S.managed_by].note ? el("p", { class: "cfg-note", text: cat.managed_by[S.managed_by].note }) : null),
  );
  for (const b of host.querySelectorAll(".cfg-choice")) {
    const f = T.catalog.floor, lab = b.querySelector(".cfg-choice-label").lastChild.textContent;
    const hit = Object.values(f).find((o) => o.label === lab) || Object.values(T.catalog.counter).find((o) => o.label === lab);
    if (hit) b.style.setProperty("--chip", hit.hex), b.classList.add("has-chip");
  }
}

function renderSummary() {
  const b = bill(S), c = checks(S), budget = T.money.budget, over = b.total > budget, rec = isRecorded(S);
  const fails = c.rows.filter((r) => !r.ok);
  const pct = Math.min(100, (b.total / budget) * 100);
  $("#cfg-budget").replaceChildren(
    el("div", { class: "cfg-total" + (over ? " is-over" : "") },
      el("span", { class: "cfg-total-num", text: usd(b.total) }),
      el("span", { class: "cfg-total-of", text: " of " + usd(budget) + (over ? " · " + usd(b.total - budget) + " over" : " · " + usd(budget - b.total) + " to spare") })),
    el("div", { class: "cfg-bar", role: "img", "aria-label": "Share of the budget used" },
      el("span", { class: "cfg-bar-k", style: "width:" + (b.kitchen / b.sub) * pct + "%", title: "Kitchen " + usd(b.kitchen) }),
      el("span", { class: "cfg-bar-f", style: "width:" + (b.floors / b.sub) * pct + "%", title: "Floors " + usd(b.floors) }),
      b.quote ? el("span", { class: "cfg-bar-q", style: "width:" + (b.quote / b.sub) * pct + "%", title: "Contractor's quote " + usd(b.quote) }) : null),
    el("p", { class: "cfg-split", text: (b.quote ? "Quote " + usd(b.quote) + " · kitchen outside it " + usd(b.kitchen) + " · floors outside it " + usd(b.floors) : "Kitchen " + usd(b.kitchen) + " · floors " + usd(b.floors)) + " · contingency " + usd(b.cont) + " · tax " + usd(b.tax) + (b.markup ? " · contractor " + usd(b.markup) : "") }));
  const lenses = [...new Set(c.rows.map((r) => r.lens))];
  $("#cfg-chips").replaceChildren(...lenses.map((l) => {
    const rows = c.rows.filter((r) => r.lens === l), bad = rows.filter((r) => !r.ok).length;
    return el("a", { class: "cfg-chip " + (bad ? "bad" : "ok"), href: "marketing/#cfg-checks" }, el("span", { "aria-hidden": "true", text: bad ? "✕ " : "✓ " }), l);
  }));
  $("#cfg-state").replaceChildren(rec
    ? el("p", { class: "cfg-state rec" }, el("strong", { text: "This is the recorded design. " }), "nopekit's gates have run on it; their verdict is ", el("a", { href: "engineering/", text: "on the engineering page" }), ".")
    : el("p", { class: "cfg-state" }, el("strong", { text: "What-if. " }), "You have left the recorded design. The answers below come from the same model, but no gate has run on this combination. ",
      el("button", { class: "cfg-link", type: "button", onclick: () => { S = normalise(recorded()); save(); render(); }, text: "Back to the recorded design" })));
  $("#cfg-checks-body").replaceChildren(
    ...lenses.map((l) => el("div", { class: "cfg-lens" }, el("h4", { text: l }),
      el("ul", {}, c.rows.filter((r) => r.lens === l).map((r) => el("li", { class: r.ok ? "ok" : "bad" },
        el("span", { class: "cfg-mark", "aria-hidden": "true", text: r.ok ? "✓" : "✕" }),
        el("span", { class: "cfg-st" }, r.statement, " ", el("a", { class: "cfg-id", href: "engineering/#claim=" + r.id, text: r.id })),
        el("span", { class: "cfg-val", text: r.value })))))),
    c.notes.length ? el("div", { class: "cfg-lens cfg-notes" }, el("h4", { text: "Not settled by any drawing" }), el("ul", {}, c.notes.map((n) => el("li", { text: n })))) : null);
  $("#cfg-checks-head").textContent = fails.length ? fails.length + " of " + c.rows.length + " answers fail" : "All " + c.rows.length + " answers pass";
  const rows = b.lines.map((l) => el("tr", {},
    el("td", {}, l.url ? el("a", { href: l.url, target: "_blank", rel: "noopener", text: l.label }) : l.label, el("span", { class: "cfg-vendor", text: l.vendor || "" })),
    el("td", { class: "num", text: l.qty != null ? (Math.round(l.qty * 10) / 10).toLocaleString() + " " + l.unit + " × $" + l.price.toLocaleString() : "" }),
    el("td", {}, el("span", { class: "cfg-basis " + l.basis, text: BASIS[l.basis] || l.basis })),
    el("td", { class: "num", text: usd(l.ext) })));
  const tot = (label, n, cls) => el("tr", { class: cls || "sum" }, el("td", { colspan: "3", text: label }), el("td", { class: "num", text: usd(n) }));
  $("#cfg-bill-body").replaceChildren(el("table", { class: "cfg-table" },
    el("thead", {}, el("tr", {}, el("th", { text: "Line" }), el("th", { class: "num", text: "Quantity" }), el("th", { text: "Price is" }), el("th", { class: "num", text: "USD" }))),
    el("tbody", {}, rows, tot("Subtotal", b.sub),
      b.markup ? tot("General contractor, " + Math.round(T.catalog.managed_by[S.managed_by].markup * 100) + "%", b.markup) : null,
      tot("Contingency, " + Math.round(T.money.contingency * 100) + "%", b.cont), tot("Edmonds sales tax, " + (T.money.tax * 100).toFixed(1) + "%, on labour and materials", b.tax),
      tot("Permits", b.permits), tot("Total", b.total, "sum grand"))));
  $("#cfg").dataset.total = b.total.toFixed(2);
}

// Where everything goes, as a list: each place, each drawer or shelf in it, and the things there.
function renderStow() {
  const host = $("#cfg-stow-body"); if (!host) return;
  const ST = T.stows[layoutOf(S).stow], places = new Map();
  for (const pi of ST.items) {
    const [ti, bi] = T.puts[pi], bay = T.bays[bi], th = T.things[ti];
    if (!places.has(bay.place)) places.set(bay.place, new Map());
    const rows = places.get(bay.place); if (!rows.has(bi)) rows.set(bi, { bay, things: new Map() });
    const things = rows.get(bi).things, t = things.get(th.label) || { n: 0, th }; t.n++; things.set(th.label, t);
  }
  const thing = ([label, { n, th }]) => el("span", { class: "cfg-thing" + (th.unsure ? " is-unsure" : ""), title: th.note || null, text: label + (n > 1 ? " ×" + n : "") + (th.unsure ? "*" : "") });
  const blocks = [...places.entries()].sort((a, b) => a[0].localeCompare(b[0])).map(([place, rows]) => el("div", { class: "cfg-place" }, el("h4", { text: place }),
    el("ul", {}, [...rows.values()].sort((a, b) => b.bay.z - a.bay.z).map(({ bay, things }) => el("li", {}, el("span", { class: "cfg-where", text: bay.words }), el("span", { class: "cfg-things" }, [...things.entries()].map(thing)))))));
  const left = ST.unplaced.map((i) => T.things[i].label);
  host.replaceChildren(...[
    left.length ? el("p", { class: "cfg-stow-left", text: "No place in this layout for: " + [...new Set(left)].join("; ") + "." }) : null,
    el("div", { class: "cfg-places" }, blocks),
    el("p", { class: "cfg-hint", text: "* A thing that could not be identified for certain, or that the photographs do not show: point at it for the note. Counts are what could be counted in thirteen photographs; sizes are typical ones, not measured (claim A7)." })].filter(Boolean));
  $("#cfg-stow-head").textContent = T.things.length + " things in " + places.size + " places" + (left.length ? " · " + left.length + " with no place" : "");
}

function renderView() {
  const seg = (name, opts, cur, on) => el("div", { class: "cfg-seg", role: "group", "aria-label": name }, opts.map(([v, l]) => el("button", { type: "button", class: cur === v ? "is-on" : "", "aria-pressed": String(cur === v), onclick: () => on(v), text: l })));
  $("#cfg-viewbar").replaceChildren(
    seg("Camera", Object.entries(CAMS).map(([k, c]) => [k, c.label]), view.cam, (v) => { setCamera(v); renderView(); }),
    seg("People", [["none", "Empty"], ["weeknight", "Weeknight"], ["holiday", "Holiday"]], view.people, (v) => { view.people = v; save(); render(); }),
    seg("Overlays", [["flow", (view.flow ? "✓ " : "") + "Cook's triangle"], ["doors", (view.doors ? "✓ " : "") + "Doors open"], ["furniture", (view.furniture ? "✓ " : "") + "Furniture"], ["clutter", (view.clutter ? "✓ " : "") + "Everyday clutter"], ["labels", (view.labels ? "✓ " : "") + "Cabinet labels"]], null, (v) => { view[v] = !view[v]; save(); render(); }),
    el("label", { class: "cfg-explode" }, el("span", { text: "Exploded view" }),
      el("input", { type: "range", id: "cfg-explode", min: "0", max: "100", step: "1", value: String(Math.round(view.explode * 100)), "aria-label": "Exploded view: open the cabinets and bring out what is in them",
        oninput: (e) => { view.explode = e.target.value / 100; applyExplode(view.explode); } }),
      el("span", { class: "cfg-explode-hint", text: "opens every cabinet; point at a thing to name it" })));
}
function render() { renderControls(); renderSummary(); renderStow(); renderView(); rebuild(); }

function summaryText() {
  const b = bill(S), cat = T.catalog, c = checks(S);
  return ["Edmonds kitchen: my configuration", "Total " + usd(b.total) + " of " + usd(T.money.budget),
    "Cabinets: " + cat.cab_line[S.cab_line].label, "Lower: " + T.colors[S.lower_color].name + " " + (T.colors[S.lower_color].ral || ""), "Upper: " + T.colors[S.upper_color].name + " " + (T.colors[S.upper_color].ral || ""),
    "Handles: " + cat.handles[S.handles].label + (S.handles === "begripa" ? " (" + (view.begripa === "mixed" ? "mixed colours" : view.begripa) + ")" : ""), "Refrigerator: " + cat.fridge_at[S.fridge_at].label,
    "Island: " + (S.island_len ? S.island_len + " x " + S.island_top_d + " in, " + S.island_aisle + " in aisle, prep sink " + (S.prep_sink ? "yes" : "no") + ", waterfall: " + cat.island_waterfall[S.island_waterfall].label.toLowerCase() : "none"),
    "Alcove: " + cat.pantry[S.pantry].label, "Microwave: " + cat.microwave_at[S.microwave_at].label,
    "Counter: " + cat.counter[S.counter].label, "Backsplash: " + splashLabel(S), "Sink: " + cat.sink[S.sink].label, "Faucet: " + cat.faucet[S.faucet].label, "Hood: " + cat.hood[S.hood].label, "Knife strip: " + cat.knife_strip[S.knife_strip].label,
    "Floor: " + cat.floor[S.floor].label, "Cabinet assembly: " + cat.cab_install[S.cab_install].label, "Old floor: " + cat.floor_removal[S.floor_removal].label, "Managed by: " + cat.managed_by[S.managed_by].label,
    "Failing answers: " + (c.rows.filter((r) => !r.ok).map((r) => r.id).join(", ") || "none"), "", "model fields: " + JSON.stringify(S)].join("\n");
}

async function main() {
  const host = $("#cfg");
  if (!host) return;
  try {
    T = await (await fetch("assets/twin.json", { cache: "no-store" })).json();
  } catch (e) {
    $("#cfg-stage").textContent = "The configurator's data (assets/twin.json) is missing. Run: nopekit site build"; return;
  }
  S = recorded();
  try { const saved = JSON.parse(localStorage.getItem(STORE) || "null"); if (saved && saved.S && T.layouts[keyOf(saved.S)] && T.catalog.cab_line[saved.S.cab_line]) { S = { ...S, ...saved.S }; view = { ...view, ...saved.view }; } } catch (e) { /* ignore */ }
  S = normalise(S); view.explode = 0;
  const camHash = (location.hash.match(/cam=([a-z]+)/) || [])[1];      // marketing/#cam=sink opens on that camera
  if (camHash && CAMS[camHash]) view.cam = camHash;
  try { initScene($("#cfg-stage")); } catch (e) { $("#cfg-stage").textContent = "This browser could not start WebGL, so the room is not drawn. The options, the bill and the answers below still work."; G.scene = null; }
  $("#cfg-reset").addEventListener("click", () => { S = normalise(recorded()); save(); render(); });
  const fullBtn = $("#cfg-full"), fullBox = $("#cfg-view");
  if (fullBtn && fullBox && document.fullscreenEnabled && fullBox.requestFullscreen) {
    fullBtn.hidden = false;
    fullBtn.addEventListener("click", () => { if (document.fullscreenElement) document.exitFullscreen(); else fullBox.requestFullscreen().catch(() => {}); });
    document.addEventListener("fullscreenchange", () => {
      const on = document.fullscreenElement === fullBox;
      fullBtn.setAttribute("aria-pressed", String(on)); fullBtn.textContent = on ? "Exit full screen" : "Full screen";
    });
  }
  $("#cfg-copy").addEventListener("click", async (e) => { try { await navigator.clipboard.writeText(summaryText()); e.target.textContent = "Copied"; } catch (err) { prompt("Copy your configuration:", summaryText()); } setTimeout(() => (e.target.textContent = "Copy my configuration"), 1600); });
  render();
  window.__cfg = { get total() { return bill(S).total; }, recordedTotal: T.recorded_total, set, get S() { return S; }, setCamera, lookFrom: (pos, look, fov = 50) => { G.cam.position.copy(M(...pos)); G.ctl.target.copy(M(...look)); G.cam.fov = fov; G.cam.updateProjectionMatrix(); G.ctl.update(); G.dirty = true; }, checks: () => checks(S), labels: (on) => { view.labels = !!on; save(); render(); }, explode: (t) => { view.explode = t; applyExplode(t); const el2 = $("#cfg-explode"); if (el2) el2.value = String(Math.round(t * 100)); } };
}
main();
