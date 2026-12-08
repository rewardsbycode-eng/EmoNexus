/* EmoNexus for VS Code. Apache-2.0. A product of MathSphere Nexus.
 * We are not Visual Studio Code. We are who we are. */
"use strict";
const vscode = require("vscode");
const lib = require("./lib");

let loaded = null;
let deco = null;

function lang() {
  return vscode.workspace.getConfiguration("emonexus").get("labelLanguage") || vscode.env.language || "en";
}

function load() {
  loaded = null;
  for (const f of vscode.workspace.workspaceFolders || []) {
    const p = lib.findRegistry(f.uri.fsPath);
    if (p) {
      try { loaded = lib.loadRegistry(p); } catch (e) { vscode.window.showErrorMessage("EmoNexus: " + e.message); }
      break;
    }
  }
  return loaded;
}

function decorate(editor) {
  if (!editor || !deco) return;
  if (!loaded || !vscode.workspace.getConfiguration("emonexus").get("showInlineLabels")) {
    editor.setDecorations(deco, []);
    return;
  }
  const doc = editor.document, text = doc.getText(), opts = [];
  for (const hit of lib.findEmoglyphs(text, loaded)) {
    if (!hit.entry) continue;
    const pos = doc.positionAt(hit.index);
    opts.push({ range: new vscode.Range(pos, pos.translate(0, 1)),
                renderOptions: { after: { contentText: "[" + lib.label(hit.entry, lang()).name + "]" } } });
  }
  editor.setDecorations(deco, opts);
}

function activate(context) {
  load();
  // Activation mark (House Naming Law, section 1).
  const bar = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 0);
  bar.text = "EmoNexus";
  bar.tooltip = lib.ACTIVATION_MARK + (loaded ? " — registry " + loaded.reg.name : " — no .emonexus registry in this workspace");
  bar.command = "emonexus.insert";
  bar.show();
  vscode.window.setStatusBarMessage(lib.ACTIVATION_MARK, 5000);

  deco = vscode.window.createTextEditorDecorationType({
    after: { color: new vscode.ThemeColor("editorCodeLens.foreground"), margin: "0 0 0 2px", fontStyle: "italic" },
  });

  context.subscriptions.push(bar, deco,
    vscode.commands.registerCommand("emonexus.reload", () => {
      load();
      vscode.window.showInformationMessage(loaded ? "EmoNexus: " + loaded.reg.entries.length + " emoglyphs loaded. " + lib.ACTIVATION_MARK
                                                  : "EmoNexus: no .emonexus/registry.json in this workspace (run `emonexus init`).");
      decorate(vscode.window.activeTextEditor);
    }),
    vscode.commands.registerCommand("emonexus.insert", async () => {
      if (!loaded && !load()) return vscode.window.showWarningMessage("EmoNexus: no .emonexus/registry.json in this workspace.");
      const pick = await vscode.window.showQuickPick(lib.pickItems(loaded, lang()), { placeHolder: "Insert an emoglyph" });
      const ed = vscode.window.activeTextEditor;
      if (pick && ed) await ed.edit(b => ed.selections.forEach(s => b.replace(s, pick.char)));
    }),
    vscode.commands.registerCommand("emonexus.copyAsLabels", async () => {
      const ed = vscode.window.activeTextEditor;
      if (!ed) return;
      const text = ed.selections.map(s => ed.document.getText(s)).join("\n");
      await vscode.env.clipboard.writeText(lib.toLabelText(text, loaded, lang()));
      vscode.window.showInformationMessage("EmoNexus: copied as label text.");
    }),
    vscode.languages.registerHoverProvider({ scheme: "*" }, {
      provideHover(doc, pos) {
        if (!loaded) return;
        const ch = doc.getText(new vscode.Range(pos, pos.translate(0, 1)));
        const e = loaded.byChar.get(ch);
        if (!e) return;
        const md = new vscode.MarkdownString(lib.hoverMarkdown(e, loaded, lang()));
        md.supportHtml = false;
        return new vscode.Hover(md);
      },
    }),
    vscode.window.onDidChangeActiveTextEditor(decorate),
    vscode.workspace.onDidChangeTextDocument(ev => {
      const ed = vscode.window.activeTextEditor;
      if (ed && ev.document === ed.document) decorate(ed);
    }),
    vscode.workspace.onDidChangeConfiguration(ev => { if (ev.affectsConfiguration("emonexus")) decorate(vscode.window.activeTextEditor); }),
  );
  const watcher = vscode.workspace.createFileSystemWatcher("**/.emonexus/registry.json");
  watcher.onDidChange(() => { load(); decorate(vscode.window.activeTextEditor); });
  watcher.onDidCreate(() => { load(); decorate(vscode.window.activeTextEditor); });
  context.subscriptions.push(watcher);
  decorate(vscode.window.activeTextEditor);
}

function deactivate() {}

module.exports = { activate, deactivate };
