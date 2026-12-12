/* EmoNexus for Figma. Apache-2.0. A product of MathSphere Nexus.
 * We are not Figma. We are who we are.
 * Places emoglyphs from an EmoNexus export (design-tools/emoglyphs.json) as
 * vector frames, each tagged with its address and home registry. */
figma.showUI(__html__, { width: 360, height: 520 });

figma.ui.onmessage = (msg) => {
  if (msg.type !== "place") return;
  const g = msg.glyph, reg = msg.registry;
  const node = figma.createNodeFromSvg(g.svg);
  node.name = g.address + " " + g.label;
  node.resize(msg.size, msg.size);
  node.setPluginData("emonexus.address", g.address);
  node.setPluginData("emonexus.registry", reg.identity);
  node.setPluginData("emonexus.artwork_sha256", g.artwork_sha256);
  node.setSharedPluginData("emonexus", "address", g.address);
  node.setSharedPluginData("emonexus", "registry", reg.identity);
  const c = figma.viewport.center;
  node.x = Math.round(c.x - msg.size / 2);
  node.y = Math.round(c.y - msg.size / 2);
  figma.currentPage.appendChild(node);
  figma.currentPage.selection = [node];
  figma.notify("Placed " + g.label + " (" + g.address + ")");
};
