/* Run: node plugins/vscode/test/lib.test.js <project-with-.emonexus> */
"use strict";
const assert = require("assert");
const path = require("path");
const lib = require("../lib");

const root = process.argv[2];
const regFile = lib.findRegistry(path.join(root, "some", "deeper", "folder"));
assert.ok(regFile, "registry found by walking up");
const L = lib.loadRegistry(regFile);
const e1 = L.reg.entries[0];
const text = "Open " + e1.char + " now ";
const hits = lib.findEmoglyphs(text, L);
assert.strictEqual(hits.length, 2);
assert.strictEqual(hits[0].entry.address, e1.address);
assert.strictEqual(hits[1].entry, null);
assert.strictEqual(lib.toLabelText(text, L, "es"), "Open [" + e1.labels.es.name + "] now ");
assert.strictEqual(lib.label(e1, "es-MX").name, e1.labels.es.name, "base language falls back");
assert.strictEqual(lib.label(e1, "fr").name, e1.labels.en.name, "unknown language falls back to en");
const md = lib.hoverMarkdown(e1, L, "en");
assert.ok(md.includes(e1.address) && md.includes(lib.ACTIVATION_MARK));
assert.ok(lib.pickItems(L, "en").some(i => i.char === e1.char));
console.log("vscode lib: all checks passed");
