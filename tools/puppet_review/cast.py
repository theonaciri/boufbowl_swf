"""Build the library of every generated player."""

import hashlib
import json
import os
import pickle
from multiprocessing import Pool
from pathlib import Path

from . import angles, native
from . import shapes as sw
from .build import build, symbols
from .measured import CACHE, player
from .tint import Tint

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
SKINS = ROOT / "assets/sprites/skins"
RETOUCHES = HERE / "retouches"
# Players drawn for this project. The website and the tests read this list.
MANIFEST = ROOT / "resources/fan_puppets.json"
ACTORS = {
    62: "Iop F", 72: "Osamodas F", 71: "Osamodas M", 102: "Sacrieur F", 101: "Sacrieur M",
    112: "Sadida F", 111: "Sadida M", 82: "Pandawa F", 81: "Pandawa M", 31: "Eniripsa M",
    22: "Ecaflip F", 21: "Ecaflip M", 122: "Sram F", 121: "Sram M", 52: "Féca F",
    51: "Féca M", 132: "Xélor F", 131: "Xélor M", 41: "Enutrof M", 501: "Kriss la Krass",
    505: "Goultard", 506: "Amalia", 509: "Ruel Stroud", 511: "Kabrok",
    516: "Jack Chaferton", 92: "Roublarde", 91: "Roublard M", 141: "Zobal M",
    142: "Zobal F", 151: "Zobal M, psychopathe", 152: "Zobal F, psychopathe", 161: "Zobal M, pleutre", 162: "Zobal F, pleutre",
    502: "Pita Smisse", 503: "Maude", 504: "Le Boufbowler Masqué", 507: "Miranda", 508: "Evangelyne", 510: "Chauchane",
    512: "Brumen Tinctorias", 513: "Comte Harebourg", 514: "Pan Diego", 515: "Ironman", 517: "Armand", 518: "Skunk",
}  # fmt: skip


def linked(names):
    """Compiled classes. Players with the same symbols share them."""
    source = (HERE / "build.py").read_bytes() + repr(names).encode()
    path = CACHE / f"classes-{hashlib.md5(source).hexdigest()[:12]}.pkl"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(f".{os.getpid()}")
        part.write_bytes(pickle.dumps(build(names)))
        part.replace(path)
    return pickle.loads(path.read_bytes())


def artwork(id, *, folder=CACHE):
    """Library of one player: head in every angle, then the parts of its class."""
    actor = player(id, folder)
    tint = Tint(id)
    heads = [n for n in symbols(11) if n.startswith(("tete_", "cheveux", "natte"))]
    limbs = native.names(id)

    def draw(name, cache):
        if name.startswith("tete_") and name.endswith("_3"):
            return actor.draw(name, cache, tint)
        if name.startswith(("tete_", "cheveux")):
            return angles.draw(id, name, cache)
        if name in limbs:
            return actor.wing() if id == 31 and name == "aile_3" else native.costume(id, name)  # fmt: skip
        # Hair belongs to the head symbols, except from behind.
        return []

    cache = {}
    parts = {name: draw(name, cache) for name in (*heads, *limbs)}
    colors = tint.palette()
    return (
        parts,
        {
            "name": ACTORS[id],
            "gender": 2 if actor.female else 1,
            "hair": colors.get("hair", "f5e78c"),
            "eyes": colors.get("eyes", "ffffff"),
            "skin": colors.get("skin", actor.skin()),
        },
    )


def encode(parts):
    return sw.package(
        parts, lambda name, cache: parts[name], lambda extra: linked((*parts, *extra))
    )


def package(id):
    parts, info = artwork(id)
    sheet = RETOUCHES / f"{id}.svg"
    if sheet.exists():
        from .faces import apply

        apply(sheet, sheet.read_bytes(), id, parts)
    return id, encode(parts), info


def make(selected=(), jobs=4):
    manifest = MANIFEST
    if unknown := set(selected).difference(ACTORS):
        raise ValueError(f"Unknown actor IDs: {sorted(unknown)}")
    meta = json.loads(manifest.read_text()) if selected else {}
    ids = [id for id in ACTORS if not selected or id in selected]
    with Pool(min(jobs, len(ids))) as pool:
        for id, raw, info in pool.imap(package, ids, 1):
            (SKINS / f"{id}.swl").write_bytes(raw)
            meta[str(id)] = info
            print(id, info["name"], len(raw), flush=True)
    order = {str(id): meta[str(id)] for id in ACTORS if str(id) in meta}
    manifest.write_text(json.dumps(order, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", type=int, nargs="*", help="Rebuild only these players")
    make(parser.parse_args().ids)
