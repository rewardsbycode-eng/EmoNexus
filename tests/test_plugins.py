import json
import os
import shutil
import subprocess

import pytest

from emonexus import artwork
from emonexus.export import export_bundle
from emonexus.house import ACTIVATION_MARK

from .conftest import ROOT, needs_fonts, set_label

pytestmark = needs_fonts


def test_ufo_for_font_editors(built, tmp_path):
    from fontTools.ufoLib import UFOReader
    from fontTools.pens.pointPen import PointToSegmentPen
    from fontTools.pens.recordingPen import RecordingPen
    export_bundle(built, str(tmp_path / "out"))
    r = UFOReader(str(tmp_path / "out" / "font-editors" / "EmoNexusHouseFont.ufo"))
    lib = r.readLib()
    assert lib["com.mathspherenexus.emonexus.registry"] == built.reg["identity"]
    assert lib["com.mathspherenexus.emonexus.mark"] == ACTIVATION_MARK
    gs = r.getGlyphSet()
    rec = RecordingPen()
    gs["emoglyph0001"].drawPoints(PointToSegmentPen(rec))
    got = []
    for op, args in rec.value:
        if op == "moveTo":
            got.append([list(args[0])])
        elif op == "lineTo":
            got[-1].append(list(args[0]))
    m = artwork.read_master(built.artwork_path(built.get("U+E001")))
    assert got == m["contours"]
    assert gs["emoglyph0001"].unicodes == [0xE001] if hasattr(gs["emoglyph0001"], "unicodes") else True


def test_design_json_and_notice(built, tmp_path):
    export_bundle(built, str(tmp_path / "out"))
    d = json.load(open(tmp_path / "out" / "design-tools" / "emoglyphs.json", encoding="utf-8"))
    assert d["mark"] == ACTIVATION_MARK and d["emoglyphs"][0]["svg"].startswith("<svg")
    notice = open(tmp_path / "out" / "NOTICE.txt", encoding="utf-8").read()
    assert notice.startswith(ACTIVATION_MARK) and "keep their own authorship" in notice
    page = open(tmp_path / "out" / "index.html", encoding="utf-8").read()
    assert ACTIVATION_MARK in page and "claims the product" in page
    man = json.load(open(tmp_path / "out" / "manifest.json", encoding="utf-8"))
    assert man["mark"] == ACTIVATION_MARK and "not supplied" in man["emblem"]


def test_emblem_is_used_only_when_supplied(built, tmp_path):
    os.makedirs(built.emblem_dir, exist_ok=True)
    shutil.copyfile(os.path.join(built.dir, built.get("U+E001")["images"]["64.png"]["file"]),
                    os.path.join(built.emblem_dir, "mathsphere-nexus-logo.png"))   # any PNG stands for the file
    export_bundle(built, str(tmp_path / "out"))
    assert os.path.exists(tmp_path / "out" / "emblem" / "mathsphere-nexus-logo.png")
    assert 'src="emblem/mathsphere-nexus-logo.png"' in open(tmp_path / "out" / "index.html", encoding="utf-8").read()


def test_failed_export_leaves_nothing(built, tmp_path):
    out = tmp_path / "busy"
    out.mkdir()
    (out / "keep.txt").write_text("not ours")
    from emonexus.errors import Refusal
    with pytest.raises(Refusal) as r:
        export_bundle(built, str(out))
    assert r.value.code == "EXPORT_DIR_NOT_EMPTY"
    assert os.listdir(out) == ["keep.txt"] and not os.path.exists(str(out) + ".partial")


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js not installed")
def test_vscode_extension_logic(built):
    set_label(built, "U+E001", "es", "Marca de Ajustes", "engranaje y destornillador")
    os.makedirs(os.path.join(built.root, "some", "deeper", "folder"), exist_ok=True)
    p = subprocess.run(["node", os.path.join(ROOT, "plugins", "vscode", "test", "lib.test.js"), built.root],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    for f in ("plugins/vscode/extension.js", "plugins/figma/code.js"):
        c = subprocess.run(["node", "--check", os.path.join(ROOT, f)], capture_output=True, text=True)
        assert c.returncode == 0, c.stderr
    pkg = json.load(open(os.path.join(ROOT, "plugins", "vscode", "package.json")))
    assert {c["command"] for c in pkg["contributes"]["commands"]} >= {"emonexus.insert", "emonexus.copyAsLabels"}
