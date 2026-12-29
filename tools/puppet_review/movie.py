"""Length of the native animations, and the font of the review pages."""

import zlib
from pathlib import Path

from PIL import ImageFont

from tools.puppet_review.swf import tags


def expected():
    lengths = {}
    for file in sorted(Path("../../assets/sprites/bones").glob("0-*.swl")):
        swl = file.read_bytes()
        ids = {}
        for _, kind, raw in tags(zlib.decompress(swl[swl.index(b"CWS") + 8 :])):
            if kind == 39:
                ids[int.from_bytes(raw[:2], "little")] = int.from_bytes(
                    raw[2:4], "little"
                )
            if kind != 76:
                continue
            offset = 2
            for _ in range(int.from_bytes(raw[:2], "little")):
                idx = int.from_bytes(raw[offset : offset + 2], "little")
                offset += 2
                end = raw.index(b"\0", offset)
                name = raw[offset:end].decode()
                offset = end + 1
                if name.startswith("Anim"):
                    lengths[name] = ids[idx]
    return lengths


def font(size, bold=False):
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/liberation/LiberationSans-"
        + ("Bold" if bold else "Regular")
        + ".ttf",
        size,
    )
