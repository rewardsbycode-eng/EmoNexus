"""Checks for the Dec 12 review fixes. None of these need the outline fonts:
the export guard is tested with a stand-in for the bundle builder."""
import json
import os
import re
import shutil
import subprocess

import pytest

from emonexus import export
from emonexus.errors import Refusal
from emonexus.house import ACTIVATION_MARK
from emonexus.web import surface_html


def _fake_export(project, out_dir, make_zip, zip_path):
    os.makedirs(os.path.join(out_dir, "fonts"), exist_ok=True)
    with open(os.path.join(out_dir, "fonts", "f.ttf"), "w") as f:
        f.write(project)
    manifest = {"emonexus_export": 1, "mark": ACTIVATION_MARK, "files": {"fonts/f.ttf": "x"}}
    with open(os.path.join(out_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f)
    return "mh", None


@pytest.fixture
def fake(monkeypatch):
    monkeypatch.setattr(export, "_export", _fake_export)


def _tree(d):
    return sorted(os.path.relpath(os.path.join(p, f), d) for p, _, fs in os.walk(d) for f in fs)


def test_web_app_with_its_own_manifest_is_refused(fake, tmp_path):
    app = tmp_path / "webapp"
    app.mkdir()
    (app / "manifest.json").write_text('{"name": "My PWA", "start_url": "/"}')
    (app / "index.html").write_text("<h1>mine</h1>")
    with pytest.raises(Refusal) as r:
        export.export_bundle("v1", str(app))
    assert r.value.code == "EXPORT_DIR_NOT_EMPTY"
    assert _tree(app) == ["index.html", "manifest.json"]
    assert sorted(os.listdir(tmp_path)) == ["webapp"]


def test_earlier_export_is_replaced(fake, tmp_path):
    out = tmp_path / "out"
    export.export_bundle("v1", str(out))
    export.export_bundle("v2", str(out))
    assert (out / "fonts" / "f.ttf").read_text() == "v2"
    assert sorted(os.listdir(tmp_path)) == ["out"]


def test_earlier_export_with_an_added_file_is_refused(fake, tmp_path):
    out = tmp_path / "out"
    export.export_bundle("v1", str(out))
    (out / "notes.txt").write_text("my own notes")
    with pytest.raises(Refusal) as r:
        export.export_bundle("v2", str(out))
    assert r.value.code == "EXPORT_DIR_NOT_EMPTY"
    assert (out / "notes.txt").read_text() == "my own notes"
    assert (out / "fonts" / "f.ttf").read_text() == "v1"


def test_current_folder_is_refused(fake, tmp_path, monkeypatch):
    out = tmp_path / "out"
    export.export_bundle("v1", str(out))
    monkeypatch.chdir(out)
    with pytest.raises(Refusal) as r:
        export.export_bundle("v2", ".")
    assert r.value.code == "EXPORT_DIR_IS_CURRENT"
    monkeypatch.chdir(out / "fonts")
    with pytest.raises(Refusal) as r:
        export.export_bundle("v2", str(out))
    assert r.value.code == "EXPORT_DIR_IS_CURRENT"
    assert (out / "fonts" / "f.ttf").read_text() == "v1"


def test_users_partial_folder_is_left_alone(fake, tmp_path):
    keep = tmp_path / "out.partial"
    keep.mkdir()
    (keep / "important.txt").write_text("keep me")
    export.export_bundle("v1", str(tmp_path / "out"))
    assert (keep / "important.txt").read_text() == "keep me"


def test_failed_export_keeps_the_earlier_one(fake, tmp_path, monkeypatch):
    out = tmp_path / "out"
    export.export_bundle("v1", str(out))

    def boom(*a, **k):
        raise RuntimeError("build failed")
    monkeypatch.setattr(export, "_export", boom)
    with pytest.raises(RuntimeError):
        export.export_bundle("v2", str(out))
    assert (out / "fonts" / "f.ttf").read_text() == "v1"
    assert sorted(os.listdir(tmp_path)) == ["out"]


def test_symlinked_folder_inside_is_refused(fake, tmp_path):
    out = tmp_path / "out"
    export.export_bundle("v1", str(out))
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "x.txt").write_text("x")
    os.symlink(elsewhere, out / "link")
    with pytest.raises(Refusal):
        export.export_bundle("v2", str(out))
    assert (elsewhere / "x.txt").exists()


BAD = '</script><script>window.PWNED=1</script><!--'


def _registry():
    return {"name": "T", "identity": "abc", "entries": [{
        "address": "U+E001", "char": "", "glyph_name": "emoglyph0001", "rung": 3, "status": "drawn",
        "artwork": True, "labels": {"en": {"name": BAD, "meaning": "a & b"}},
        "recipe": [{"char": "⚙", "code_point": "U+2699", "unicode_name": "GEAR"}]}]}


def test_surface_data_cannot_close_the_script_tag():
    page = surface_html(_registry())
    assert page.count("</script>") == 2          # the two real closing tags, nothing from the data
    m = re.search(r"const DATA = (.*);\n", page)
    assert json.loads(m.group(1))["entries"][0]["labels"]["en"]["name"] == BAD


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js not installed")
def test_surface_data_reads_back_the_same_in_javascript():
    m = re.search(r"const DATA = (.*);\n", surface_html(_registry()))
    js = "const DATA = " + m.group(1) + "; process.stdout.write(DATA.entries[0].labels.en.name)"
    p = subprocess.run(["node", "-e", js], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    assert p.stdout == BAD
