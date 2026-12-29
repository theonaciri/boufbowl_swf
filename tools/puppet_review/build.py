"""Compile the linkage classes of a player library."""

import os
import subprocess
import tempfile
import zlib
from pathlib import Path

from tools.build_tools import air_sdk, java_binary
from tools.puppet_review.swf import tags

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TYPES = "com.ankamagames.tiphon.types"


def symbols(n):
    raw = (ROOT / f"assets/sprites/skins/{n}.swl").read_bytes()
    p = 10
    for _ in range(int.from_bytes(raw[6:10], "big")):
        length = int.from_bytes(raw[p : p + 2], "big")
        p += 2 + length
    assert raw[p : p + 3] == b"CWS"
    for _, kind, data in tags(zlib.decompress(raw[p + 8 :])):
        if kind != 76:
            continue
        pos = 2
        for _ in range(int.from_bytes(data[:2], "little")):
            end = data.index(b"\0", pos + 2)
            yield data[pos + 2 : end].decode()
            pos = end + 1


def build(names):
    """SWF with one empty class per symbol. Tinted groups are named colorGray."""
    sdk = air_sdk()
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)

        def compile(tool, *args):
            subprocess.run(
                [sdk / "bin" / tool, "-target-player=14.0", *args],
                cwd=work,
                check=True,
                env={
                    **os.environ,
                    "JAVA_HOME": str(Path(java_binary()).resolve().parents[1]),
                },
            )

        folder = work / "stub" / TYPES.replace(".", "/")
        folder.mkdir(parents=True)
        for kind, parent in (
            ("EquipmentSprite", "Sprite"),
            ("AdvancedColoredSprite", "MovieClip"),
        ):
            (folder / f"{kind}.as").write_text(
                f"package {TYPES} {{ import flash.display.{parent}; "
                f"public class {kind} extends {parent} {{}} }}\n"
            )
        compile(
            "compc",
            "-source-path",
            "stub",
            "-include-classes",
            f"{TYPES}.EquipmentSprite",
            f"{TYPES}.AdvancedColoredSprite",
            "-output",
            "stub.swc",
        )
        src = work / "src"
        src.mkdir()
        (src / "Player.as").write_text(
            "package {import flash.display.Sprite; public class Player extends Sprite {}}\n"
        )
        for name in names:
            if not name.isidentifier():
                raise ValueError(name)
            kind = (
                "AdvancedColoredSprite"
                if name.startswith("colorGray_")
                else "EquipmentSprite"
            )
            (src / f"{name}.as").write_text(
                f"package {{import {TYPES}.{kind}; "
                f"public dynamic class {name} extends {kind} {{}}}}"
            )
        compile(
            "mxmlc",
            "-swf-version=10",
            "-compiler.omit-trace-statements=true",
            "-compress=false",
            "-debug=false",
            "-optimize=true",
            "-default-frame-rate=25",
            "-external-library-path+=stub.swc",
            "-includes",
            *names,
            "-output",
            "player.swf",
            "src/Player.as",
        )
        return (work / "player.swf").read_bytes()
