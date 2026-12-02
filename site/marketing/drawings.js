// The cabinet schedule under the Pius drawings (marketing/index.html, #drawings).
// tools/drawings.py writes marketing/drawings/schedule.json from the model; this
// only lays it out as a table.
const FR = ["", "⅛", "¼", "⅜", "½", "⅝", "¾", "⅞"];
function frac(v) {
  const e = Math.round(v * 8), whole = Math.floor(e / 8), g = FR[e % 8];
  return (whole || !g ? String(whole) : "") + g;
}

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function table(head, rows) {
  const wrap = el("div", "dw-table-wrap");
  const t = el("table", "dw-table");
  const tr = el("tr");
  head.forEach((h) => tr.appendChild(el("th", "", h)));
  t.appendChild(el("thead")).appendChild(tr);
  const tb = el("tbody");
  rows.forEach((r) => {
    const row = el("tr");
    r.forEach(([text, cls]) => row.appendChild(el("td", cls || "", text)));
    tb.appendChild(row);
  });
  t.appendChild(tb);
  wrap.appendChild(t);
  return wrap;
}

async function main() {
  const box = document.getElementById("dw-schedule");
  if (!box) return;
  let s;
  try {
    const r = await fetch("marketing/drawings/schedule.json", { cache: "no-cache" });
    s = await r.json();
  } catch (err) {
    box.textContent = "The schedule did not load. It is in marketing/drawings/schedule.json.";
    return;
  }
  box.replaceChildren();
  box.appendChild(el("p", "dw-sub", `${s.count} cabinets in ${s.cabinets.length} codes. Sizes as the Pius guide lists them: width × depth × height, inches.`));
  box.appendChild(table(["Code", "Qty", "W × D × H", "Pius includes", "Where", "Note"],
    s.cabinets.map((c) => [
      [c.code, "dw-code"], [String(c.qty), "dw-num"], [`${frac(c.w)} × ${frac(c.d)} × ${frac(c.h)}`, "dw-num"],
      [c.includes], [c.where.join(", ")], [c.note, "dw-note"],
    ])));
  if (s.other && s.other.length) {
    box.appendChild(el("h3", "", "Fillers, panels and shelves"));
    box.appendChild(table(["Item", "Where", "Size", "Note"],
      s.other.map((o) => [[o.item], [o.where], [o.size, "dw-num"], [o.note, "dw-note"]])));
  }
}

main();
