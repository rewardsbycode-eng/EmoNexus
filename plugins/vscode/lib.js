/* EmoNexus for VS Code — pure logic, no editor API (tested with plain Node).
 * Apache-2.0. A product of MathSphere Nexus. */
"use strict";
const fs = require("fs");
const path = require("path");

const ACTIVATION_MARK = "A product of MathSphere Nexus";

function findRegistry(startDir) {
  let d = path.resolve(startDir);
  for (;;) {
    const p = path.join(d, ".emonexus", "registry.json");
    if (fs.existsSync(p)) return p;
    const up = path.dirname(d);
    if (up === d) return null;
    d = up;
  }
}

function loadRegistry(file) {
  const reg = JSON.parse(fs.readFileSync(file, "utf8"));
  if (!reg.identity || !Array.isArray(reg.entries)) throw new Error("REGISTRY_INVALID: " + file);
  const byChar = new Map();
  for (const e of reg.entries) byChar.set(e.char, e);
  return { file, dir: path.dirname(file), reg, byChar };
}

function label(entry, lang) {
  const L = entry.labels || {};
  const base = (lang || "").split("-")[0];
  return L[lang] || L[base] || L.en || Object.values(L)[0] || { name: entry.name, meaning: entry.meaning };
}

function isPua(cp) { return cp >= 0xe000 && cp <= 0xf8ff; }

/* Every emoglyph occurrence in text: [{index, char, entry|null}] (index in UTF-16 units). */
function findEmoglyphs(text, loaded) {
  const out = [];
  for (let i = 0; i < text.length; i++) {
    const cp = text.charCodeAt(i);
    if (isPua(cp)) out.push({ index: i, char: text[i], entry: loaded ? loaded.byChar.get(text[i]) || null : null });
  }
  return out;
}

/* The label road: each known emoglyph becomes [its label]; unknown ones are kept. */
function toLabelText(text, loaded, lang) {
  let s = "";
  for (const ch of text) {
    const e = loaded && loaded.byChar.get(ch);
    s += e ? "[" + label(e, lang).name + "]" : ch;
  }
  return s;
}

function hoverMarkdown(entry, loaded, lang) {
  const lb = label(entry, lang);
  const recipe = (entry.recipe || []).map(i => i.char + " " + i.code_point + " " + i.unicode_name).join(" + ");
  const lines = [
    "**" + lb.name + "** — " + entry.address,
    "",
    lb.meaning,
    "",
    "Recipe: " + recipe,
    "",
    "Rung " + entry.rung + " · " + entry.status + " · registry " + String(loaded.reg.identity).slice(0, 12) + "…",
  ];
  const img = entry.images && entry.images["64.png"];
  if (img) lines.push("", "![" + lb.name + "](" + encodeURI("file://" + path.join(loaded.dir, img.file)) + ")");
  lines.push("", "_" + ACTIVATION_MARK + "_");
  return lines.join("\n");
}

function pickItems(loaded, lang) {
  return loaded.reg.entries.filter(e => e.artwork).map(e => {
    const lb = label(e, lang);
    return { label: lb.name, description: e.address + " · rung " + e.rung, detail: lb.meaning, char: e.char };
  });
}

module.exports = { ACTIVATION_MARK, findRegistry, loadRegistry, label, findEmoglyphs, toLabelText, hoverMarkdown, pickItems };
