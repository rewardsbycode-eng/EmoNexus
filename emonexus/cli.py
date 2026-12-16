"""emonexus — command line for the fusion point."""
import argparse
import json
import os
import sys

from . import __version__, engine, fusion, receipts
from .canon import canonical_json
from .errors import Refusal
from .project import Project


def _p(args):
    return Project.open(args.dir)


def cmd_init(a):
    from .house import activation_text, find_emblems
    p = Project.init(a.dir, a.name, confirmed_by=a.confirmed_by, font_license=a.font_licence)
    os.makedirs(p.emblem_dir, exist_ok=True)
    print(activation_text(find_emblems(p.emblem_dir)))
    print(f"Registry created: {p.reg['name']} (spelling confirmed by {p.reg['name_confirmed_by']})"
          f"\n  identity {p.reg['identity']}\n  at {p.dir}")


def cmd_fuse(a):
    """Steps 1-6 in one go: declare, draw, build. (8 and 7 follow with export/verify.)"""
    p = _p(a)
    e = fusion.declare(p, a.ingredients, a.name, a.meaning, address=a.address, lang=a.lang,
                       confirmed_by=a.confirmed_by)
    print(f"declared {e['address']} {e['name']!r}  ({' + '.join(i['char'] + ' ' + i['code_point'] for i in e['recipe'])})")
    if a.no_draw:
        return
    e = fusion.draw(p, e["address"], source_fonts=a.source_font, artwork_file=a.artwork)
    print(f"drawn    artwork sha256 {e['artwork']['sha256']}  ({e['artwork']['method']})")
    for s in e["artwork"].get("sources", []):
        print(f"           {s['code_point']} outline from {s['font']} ({s['file']})")
    path, h = fusion.build(p)
    print(f"built    house font {os.path.relpath(path)}  sha256 {h}")
    files = fusion.export_images(p, e["address"])
    print(f"exported {len(files)} images")
    print(f"standing rung {e['rung']}: run `emonexus verify --surface` for rung 7")


def cmd_declare(a):
    p = _p(a)
    e = fusion.declare(p, a.ingredients, a.name, a.meaning, address=a.address, lang=a.lang,
                       confirmed_by=a.confirmed_by)
    print(f"declared {e['address']} {e['name']!r}")


def cmd_draw(a):
    p = _p(a)
    e = fusion.draw(p, a.glyph, source_fonts=a.source_font, artwork_file=a.artwork)
    print(f"drawn {e['address']} artwork sha256 {e['artwork']['sha256']}")


def cmd_build(a):
    path, h = fusion.build(_p(a))
    print(f"house font {path}\nsha256 {h}")


def cmd_images(a):
    p = _p(a)
    keys = [a.glyph] if a.glyph else [e["address"] for e in p.entries if e.get("artwork")]
    for k in keys:
        files = fusion.export_images(p, k)
        print(f"{k}: {len(files)} images")


def cmd_verify(a):
    from . import verify
    p = _p(a)
    rep = verify.verify_local(p)
    for c in rep["checks"]:
        print("PASS", c)
    for addr, lines in rep["entries"].items():
        for l in lines:
            print(f"     {addr}: {l}")
    if a.surface:
        res = verify.verify_surface(p, a.glyph)
        bad = 0
        for addr, r in res.items():
            if "refused" in r:
                bad += 1
                print(f"FAIL {addr}: {r['refused']}  -> rung 8")
            else:
                print(f"PASS {addr}: typed in {r['browser']}, render overlap {r['render_overlap']}, {r['fallback']}  -> rung 7")
        if bad:
            sys.exit(8)


def cmd_label(a):
    e = fusion.set_label(_p(a), a.glyph, a.lang, a.name, a.meaning, confirmed_by=a.confirmed_by)
    print(f"{e['address']} [{a.lang}] {a.name} — {a.meaning}")


def cmd_publish(a):
    e = fusion.publish(_p(a), a.glyph, a.by)
    print(f"published {e['address']} {e['name']!r} — rung 9")


def cmd_show(a):
    p = _p(a)
    if a.json:
        print(json.dumps(p.reg, indent=2, ensure_ascii=False, sort_keys=True))
        return
    print(f"{p.reg['name']}  identity {p.reg['identity']}")
    for e in p.entries:
        recipe = " + ".join(f"{i['char']} {i['code_point']}" for i in e["recipe"])
        print(f"  {e['address']}  {e['name']:<24} rung {e.get('rung')}  {e['status']:<10} {recipe}")
        for lang, lb in sorted(e.get("labels", {}).items()):
            print(f"           [{lang}] {lb['name']} — {lb['meaning']}")


def cmd_receipts(a):
    p = _p(a)
    book = receipts.verify_book(a.book or p.book_path) if a.book else receipts.verify_book(p.book_path)
    for r in book:
        rest = {k: v for k, v in r.items() if k not in ("n", "kind", "prev", "entry_sha256")}
        print(f"{r['n']:>4} {r['kind']:<20} {r['entry_sha256'][:12]}  {canonical_json(rest)}")
    print(f"chain holds: {len(book)} receipts")


def cmd_check_book(a):
    book = receipts.verify_book(a.book)
    print(f"chain holds: {len(book)} receipts in {a.book}")


def cmd_export(a):
    from .export import export_bundle
    out, mh, z = export_bundle(_p(a), a.out, make_zip=a.zip)
    print(f"exported to {out}\nmanifest sha256 {mh}")
    if z:
        print(f"zip {z}")


def cmd_assist(a):
    r = fusion.record_assistance(_p(a), a.clash, a.assistant, a.proposal, a.outcome)
    print(f"receipt {r['n']} assistance_used recorded (advice only; it changed no registry state)")


def cmd_translate(a):
    try:
        p = Project.open(a.dir)
    except Refusal:
        p = None
    src = sys.stdin.read() if a.text == "-" else a.text
    out, proof = engine.translate(src, a.src, a.dst, project=p)
    print(out)
    if a.proof:
        print(json.dumps(proof, indent=2, ensure_ascii=False), file=sys.stderr)


def cmd_describe(a):
    print(engine.describe(a.text))


def cmd_routes(a):
    print("Character-code road (`emonexus translate`, deterministic, round-trip proven):")
    print("  " + ", ".join(engine.FORMS) + ", label:<lang>")
    print("Program road (`emonexus program`, deterministic, behaviour proven by running both):")
    print("  python -> javascript (a stated subset; see `emonexus program --help`)")
    print("Human-language road (`emonexus phrase`, deterministic from person-accepted entries):")
    print("  any language pair; outside proposers (AI included) may suggest, a person accepts")
    print("Not built: python -> rust, javascript -> python, rust -> anything.")


def cmd_program(a):
    from .engine_program import translate_program
    try:
        p = Project.open(a.dir)
    except Refusal:
        p = None
    src = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    js, proof = translate_program(src, a.src, a.dst)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(js)
        print(f"wrote {a.out}")
    else:
        sys.stdout.write(js)
    print(json.dumps(proof, indent=2, ensure_ascii=False), file=sys.stderr)
    if p is not None:
        p.receipt("translation_run", route=proof["route"], source_sha256=proof["source_sha256"],
                  output_sha256=proof["output_sha256"], behaviour=proof["behaviour"])


def cmd_phrase(a):
    from .phrasebook import Phrasebook
    pb = Phrasebook(_p(a))
    if a.action == "add":
        e = pb.add(a.src, a.dst, a.source, a.target, a.confirmed_by)
        print(f"{a.src}>{a.dst}: {a.source!r} -> {e['text']!r} (confirmed by {e['confirmed_by']})")
    elif a.action == "translate":
        text = sys.stdin.read() if a.source == "-" else a.source
        out, proof = pb.translate(text, a.src, a.dst)
        print(out)
        if a.proof:
            print(json.dumps(proof, indent=2, ensure_ascii=False), file=sys.stderr)
    elif a.action == "propose":
        pr = pb.propose(a.source, a.src, a.dst, command=a.with_cmd, proposal=a.target, assistant=a.assistant)
        print(f"proposal #{pr['n']} ({pr['assistant']}): {pr['proposal']!r} — pending; "
              f"accept with `emonexus phrase accept {pr['n']} --confirmed-by <person>`")
    elif a.action == "accept":
        e = pb.accept(int(a.source), a.confirmed_by, edited=a.target)
        print(f"accepted: {e['text']!r} (confirmed by {e['confirmed_by']}, {e['via']})")
    elif a.action == "reject":
        pb.reject(int(a.source), a.confirmed_by)
        print(f"rejected #{a.source}")
    elif a.action == "list":
        for k, t in sorted(pb.data["pairs"].items()):
            for s, e in sorted(t.items()):
                print(f"{k}  {s!r} -> {e['text']!r}  (confirmed by {e['confirmed_by']}; {e['via']})")
        for pr in pb.data["proposals"]:
            print(f"#{pr['n']} {pr['pair']}  {pr['source']!r} -> {pr['proposal']!r}  [{pr['status']}, by {pr['assistant']}]")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="emonexus", description="EmoNexus — the fusion point. A product of MathSphere Nexus.")
    ap.add_argument("--version", action="version", version=f"EmoNexus {__version__} — A product of MathSphere Nexus")
    ap.add_argument("-C", "--dir", default=".", help="host project folder (default: here)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="create this project's own Registry and Receipt Book")
    s.add_argument("--name", required=True)
    s.add_argument("--confirmed-by", required=True,
                   help="who confirmed the exact spelling of the name (House Naming Law, section 3)")
    s.add_argument("--font-licence", default="auto", choices=["auto", "OFL-1.1", "GPL-3.0-or-later", "Apache-2.0"],
                   help="licence the house font ships under; drawing then uses only fonts that allow it "
                        "(default auto: worked out from the fonts used)")
    s.set_defaults(fn=cmd_init)

    def recipe_args(s):
        s.add_argument("ingredients", nargs="+", help="2-4 characters or code points, e.g. ⚙ U+1FA9B")
        s.add_argument("--name", required=True)
        s.add_argument("--meaning", required=True)
        s.add_argument("--address", help="a free Private Use address; default: the next free one")
        s.add_argument("--lang", default="en", help="language of the name and meaning (default en)")
        s.add_argument("--confirmed-by", required=True,
                       help="who confirmed the exact spelling of the name (House Naming Law, section 3)")


    s = sub.add_parser("fuse", help="declare, draw, build and render one emoglyph")
    recipe_args(s)
    s.add_argument("--source-font", action="append", help="outline font to draw ingredients from (repeatable)")
    s.add_argument("--artwork", help="hand-drawn master JSON instead of the swirl method")
    s.add_argument("--no-draw", action="store_true", help="declare only")
    s.set_defaults(fn=cmd_fuse)

    s = sub.add_parser("declare", help="step 1-2,4: declare a fusion at the Fusion Point")
    recipe_args(s)
    s.set_defaults(fn=cmd_declare)

    s = sub.add_parser("draw", help="step 3: draw the artwork (swirl-v1, or a hand-drawn master)")
    s.add_argument("glyph")
    s.add_argument("--source-font", action="append")
    s.add_argument("--artwork")
    s.set_defaults(fn=cmd_draw)

    s = sub.add_parser("build", help="step 6: build the house font")
    s.set_defaults(fn=cmd_build)

    s = sub.add_parser("images", help="step 8: render the image set (PNG sizes + SVG)")
    s.add_argument("glyph", nargs="?")
    s.set_defaults(fn=cmd_images)

    s = sub.add_parser("verify", help="step 7: run the checks; --surface types each glyph in a real browser")
    s.add_argument("glyph", nargs="?")
    s.add_argument("--surface", action="store_true")
    s.set_defaults(fn=cmd_verify)

    s = sub.add_parser("label", help="set an emoglyph's label in a language")
    s.add_argument("glyph")
    s.add_argument("--lang", required=True)
    s.add_argument("--name", required=True)
    s.add_argument("--meaning", required=True)
    s.add_argument("--confirmed-by", required=True,
                   help="who confirmed the exact spelling of the name (House Naming Law, section 3)")
    s.set_defaults(fn=cmd_label)

    s = sub.add_parser("publish", help="step 9: publish on a person's word (needs rung 7)")
    s.add_argument("glyph")
    s.add_argument("--by", required=True, help="who gives the word")
    s.set_defaults(fn=cmd_publish)

    s = sub.add_parser("show", help="list the registry")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_show)

    s = sub.add_parser("receipts", help="print and check the receipt book")
    s.add_argument("--book", help="check another book file (e.g. the v0.1 prototype's)")
    s.set_defaults(fn=cmd_receipts)

    s = sub.add_parser("check-book", help="check any receipt book file's chain, no project needed")
    s.add_argument("book")
    s.set_defaults(fn=cmd_check_book)

    s = sub.add_parser("export", help="export the font, images, registry and web plugin")
    s.add_argument("out")
    s.add_argument("--zip", action="store_true")
    s.set_defaults(fn=cmd_export)

    s = sub.add_parser("assist", help="record AI assistance used at a clash point (advice only)")
    s.add_argument("--clash", required=True, help="the refusal code, e.g. ADDRESS_TAKEN")
    s.add_argument("--assistant", required=True)
    s.add_argument("--proposal", required=True)
    s.add_argument("--outcome", required=True)
    s.set_defaults(fn=cmd_assist)

    s = sub.add_parser("translate", help="the Engine: character-code translation with round-trip proof")
    s.add_argument("text", help="input text, or - for stdin")
    s.add_argument("--from", dest="src", default="text")
    s.add_argument("--to", dest="dst", required=True)
    s.add_argument("--proof", action="store_true", help="print the proof to stderr")
    s.set_defaults(fn=cmd_translate)

    s = sub.add_parser("describe", help="name every character in a text by code point")
    s.add_argument("text")
    s.set_defaults(fn=cmd_describe)

    s = sub.add_parser("program", help="the Engine's program road: python -> javascript, behaviour proven")
    s.add_argument("file", help="a Python file, or - for stdin")
    s.add_argument("--from", dest="src", default="python")
    s.add_argument("--to", dest="dst", default="javascript")
    s.add_argument("-o", "--out", help="write the JavaScript here (default: stdout); the proof goes to stderr")
    s.set_defaults(fn=cmd_program)

    s = sub.add_parser("phrase", help="the Engine's human-language road: the phrasebook")
    s.add_argument("action", choices=["add", "translate", "propose", "accept", "reject", "list"])
    s.add_argument("source", nargs="?", default="", help="the text (or proposal number for accept/reject)")
    s.add_argument("target", nargs="?", help="the translation (add), a typed proposal (propose), or an edit (accept)")
    s.add_argument("--from", dest="src", default="en")
    s.add_argument("--to", dest="dst", default="es")
    s.add_argument("--confirmed-by", help="the person who accepts (add, accept, reject)")
    s.add_argument("--with", dest="with_cmd", help="propose: a command that reads the text on stdin and prints a suggestion")
    s.add_argument("--assistant", help="propose: who or what made the suggestion")
    s.add_argument("--proof", action="store_true")
    s.set_defaults(fn=cmd_phrase)

    s = sub.add_parser("routes", help="list the Engine's routes")
    s.set_defaults(fn=cmd_routes)

    a = ap.parse_args(argv)
    try:
        a.fn(a)
    except Refusal as r:
        print(str(r), file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
