# Boufbowl

Restored Flash client with a Python/SQLite backend and a Bun match simulator.
The game supports human and CPU matches, clubs, chat, tournaments, and replays.
The French website serves the browser client, downloads, and restoration tools.

## Start here

For code changes, start with the [focused code map](docs/CODE_MAP.md) and
[compact/native verification](docs/NATIVE_TESTING.md).

- [Build](docs/BUILD.md): prerequisites, desktop SWF, Android, packages, and checks.
- [Website](docs/WEBSITE.md): assets, portraits, video exports, and delivery.
- [Binary](docs/BINARY.md): find functions, export AS3/assets, and patch the SWF.
- [Server](docs/SERVER.md): configuration, accounts, administration, and backups.

## Build

Install the [system prerequisites](docs/BUILD.md#tools-and-inputs), then run from
the repository root:

```sh
bun run build                 # Game client and runtime files only
bun run build:website         # Static website and any missing website media
bun run build:website:quick   # Rebuild pages without refreshing website media
bun run serve:website         # Serve the built website at http://127.0.0.1:9900
```

Both commands find/download FFDec when needed. The game build does not render
website media or start Chromium. The website command reuses the game client,
preparing it first only if missing, and generates **`.local/website/dist/`**.
First website builds can take a long time; later builds automatically refresh changed media and reuse unchanged exports. For HTML, CSS, or JavaScript edits when the media is already generated, use `bun run build:website:quick`; it only compiles and copies the existing site inputs.
Serve that folder with a static web server; [Hosting](docs/HOSTING.md) explains
Nginx and the separate game API. No manual file copies or legal-page build needed.

Website media builds automatically share all available CPUs between independent
jobs. Use `--jobs N` to lower the ceiling. `bun run build:players` can package all
three platforms in parallel; see [Distribute players](docs/BUILD.md#distribute-players)
and [Parallel builds](docs/BUILD.md#parallel-builds) for SDK options.

For native desktop development (with Wine and the standalone Flash player):

```sh
bun run build
./play.sh --mode server
```

To connect the desktop client to that server:

```sh
./play.sh --mode server --server-url http://127.0.0.1:9900 --profile Alice
```

## Match replays

Every resolved turn is automatically recorded in the SQLite `turns` table with
its initial state, submitted orders, authoritative simulation result, rules
snapshot, and 3D resolution scenario. Replays are served via `POST /api/replay`
to match participants and registered spectators (unless blocked by a
participant). Active matches export a snapshot without audit seeds; completed
matches include full audit records and support deterministic verification.

- **In-game:** Open **Clubhouse → Community → History** (or **Community** from
  the match setup page), enter a match ID, and choose **Watch replay**,
  **Save replay** (`boufbowl-match-<id>.json`), or **Open replay file** to load
  a saved JSON replay. Leave any active match or spectate session first.
  Playback controls include **Pause / resume**, **Speed** (`0.5x`, `1x`, `2x`,
  `4x`), **Previous turn**, **Next turn**, and **Exit replay**.
- **CLI export and local playback:** See [Backup and replay](docs/SERVER.md#backup-and-replay):

```sh
python3 -m backend.manage --database /path/to/backend.sqlite replay <match_id> .local/match.json --verify
./play.sh --mode mock --scene-3d --fixture .local/match.json
```

## Preserved inputs

`bin/base/boufbowl-client-1.9.6.swf` is the required, previously patched build
input. Generated clients and media are ignored. The simulator bundle and
extracted protocol contracts remain because their external source trees are
absent from this checkout. Keep private keys, passwords, databases, and local
captures outside Git.

All 46 characters (28 class variants and 18 legends) have an animated body: five are
original, the other 41 are [generated](tools/puppet_review/README.md) for this project;
the Farmstead scenery is original and the eight other
stadiums are [rebuilt](tools/stadium_review/README.md) from period images. Character identities and class rules are retained.
Exact historical server odds and class powers were not recovered; the replacement
rules are configurable and experimental. This is an independent fan restoration.
