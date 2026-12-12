import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from emonexus import artwork, fusion  # noqa: E402
from emonexus.project import Project  # noqa: E402


import functools  # noqa: E402

# The House Naming Law: every coined name is recorded with who confirmed its spelling.
declare = functools.partial(fusion.declare, confirmed_by="AVS")
set_label = functools.partial(fusion.set_label, confirmed_by="AVS")


def have_sources(*chars):
    src = artwork.outline_sources()
    try:
        for c in chars:
            artwork.ingredient_outline(ord(c), src)
        return True
    except Exception:
        return False


needs_fonts = pytest.mark.skipif(not have_sources("⚙", "🪛", "🔥", "❤"),
                                 reason="no outline font for the test ingredients on this machine")


@pytest.fixture
def house(tmp_path):
    return Project.init(tmp_path / "host", "Test House", confirmed_by="AVS", nonce="00" * 16)


@pytest.fixture
def built(house):
    declare(house, ["⚙", "U+1FA9B"], "Settings Mark", "gear and screwdriver, fused")
    fusion.draw(house, "U+E001")
    fusion.build(house)
    fusion.export_images(house, "U+E001")
    return house
