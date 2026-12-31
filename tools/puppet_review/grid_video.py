"""Export a chaptered, frame-synchronous review reel from the native Flash clips."""

import csv
import json
import math
import re
import subprocess
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from tools.puppet_review.movie import expected, font

HERE = Path(__file__).resolve().parent
FPS = 25
PLAYERS = 2 + len(json.loads((HERE / "../../resources/fan_puppets.json").read_text()))
ROWS = -(-PLAYERS // 7)  # Seven players in a row.
SIZE = 1120, (52 + ROWS * 207) // 2 * 2
TINT = "#9ce5d2"
WHITE = "#f7f9fa"
DARK = "#142936"


def timeline():
    lengths = expected()
    keys = [
        key
        for key, _, _ in json.loads((HERE / "directions.json").read_text())
        if key.endswith("_3") or key == "AnimStatiqueDos_1"
    ]
    actions = {k.rsplit("_", 1)[0] for k in keys}
    if actions != {k.rsplit("_", 1)[0] for k in lengths} or len(keys) != len(actions):
        raise ValueError("Missing or duplicated action")
    start = 0
    for key in keys:
        n = lengths[key]
        repeat = math.ceil(30 / n)
        end = start + repeat * n
        yield key, n, start, end
        start = end


def labels(ids):
    names = {
        int(k): v["name"]
        for path in ("controls.json", "../../resources/fan_puppets.json")
        for k, v in json.loads((HERE / path).read_text()).items()
    }
    im = Image.new("RGB", SIZE, DARK)
    g = ImageDraw.Draw(im)
    for i, actor in enumerate(ids):
        x, y = (i % 7) * 160, 52 + (i // 7) * 207
        g.text(
            (x + 80, y + 193),
            names[actor],
            font=font(15, True),
            anchor="mm",
            fill=TINT if actor in (11, 61) else WHITE,
        )
    return im


def frame(path, base):
    pixels = zlib.decompress(path.read_bytes())
    # Check the native buffer before adding captions or encoding. The green
    # channel separates dark outlines from the cream background.
    dark = np.frombuffer(pixels, "uint8").reshape(ROWS * 180, 1120, 4)[:, :, 2] < 194
    if path.parent.name == "AnimStatiqueVide_3":
        if dark.any():
            raise ValueError(f"Unexpected drawing in {path}")
    else:
        cells = dark.reshape(ROWS, 180, 7, 160).sum((1, 3)).ravel()
        if cells[:PLAYERS].min() < 25:
            raise ValueError(f"Empty cell in {path}")
        if any(
            edge.any()
            for edge in (dark[::180], dark[179::180], dark[:, ::160], dark[:, 159::160])
        ):
            raise ValueError(f"Check camera framing for {path}")
    raw = Image.frombytes("RGBA", (1120, ROWS * 180), pixels, "raw", "ARGB").convert(
        "RGB"
    )
    for row in range(ROWS):
        base.paste(raw.crop((0, row * 180, 1120, (row + 1) * 180)), (0, 52 + row * 207))
    return base


def title(key):
    if key == "AnimStatiqueVide_3":
        return "Statique vide · séquence sans dessin"
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", key.split("_")[0][4:])


def encode():
    clips = list(timeline())
    base = labels(json.loads(Path("grid/ids.json").read_text()))
    metadata = [";FFMETADATA1", "title=Boufbowl · Comparatif des pantins Flash"]
    with open("animations.csv", "w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["clip", "frames", "start_seconds", "end_seconds", "cycles"])
        for key, n, start, end in clips:
            if int(Path(f"grid/{key}/ok").read_text()) != n:
                raise ValueError(key)
            writer.writerow([key, n, start / FPS, end / FPS, (end - start) // n])
            metadata.extend(
                [
                    "[CHAPTER]",
                    f"TIMEBASE=1/{FPS}",
                    f"START={start}",
                    f"END={end}",
                    f"title={key}",
                ]
            )
    Path("animations.ffmeta").write_text("\n".join(metadata) + "\n")
    ffmpeg = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{SIZE[0]}x{SIZE[1]}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-f",
        "ffmetadata",
        "-i",
        "animations.ffmeta",
        "-map_metadata",
        "1",
        "-map_chapters",
        "1",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "animations.mp4",
    ]
    with subprocess.Popen(ffmpeg, stdin=subprocess.PIPE) as proc:
        for i, (key, n, start, end) in enumerate(clips):
            panel = base.copy()
            g = ImageDraw.Draw(panel)
            g.text(
                (16, 24),
                f"{i + 1:02d} / {len(clips)}",
                font=font(17, True),
                fill=TINT,
                anchor="lm",
            )
            g.text((98, 24), title(key), font=font(21, True), fill=WHITE, anchor="lm")
            g.text(
                (1098, 24),
                f"2 originaux en vert     /     {PLAYERS - 2} pantins générés en blanc",
                font=font(15),
                fill=WHITE,
                anchor="rm",
            )
            g.rectangle((0, 48, 1119, 51), fill="#335464")
            g.rectangle((0, 48, round((i + 1) * 1120 / len(clips)) - 1, 51), fill=TINT)
            cycle = [
                frame(Path(f"grid/{key}/{j}.z"), panel).tobytes()
                for j in range(1, n + 1)
            ]
            for j in range(end - start):
                proc.stdin.write(cycle[j % n])
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")
    print(
        len(clips),
        "clips,",
        sum(n for _, n, _, _ in clips),
        "source frames,",
        clips[-1][-1],
        "output frames",
    )


if __name__ == "__main__":
    encode()
