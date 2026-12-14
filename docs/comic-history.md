# Comic-history films

`make-comic.sh` turns a brief with a `comic` section into a finished vertical film
in the Lemo-Opuscar comic-history style (`shotcraft/lemo-opuscar/styles/comic-history/STYLE.md`):
a paper atlas on a desk, cut paper pasted on as the story moves, year tags,
stamps, big numbers, a pull back to the whole page at the end.

```bash
bash make-comic.sh examples/comic-history/midway.json out/midway.mp4
GRADE_PRESET=medium COMIC_WORKERS=4 bash make-comic.sh examples/comic-history/cannae.json
```

Needs python3 with numpy, scipy and Pillow, node and ffmpeg. Remotion and Blender
are not used. A 45 s film takes about 4 minutes on 4 cores.

## Steps

1. `tools/narrate-brief.mjs`: voice per beat; beats are stretched to fit the voice.
2. `chunkCaption`: 2–4 word captions per beat.
3. `tools/comic-history/region.py`: Natural Earth country shapes (public domain)
   cut to the atlas panels. Downloaded once to `out/cache/`, or pass `$NATURAL_EARTH`.
4. `tools/comic-history/render.py`: PNG frames and `timeline.json`. Paper moves on
   twos (12 fps), the camera moves at 30 fps.
5. `tools/comic-history/audio.py`: score and foley from the timeline, ducked under the voice.
6. `tools/comic-history/loudness.sh`: brings the mix to -14 LUFS.
7. `grade.sh` with `STYLE=comic-history` (no exposure lift; the paper stays pale).
8. `tools/qa-video.mjs --style comic-history`: brightness is scored against the
   paper band (`qa.brightness["comic-history"]` in `opuscraft.config.json`).

## Voice

Without `OPUSCRAFT_TTS_CMD` the voice is ffmpeg's flite. `make-comic.sh` picks
`OPUSCRAFT_FLITE_VOICE=rms` and `OPUSCRAFT_FLITE_TEMPO=1.36` (about 180 words a
minute). Any `OPUSCRAFT_TTS_CMD` from `docs/narration.md` works too and sounds
far better. A beat's `say` field is what the voice reads (`"nineteen forty two"`);
captions keep `narration`. Keep the same voice settings between runs, or beat
lengths change.

## Brief format

The brief is an ordinary brief (`name`, `beats[].narration`, `role`) plus `comic`.
Set `"brief": {"shot": 1}` so short beats are not padded.

```jsonc
"comic": {
  "sides": {"A": {"name": "Rome", "instrument": "horn"}, "B": {"name": "Carthage", "instrument": "drum"}},
  "credits": "What is debated or simplified.",
  "ending": {"do": "pullback", "at": -0.6, "hold": 0.5},
  "panels": [ ... ]
}
```

Each top-level beat adds `camera` and `events` (below).

Instruments: `tuba`, `reed`, `horn`, `drum`, `pipe`, `bell`.

### Panels

Laid out two to a row on the page. Every panel has `id`, `kind` (`atlas` or
`field`), `center` [lon, lat] and `spanDeg` (width in degrees). Optional:
`dark` (night or defeat grade), `compass` and `scaleBar` (screen px).
A panel with `copyOf` repeats another panel, with that panel's paper already pasted.

- **atlas**: `owners` {ADM0_A3: side}, `labels` [[text, size, [lon, lat]]],
  `towns` [[name, [lon, lat], "above"|"below"|"right"]]. Across the 180th meridian,
  write longitudes as 0..360 (Midway is 182.6).
- **field** (a battlefield drawn as a paper map): `rivers`, `woods`, `roads`
  {path, width}, `ridges` {path, slope}, `villages` [name, at, n], `farms`,
  `placeNames`, `water`.

### Camera

`{panel, enter: page|slide|drop|whip|stay, zoom: [z0, z1], focus: [[x, y], [x, y]]}`;
focus is a fraction of the panel.

### Events

Each has `do` and `at` (seconds after the beat's voice starts); optional `id`,
`until`, `side`, `big` (a drum roll before it).

| `do` | fields |
|---|---|
| `tag`, `slip` | `text` (year tag; small paper slip) |
| `number` | `text`, `sub`, `where` |
| `pin`, `stamp` | `text`, `where`, `size` |
| `title` | `text`, `sub`, `y` |
| `patch` | `poly`, `side`, `label`, `labelSize` |
| `band` | `path`, `widthKm`, `side`, `label` |
| `arrow` | `from`, `to`, `widthKm`, `side`, `advance`, `until` |
| `blot` | `where`, `radiusKm`, `colour` (`fire`, `smoke`, ...) |
| `cut`, `tear` | scissors along `poly`; tear `target` into `pieces` |
| `route` | `path`, `side`, `style` (`march` or `trail`) |
| `rain` | `until` |

## Limits

- No cut-out characters. The style wants hand-drawn puppets; without an image
  generator the repo draws none rather than code-drawn stand-ins.
- No speech bubbles; fonts are open stand-ins (`tools/comic-history/fonts/README.md`).
- Coastlines and borders are modern (Natural Earth); old borders are drawn as patches.

Examples: `examples/comic-history/cannae.json`, `hastings.json`, `midway.json`.
