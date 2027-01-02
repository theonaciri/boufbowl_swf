# Stadium music

The original client expects its own music in most stadiums (`strategicMusics` and `resolutionMusics` in
`resources/stadiums.json`). None of those files was found. Ten loops were rebuilt from the sound of four filmed
matches: they are restorations, not the files of Ankama, and the site says so.

| File in `assets/sounds/music` | Heard in | Length | Known limits |
| --- | --- | --- | --- |
| `music_tactic_loop_01` to `03` | two matches in Cania | 30.72 s | mono; the fourth track of the list was never heard |
| `music_resolution_loop_01` | the same matches, and one in Brâkmar | 30.72 s | stereo from 3.5 to 25 s only; the last second may keep a trace of a voice |
| `music_resolution_loop_02`, `03` | the same matches | 15.36 s | |
| `8_bits_tactique_01` | one match in Wabbit 8-bit | 46.0 s | the last bar was never captured |
| `8_bits_tactique_02` | the same match | 48.0 s | |
| `8_bits_resolution_01` | the same match | 24.8 s | only two takes after 19 s; the real end is unknown |
| `8_bits_resolution_02` | the same match | 31.0 s | only two takes after 24 s |

`tuto_loop_01` looks original. The numbers 01 to 03 are a guess, except `8_bits_tactique_01`, which the client names
for the opening of the stadium. The match in Brâkmar plays the three resolution tracks of Cania, so nothing shows
what `brakmar_resolution_*` sounded like. Still wanted: the order phase of Brâkmar, and all the music of Kara, Bonta,
Frigost, the Forest and Saint-Ballotin, plus the resolutions of the Beach. The four filmed matches in Kara came
without sound.

## Method

- At each phase the client draws one track of the list and plays it from its start, in an endless loop, with a one
  second cross-fade (`ChooseMusicCommand`, `TracksCrossFader`).
- The same loop therefore returns many times in a match, while effects, clicks and voices fall at other moments. All
  the repetitions are aligned to the sample, then a robust average in time and frequency keeps what they share.
- The start of a loop is where the level of the track jumps from nothing in an uncut match. An edited video hides it.
- A hole of 50 to 90 ms at each turn is added by Flash when it repeats an MP3. It is not music, and it is removed.
- Nothing is composed or copied to fill a gap: a missing bar stays missing.
- Checks: tutorial music mixed with real effects, then cleaned, goes from 3.9 to 15.0 dB against the original. Two
  separate videos give the same three resolution tracks, with a correlation of 0.96 to 0.98.

## Adding a track

`tools/loop_mp3.py` encodes a loop so that its last frame runs straight into the first, in Flash, AIR and Ruffle:

```sh
python3 -m tools.loop_mp3 loop.wav assets/sounds/music/mexico_tactique_01.mp3
python3 -m tools.build_restoration_data
```

Use the name that `resources/stadiums.json` gives, and add a restored track to `VIDEO_RESTORATIONS` in
`tools/build_restoration_data.py`. A missing track falls back on the Cania track of the same phase, see
[performance notes](PERFORMANCE.md#missing-stadium-music).
