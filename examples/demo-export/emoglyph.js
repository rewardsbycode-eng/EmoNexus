/* EmoNexus — <emo-glyph>: the Display Rule as a drop-in web component.
 * Apache-2.0. No dependencies.
 *
 *   <emo-glyph address="U+E001" src="emoglyph0001-64.png" label="Settings Mark"></emo-glyph>
 *
 * Rule: the house font first; where the font is absent, the image stands in;
 * where neither is available, the label travels as text. The chosen mode is
 * written to the element's data-mode attribute ("font" | "image" | "label").
 *
 * Attributes: address (required, U+E000–U+F8FF), src (image fallback),
 * label (name in the reader's language), font-family (default
 * "EmoNexus House Font"), size (CSS length, default 1em).
 */
(function () {
  if (customElements.get("emo-glyph")) return;
  function cpOf(address) {
    var t = String(address || "").trim().toUpperCase().replace(/^U\+|^0X/, "");
    var cp = parseInt(t, 16);
    return isFinite(cp) && cp >= 0xe000 && cp <= 0xf8ff ? cp : null;
  }
  class EmoGlyph extends HTMLElement {
    static get observedAttributes() { return ["address", "src", "label", "font-family", "size"]; }
    constructor() { super(); this.attachShadow({ mode: "open" }); this._n = 0; }
    connectedCallback() { this._render(); }
    attributeChangedCallback() { if (this.isConnected) this._render(); }
    async _render() {
      var n = ++this._n;
      var cp = cpOf(this.getAttribute("address"));
      var family = this.getAttribute("font-family") || "EmoNexus House Font";
      var size = this.getAttribute("size") || "1em";
      var label = this.getAttribute("label") || "";
      var src = this.getAttribute("src");
      var root = this.shadowRoot;
      var style = "<style>:host{display:inline-block;line-height:1;vertical-align:-0.12em}" +
        "img,span{display:inline-block;width:" + size + ";height:" + size + "}" +
        "span.g{font-size:" + size + ";line-height:1;width:auto}" +
        "span.l{width:auto;height:auto;font:inherit}</style>";
      if (cp === null) {
        root.innerHTML = style + '<span class="l">[' + esc(label || "?") + "]</span>";
        this.dataset.mode = "label"; this.dataset.refused = "ADDRESS_OUT_OF_RANGE"; return;
      }
      var ch = String.fromCodePoint(cp);
      var hasFont = false;
      try {
        var faces = await document.fonts.load("16px " + JSON.stringify(family), ch);
        hasFont = faces.length > 0;
      } catch (e) { hasFont = false; }
      if (n !== this._n) return;
      this.setAttribute("role", "img");
      this.setAttribute("aria-label", label || ("U+" + cp.toString(16).toUpperCase()));
      if (hasFont) {
        root.innerHTML = style + '<span class="g" style="font-family:' + esc(JSON.stringify(family)) + '">' + ch + "</span>";
        this.dataset.mode = "font";
      } else if (src) {
        root.innerHTML = style + '<img alt="' + esc(label) + '" src="' + esc(src) + '">';
        this.dataset.mode = "image";
      } else {
        root.innerHTML = style + '<span class="l">[' + esc(label || ("U+" + cp.toString(16).toUpperCase())) + "]</span>";
        this.dataset.mode = "label";
      }
      this.title = label;
    }
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  customElements.define("emo-glyph", EmoGlyph);
})();
