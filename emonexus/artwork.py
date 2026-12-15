"""The Glyph Artwork — the vector master, drawn deterministically.

The swirl law: a fused character looks fused, not pasted — two (or more)
streams swirling into one. The method, `swirl-v1`, is plain geometry:

1. Each ingredient's outline is read from an outline font that carries it
   (the font's name and SHA-256 go into the recipe, so anyone holding the
   same font can re-derive the drawing).
2. Curves are flattened into short straight steps.
3. The ingredients are placed as streams around the glyph's centre
   (two ingredients sit on the diagonal, like the v0.1 Settings Mark).
4. A swirl warp turns every point about the centre — strongest at the
   heart, fading to nothing at the rim — so the streams wind into each other.
5. The streams are unioned into one outline (Skia path ops), wound the
   TrueType way, rounded to integer font units.

The master is stored as JSON; its SHA-256 is the artwork hash of record.
A hand-drawn master (the same JSON shape) can be supplied instead.
"""
import glob
import json
import math
import os

import pathops
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

from .canon import canonical_json, sha256_file, sha256_text
from .errors import Refusal
from .fontlicence import classify_font

FORMAT = "emonexus-artwork/1"
UPM = 1000
ADVANCE = 1000
ASCENT, DESCENT = 880, -120
CX, CY = 500, 380                  # centre of the em box (y up)
METHOD = "swirl-v1"
STREAM_BOX = 600                   # each ingredient is fitted into this square
STREAM_OFFSET = 130                # distance of each stream from the centre
SWIRL_RADIUS = 520
SWIRL_STRENGTH = 0.95              # radians at the very centre
STEP = 10                          # densify straight runs to this length
CURVE_STEPS = 8

# Preferred outline fonts, by file name, searched in the usual font folders.
# Fonts whose licence lets a modified copy ship under the OFL come first;
# GPL-only fonts (GNU FreeFont) come last, because a house font that holds a
# GPL-only shape must itself be GPL (see fontlicence.py). Fonts whose licence
# does not allow redistribution of modified outlines (Symbola, Segoe UI
# Symbol, Apple Symbols) are not searched at all.
PREFERRED = [
    "NotoEmoji-Regular.ttf", "NotoEmoji[wght].ttf",
    "NotoSansSymbols2-Regular.ttf", "NotoSansSymbols-Regular.ttf", "NotoSans-Regular.ttf",
    "DejaVuSans.ttf",
    "unifont.otf", "unifont_upper.otf",
    "FreeSerif.ttf", "FreeSans.ttf",
]
FONT_DIRS = [
    "/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.fonts"),
    os.path.expanduser("~/.local/share/fonts"), "/System/Library/Fonts", "/Library/Fonts",
    os.path.expanduser("~/Library/Fonts"), "C:\\Windows\\Fonts",
]


# ---------------------------------------------------------------- sources
def outline_sources(extra=None):
    """Ordered list of outline font paths: explicit ones first, then
    $EMONEXUS_OUTLINE_FONTS, then preferred system fonts."""
    out = list(extra or [])
    env = os.environ.get("EMONEXUS_OUTLINE_FONTS", "")
    out += [p for p in env.split(os.pathsep) if p]
    for fname in PREFERRED:
        for d in FONT_DIRS:
            hits = sorted(glob.glob(os.path.join(d, "**", fname), recursive=True))
            if hits:
                out.append(hits[0])
                break
    seen, uniq = set(), []
    for p in out:
        if p not in seen and os.path.isfile(p):
            seen.add(p)
            uniq.append(p)
    return uniq


class _FlattenPen(BasePen):
    def __init__(self, glyphset=None):
        super().__init__(glyphset)
        self.contours, self._cur = [], None

    def _moveTo(self, pt):
        self._cur = [pt]

    def _lineTo(self, pt):
        self._cur.append(pt)

    def _curveToOne(self, p1, p2, p3):
        p0 = self._cur[-1]
        for i in range(1, CURVE_STEPS + 1):
            t = i / CURVE_STEPS
            mt = 1 - t
            self._cur.append((mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0],
                              mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]))

    def _qCurveToOne(self, p1, p2):
        p0 = self._cur[-1]
        for i in range(1, CURVE_STEPS + 1):
            t = i / CURVE_STEPS
            mt = 1 - t
            self._cur.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                              mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))

    def _closePath(self):
        if self._cur and len(self._cur) >= 3:
            if self._cur[0] == self._cur[-1]:
                self._cur.pop()
            self.contours.append(self._cur)
        self._cur = None

    _endPath = _closePath


def ingredient_outline(cp: int, sources):
    """Return (contours, source_info) for the first source font that draws cp."""
    for path in sources:
        try:
            font = TTFont(path, lazy=True)
        except Exception:
            continue
        cmap = font.getBestCmap() or {}
        gname = cmap.get(cp)
        if not gname:
            continue
        gs = font.getGlyphSet()
        pen = _FlattenPen(gs)
        try:
            gs[gname].draw(pen)
        except Exception:
            continue
        if not pen.contours:
            continue    # colour-bitmap or empty glyph: no outline here
        fam = font["name"].getDebugName(4) or os.path.basename(path)
        lic = classify_font(path)
        return pen.contours, {"font": fam, "file": os.path.basename(path), "font_sha256": sha256_file(path),
                              "glyph": gname, "license": lic["license"], "copyright": lic["copyright"]}
    raise Refusal("NO_OUTLINE_SOURCE", f"U+{cp:04X}; add a font that carries it with --source-font")


# ---------------------------------------------------------------- geometry
def _bounds(contours):
    xs = [p[0] for c in contours for p in c]
    ys = [p[1] for c in contours for p in c]
    return min(xs), min(ys), max(xs), max(ys)


def _densify(contour):
    out = []
    n = len(contour)
    for i in range(n):
        a, b = contour[i], contour[(i + 1) % n]
        out.append(a)
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        k = int(d // STEP)
        for j in range(1, k):
            t = j / k
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def _swirl(pt):
    dx, dy = pt[0] - CX, pt[1] - CY
    r = math.hypot(dx, dy)
    if r >= SWIRL_RADIUS or r == 0:
        return pt
    f = 1 - r / SWIRL_RADIUS
    a = math.atan2(dy, dx) + SWIRL_STRENGTH * f * f
    return (CX + r * math.cos(a), CY + r * math.sin(a))


def _stream_angles(n):
    if n == 2:
        return [135.0, -45.0]
    return [90.0 + 360.0 * i / n for i in range(n)]


def _place(contours, angle_deg):
    x0, y0, x1, y1 = _bounds(contours)
    w, h = max(x1 - x0, 1), max(y1 - y0, 1)
    s = STREAM_BOX / max(w, h)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    a = math.radians(angle_deg)
    ox, oy = CX + STREAM_OFFSET * math.cos(a), CY + STREAM_OFFSET * math.sin(a)
    return [[(ox + (p[0] - mx) * s, oy + (p[1] - my) * s) for p in c] for c in contours]


def _to_path(contours):
    path = pathops.Path()
    for c in contours:
        path.moveTo(*c[0])
        for p in c[1:]:
            path.lineTo(*p)
        path.close()
    return path


def _from_path(path):
    contours, cur = [], []
    for verb, pts in path.segments:
        if verb == "moveTo":
            cur = [pts[0]]
        elif verb == "lineTo":
            cur.append(pts[0])
        elif verb in ("qCurveTo", "curveTo"):
            cur.extend(pts)   # cannot occur with line-only input; kept for safety
        elif verb in ("closePath", "endPath"):
            if cur:
                contours.append(cur)
            cur = []
    if cur:
        contours.append(cur)
    out = []
    for c in contours:
        pts = []
        for x, y in c:
            q = [int(round(x)), int(round(y))]
            if not pts or pts[-1] != q:
                pts.append(q)
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        if len(pts) >= 3 and abs(signed_area(pts)) >= 4:
            out.append(pts)
    return out


def signed_area(pts):
    a = 0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        a += x0 * y1 - x1 * y0
    return a / 2


def fuse_artwork(recipe, sources, pinned=None):
    """Draw the swirl-v1 master for a recipe. Returns (master, provenance).

    `pinned` maps a code point string ("U+2699") to the one font path that
    must draw it (used when re-deriving a recorded artwork)."""
    streams, prov = [], []
    angles = _stream_angles(len(recipe))
    for ing, ang in zip(recipe, angles):
        cp = int(ing["code_point"][2:], 16)
        use = [pinned[ing["code_point"]]] if pinned and ing["code_point"] in pinned else sources
        contours, info = ingredient_outline(cp, use)
        placed = _place(contours, ang)
        warped = [[_swirl(p) for p in _densify(c)] for c in placed]
        p = _to_path(warped)
        p.simplify(fix_winding=True, keep_starting_points=False, clockwise=True)
        streams.append(p)
        prov.append(dict(info, code_point=ing["code_point"]))
    fused = streams[0]
    for s in streams[1:]:
        fused = pathops.op(fused, s, pathops.PathOp.UNION, fix_winding=True,
                           keep_starting_points=False, clockwise=True)
    contours = _from_path(fused)
    if not contours:
        raise Refusal("ARTWORK_INVALID", "the fusion produced an empty outline")
    master = {"format": FORMAT, "upm": UPM, "advance": ADVANCE, "method": METHOD, "contours": contours}
    return master, prov


# ---------------------------------------------------------------- the master
def validate_master(master):
    if not isinstance(master, dict) or master.get("format") != FORMAT:
        raise Refusal("ARTWORK_INVALID", f"format must be {FORMAT!r}")
    if master.get("upm") != UPM:
        raise Refusal("ARTWORK_INVALID", f"upm must be {UPM}")
    cs = master.get("contours")
    if not isinstance(cs, list) or not cs:
        raise Refusal("ARTWORK_INVALID", "contours must be a non-empty list")
    for i, c in enumerate(cs):
        if not isinstance(c, list) or len(c) < 3:
            raise Refusal("ARTWORK_INVALID", f"contour {i} needs at least 3 points")
        for p in c:
            if (not isinstance(p, list) or len(p) != 2 or not all(isinstance(v, int) for v in p)
                    or not all(-2000 <= v <= 3000 for v in p)):
                raise Refusal("ARTWORK_INVALID", f"contour {i} has a bad point {p!r} (integers in font units)")
    return master


def master_hash(master) -> str:
    return sha256_text(canonical_json(master))


def write_master(path, master):
    with open(path, "w", encoding="utf-8") as f:
        f.write(canonical_json(master) + "\n")


def read_master(path):
    try:
        with open(path, encoding="utf-8") as f:
            return validate_master(json.load(f))
    except FileNotFoundError:
        raise Refusal("ARTWORK_MISSING", path)
    except json.JSONDecodeError as e:
        raise Refusal("ARTWORK_INVALID", str(e))


def to_svg(master, fill="#1b1b1f") -> str:
    """The vector master as SVG (y flipped to SVG's y-down)."""
    d = []
    for c in master["contours"]:
        d.append("M" + " L".join(f"{x} {ASCENT - y}" for x, y in c) + " Z")
    h = ASCENT - DESCENT
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {master["advance"]} {h}" '
            f'width="{master["advance"]}" height="{h}">'
            f'<path fill="{fill}" fill-rule="nonzero" d="{" ".join(d)}"/></svg>\n')
