"""Keep website-only previews and unused stadium sources out of game packages."""
import json
from pathlib import Path


def website_stadium_preview(filename):
    path = Path(filename)
    return (path.suffix.lower() == '.avif'
            and path.parent.parts[-3:] == ('assets', 'textures', 'stadiums'))


def unused_stadium_sources(root):
    """Paths, relative to root, of the stadium files that the game never opens.

    The drawings of the pitches are sources: every 3D stadium has its own copy, and
    the client holds the ones of the order phase. A stadium rebuilt in 3D
    (`generated_models`) no longer shows the `theme_*` model once made from its
    drawing; Git ignores those models, which stay in older checkouts.
    tools/website/build.mjs applies the same rule.
    """
    manifest = Path(root)/'resources/stadium_art.json'
    if not manifest.is_file():
        return frozenset()
    art = json.loads(manifest.read_text())
    rebuilt = art.get('generated_models', {})
    drawn = {theme for stadium, theme in art['stadiums'].items() if stadium not in rebuilt}
    return frozenset({texture['path'] for texture in art['textures'].values()}
                     | {f'assets/models/stadiums/theme_{theme}' for theme in art['textures'] if theme not in drawn})


def packaged_asset(root):
    """Predicate for the files of `assets/` and `resources/` that players need."""
    root = Path(root)
    unused = [root/path for path in unused_stadium_sources(root)]

    def included(filename):
        path = Path(filename)
        return not website_stadium_preview(path) and not any(path.is_relative_to(old) for old in unused)
    return included


def ignore_unpackaged_assets(root):
    """shutil.copytree ignore callback for the same files."""
    included = packaged_asset(root)
    return lambda directory, names: [name for name in names if not included(Path(directory)/name)]
