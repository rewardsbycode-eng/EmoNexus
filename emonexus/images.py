"""The Image Road — PNG sizes and SVG for everywhere a font cannot go.

PNGs are rendered from the house font itself (through FreeType, via Pillow),
so an image is the font's own face. SVG comes straight from the master.
"""
import os

from PIL import Image, ImageDraw, ImageFont

from .artwork import ASCENT, UPM, read_master, to_svg
from .canon import parse_cp, sha256_file

SIZES = [16, 32, 64, 128, 256, 512]


def render_png(font_path, address, size, path, color=(27, 27, 31, 255)):
    font = ImageFont.truetype(font_path, size)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((0, size * ASCENT / UPM), chr(parse_cp(address)), font=font, fill=color, anchor="ls")
    img.save(path, format="PNG", optimize=False)
    return img


def export_images(project, entry, sizes=SIZES):
    out_dir = os.path.join(project.build_dir, "images", entry["glyph_name"])
    os.makedirs(out_dir, exist_ok=True)
    files = {}
    for s in sizes:
        p = os.path.join(out_dir, f"{entry['glyph_name']}-{s}.png")
        img = render_png(project.font_path, entry["address"], s, p)
        if img.getbbox() is None:
            from .errors import Refusal
            raise Refusal("SURFACE_RENDER_FAILED", f"{entry['address']} rendered blank at {s}px from the house font")
        files[f"{s}.png"] = {"file": os.path.relpath(p, project.dir), "sha256": sha256_file(p)}
    svg_path = os.path.join(out_dir, f"{entry['glyph_name']}.svg")
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(to_svg(read_master(project.artwork_path(entry))))
    files["svg"] = {"file": os.path.relpath(svg_path, project.dir), "sha256": sha256_file(svg_path)}
    return files
