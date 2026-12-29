# Ruffle nightly rendering audit — 2026-12-20

Update 2026-12-29: the bundled runtime is now `0.9.0-nightly.2026.12.29`. The built
site, connected to an isolated backend, played a CPU match through placement, orders,
3D resolution and acknowledgement to turn 2, with every workaround kept. The
primitives below were not tested again. New finding: some "overlay" children vanish
inside a `cacheAsBitmap` parent; see [canvas copies](BROWSER_BENCHMARK.md).

Runtime then: `0.9.0-nightly.2026.12.20`, previously October 31 (0.8.0).
[Official release](https://github.com/ruffle-rs/ruffle/releases/tag/nightly-2026-12-20).
The archive URL and verified SHA-256 are pinned in `vendor/ruffle/UPSTREAM.json`.

## Result: keep every workaround

Standalone SWFs tested each upstream primitive on both nightlies. The real
client was also compiled with the visual workarounds disabled, and compared.

| Upstream primitive | December 20 | Workaround |
| --- | --- | --- |
| `scale9Grid` (own graphics and child shapes) | Stored, not applied | Keep all skin repairs |
| `Matrix3D.pointAt` | Leaves the matrix unchanged | Keep explicit camera basis |
| `GraphicsTrianglePath.uvtData`, `drawTriangles` | UV and perspective ignored | Keep subdivision |
| `TextBlock.createTextLine` | Whole paragraph in one `TextLine` | Keep paragraph layout repair |
| `recreateTextLine` width | **Fixed**: narrower width now rewraps | Layout repair still needed |
| Class-level metadata in `describeType` | Omitted | Keep constructor names |

With workarounds disabled, chat and panel skins distort, the 3D view is mostly
black with a wrong camera, and chat paragraphs overlap by up to 73px (0.05px
with the repair). Tabs, slider, gauge and message popup were not individually
retested in widgets; they depend on the `scale9Grid` result above.

With workarounds enabled, the menu and settled match-end screens match October 31.
Other differences were animation timing and tooltips, which now fit their text.

Upstream `952362ec` paces browser frames steadily on 60/120Hz displays. Under
SwiftShader, undisturbed benchmark runs showed no measurable FPS regression;
hardware rendering was not measured.

The built site, proxied to an isolated backend, played a CPU match through
placement, orders, 3D resolution and acknowledgement to turn 2. The benchmark
also covered ten moving actors and brawl, throw and reception animations.

Evidence and scripts: `.local/ruffle-nightly-audit/2026-12-20/` (not in Git).
AIR SDK 51 emits ABC 47.16, which Ruffle rejects; `harness/abc46.py` converts it.

## Previous audit — 2026-10-31

Runtime then: `0.8.0-nightly.2026.10.31`, previously October 13.
[Official release](https://github.com/ruffle-rs/ruffle/releases/tag/nightly-2026-10-31).

### Comparison

A disposable SWF toggled only the browser rendering workarounds. Compared:
October 13 + patches, October 31 + patches, October 31 without the selected
workarounds. Actual game widgets, identical content and 1024×600 browser viewport;
default wgpu/WebGL renderer through Chromium/SwiftShader. Native rendering was
not inferred from the Ruffle result.

| Area | October 31 without the workaround | Decision |
| --- | --- | --- |
| Wrapped/bold chat | A 29.1px paragraph advances the following line by ~14.45px; 14.65px overlap | Keep paragraph layout repair |
| Chat clipping/scrolling | TLF underestimates wrapped content; viewport ratio and scroll extent are wrong | Keep explicit viewport and rendered-bound geometry |
| Scrollbar thumbs | Full-height thumb stretches its caps into long wedges | Keep fixed-cap thumb rendering |
| Chat/input backgrounds | Corners and borders stretch into angled shapes | Keep composed nine-slice artwork |
| Tournament tabs, four states | Corners stretch with button width | Keep frame-aware skin repair |
| Tooltip and message popup | Background and button corners distort | Keep skin/popup layout repairs |
| Time/progress gauge | Fill tested at 0, 25, 50, 75 and 100%; original outer frame still distorts | Keep shared skin repair |
| Slider track | Original rounded ends stretch into long pointed outlines | Keep vector track artwork |
| 3D camera | `Matrix3D.pointAt` leaves an identity matrix unchanged for a nontrivial position/target | Keep explicit camera basis |
| 3D texture triangles | UVT test samples geometric bitmap coordinates (red=160, green=80), ignoring supplied UVT mapping | Keep perspective subdivision/fills |

With repairs enabled, the complete control gallery and all four additional
progress screenshots were byte-identical between the two nightlies. Popup
screenshots were visually consistent; the background match clock differs.
Chat checks also exercised repeated appends, narrower resize, top/bottom scroll
and clearing programmatically. An additional mouse-drag trial in the reparented
diagnostic chat was inconclusive; it is not an interaction acceptance test.
Empty content returns viewport ratio 1. No page errors in the
three comparison runs. No rendering workaround was proven obsolete.

A separate full scripted 3D replay on October 31 rendered the resolution,
emitted the real client `ResolutionDoneMessage`, received the next `FIELD_STATE`
and finished at `MATCH_END`, without page errors. This fixture tests movement,
not combat or every stadium.

### Evidence and follow-up

Disposable sources, SWFs, screenshots and JSON measurements are under
`.local/ruffle-nightly-audit/`; they are deliberately excluded from Git.
`results.json` records the three-way comparison; `replay-result.json` records
3D completion. `features.json` holds the additional primitive/slider checks.
The shared preview's screenshot operation repeatedly timed out; captures were
completed using the local Playwright runner.

For future updates, repeat the comparison with the corresponding workaround
actually disabled. Successful rendering with a patch enabled cannot establish
that the upstream issue is fixed. Keep the native Flash/AIR paths unchanged.

Website delivery: `bun run build:website:quick`, then `bun run check:site`.
Ruffle assets have a new website revision; no game SWF or native package rebuild
is needed solely for this browser-runtime update.
