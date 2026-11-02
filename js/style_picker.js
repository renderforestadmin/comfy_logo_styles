// Logo Styles: clickable style picker for the "Logo Styles Instruction" node.
// Click a style to switch it on or off, click a family title to switch the whole family.
// The choice is written into the node's "selected_styles" field, and "pick" switches to
// "selected" automatically (back to "random N" when nothing is on).
import { app } from "../../scripts/app.js";

const NODE_CLASS = "LogoStylesInstruction";

const key = (s) =>
  String(s || "").toLowerCase().replace(/&/g, "and").replace(/[^a-z0-9]+/g, "");

// Same rules as the Python side: "# Family" starts a family, "# Name | ..." is switched off,
// "[text]" after a name marks a style that needs lettering.
export function parseDirections(text) {
  const families = [];
  let current = null;
  for (const raw of String(text || "").split("\n")) {
    const line = raw.trim();
    if (!line) continue;
    if (line.startsWith("#")) {
      if (!line.includes("|")) {
        current = { name: line.replace(/^#+/, "").trim() || "Styles", styles: [] };
        families.push(current);
      }
      continue;
    }
    if (!line.includes("|")) continue;
    let name = line.split("|")[0];
    const needsText = /\[text\]/i.test(name);
    name = name.replace(/\s*\[text\]\s*/gi, " ").trim();
    if (!name) continue;
    if (!current) {
      current = { name: "Styles", styles: [] };
      families.push(current);
    }
    current.styles.push({ name, needsText });
  }
  return families.filter((f) => f.styles.length);
}

export function activeNames(families, selectedText) {
  const sel = new Set(String(selectedText || "").split(/[,;\n]+/).map(key).filter(Boolean));
  const out = [];
  for (const f of families) {
    const famOn = sel.has(key(f.name));
    for (const s of f.styles) if (famOn || sel.has(key(s.name))) out.push(s.name);
  }
  return out;
}

const CSS = `
.lsp-root{display:flex;flex-direction:column;gap:6px;height:100%;box-sizing:border-box;
  font:12px/1.3 system-ui,sans-serif;color:var(--input-text,#ddd)}
.lsp-head{display:flex;gap:6px;align-items:center}
.lsp-head input{flex:1;min-width:60px;background:var(--comfy-input-bg,#222);color:inherit;
  border:1px solid var(--border-color,#444);border-radius:6px;padding:3px 7px}
.lsp-head button{background:var(--comfy-input-bg,#222);color:inherit;cursor:pointer;
  border:1px solid var(--border-color,#444);border-radius:6px;padding:3px 9px}
.lsp-count{white-space:nowrap;opacity:.9;font-weight:600}
.lsp-list{flex:1;min-height:0;overflow-y:auto;border:1px solid var(--border-color,#444);
  border-radius:6px;padding:4px 8px 8px;background:rgba(0,0,0,.18)}
.lsp-fam{margin-top:6px}
.lsp-famhead{cursor:pointer;font-weight:600;margin:4px 0;opacity:.85;user-select:none}
.lsp-famhead:hover{opacity:1}
.lsp-chips{display:flex;flex-wrap:wrap;gap:4px}
.lsp-chip{cursor:pointer;border:1px solid var(--border-color,#555);border-radius:999px;
  padding:2px 9px;background:transparent;color:inherit;font-size:11px;user-select:none}
.lsp-chip:hover{border-color:#8a8a8a}
.lsp-chip.on{background:#2f7d4f;border-color:#46b273;color:#fff}
.lsp-chip .t{opacity:.6;margin-left:4px;font-size:10px}
`;

function injectCss() {
  if (document.getElementById("lsp-style")) return;
  const el = document.createElement("style");
  el.id = "lsp-style";
  el.textContent = CSS;
  document.head.appendChild(el);
}

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

function addPicker(node) {
  const wDir = node.widgets?.find((w) => w.name === "directions");
  const wSel = node.widgets?.find((w) => w.name === "selected_styles");
  const wPick = node.widgets?.find((w) => w.name === "pick");
  if (!wDir || !wSel || typeof node.addDOMWidget !== "function") return;
  injectCss();

  const root = el("div", "lsp-root");
  const head = el("div", "lsp-head");
  const count = el("span", "lsp-count");
  const search = el("input");
  search.placeholder = "search styles…";
  const bAll = el("button", null, "All");
  const bNone = el("button", null, "None");
  head.append(count, search, bAll, bNone);
  const list = el("div", "lsp-list");
  root.append(head, list);

  const widget = node.addDOMWidget("style_picker", "custom", root, {
    hideOnZoom: false,
    serialize: false,
    getValue: () => "",
    setValue: () => {},
  });
  widget.serialize = false;
  if (widget.options) widget.options.serialize = false;
  widget.computeLayoutSize = () => ({ minHeight: 300, minWidth: 420 });

  // keep wheel scrolling inside the list instead of zooming the canvas
  list.addEventListener("wheel", (e) => {
    if (list.scrollHeight > list.clientHeight) e.stopPropagation();
  });

  let families = [];
  let lastDir = null;
  let lastSel = null;
  let filter = "";

  const write = (names) => {
    wSel.value = names.join(", ");
    wSel.callback?.(wSel.value);
    if (wPick) {
      const want = names.length ? "selected" : wPick.value === "selected" ? "random N" : wPick.value;
      if (wPick.value !== want) {
        wPick.value = want;
        wPick.callback?.(want);
      }
    }
    node.setDirtyCanvas?.(true, true);
    render(true);
  };

  const toggleStyle = (name) => {
    const on = new Set(activeNames(families, wSel.value));
    on.has(name) ? on.delete(name) : on.add(name);
    write(families.flatMap((f) => f.styles.map((s) => s.name)).filter((n) => on.has(n)));
  };

  const toggleFamily = (fam) => {
    const on = new Set(activeNames(families, wSel.value));
    const allOn = fam.styles.every((s) => on.has(s.name));
    for (const s of fam.styles) allOn ? on.delete(s.name) : on.add(s.name);
    write(families.flatMap((f) => f.styles.map((s) => s.name)).filter((n) => on.has(n)));
  };

  function render(force) {
    const dir = String(wDir.value || "");
    const selText = String(wSel.value || "");
    if (!force && dir === lastDir && selText === lastSel) return;
    if (dir !== lastDir) families = parseDirections(dir);
    lastDir = dir;
    lastSel = selText;

    const on = new Set(activeNames(families, selText));
    const total = families.reduce((a, f) => a + f.styles.length, 0);
    count.textContent = on.size ? `${on.size} / ${total} on` : `all ${total} (random)`;

    const q = filter.trim().toLowerCase();
    const scroll = list.scrollTop;
    list.replaceChildren();
    for (const f of families) {
      const shown = f.styles.filter(
        (s) => !q || s.name.toLowerCase().includes(q) || f.name.toLowerCase().includes(q)
      );
      if (!shown.length) continue;
      const famOn = f.styles.filter((s) => on.has(s.name)).length;
      const box = el("div", "lsp-fam");
      const fh = el("div", "lsp-famhead", `${f.name}  ${famOn ? `(${famOn}/${f.styles.length})` : ""}`);
      fh.title = "Click to switch the whole family on or off";
      fh.addEventListener("click", () => toggleFamily(f));
      const chips = el("div", "lsp-chips");
      for (const s of shown) {
        const c = el("span", "lsp-chip" + (on.has(s.name) ? " on" : ""), s.name);
        if (s.needsText) {
          c.appendChild(el("span", "t", "T"));
          c.title = "Needs text in quotation marks";
        }
        c.addEventListener("click", () => toggleStyle(s.name));
        chips.appendChild(c);
      }
      box.append(fh, chips);
      list.appendChild(box);
    }
    list.scrollTop = scroll;
  }

  search.addEventListener("input", () => {
    filter = search.value;
    render(true);
  });
  bAll.addEventListener("click", () => write(families.flatMap((f) => f.styles.map((s) => s.name))));
  bNone.addEventListener("click", () => write([]));

  // follow edits of the directions list or of the selected_styles field
  const timer = setInterval(() => render(false), 700);
  const onRemoved = node.onRemoved;
  node.onRemoved = function () {
    clearInterval(timer);
    return onRemoved?.apply(this, arguments);
  };

  render(true);
  requestAnimationFrame(() => {
    const min = node.computeSize?.();
    if (min && (node.size[0] < min[0] || node.size[1] < min[1])) {
      node.setSize([Math.max(node.size[0], min[0]), Math.max(node.size[1], min[1])]);
      node.setDirtyCanvas?.(true, true);
    }
  });
}

app.registerExtension({
  name: "logo_styles.style_picker",
  nodeCreated(node) {
    if (node.comfyClass === NODE_CLASS || node.constructor?.comfyClass === NODE_CLASS) {
      addPicker(node);
    }
  },
});
