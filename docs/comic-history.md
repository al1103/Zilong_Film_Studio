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
4. Puppets (optional, see below): `sheets.py` gets a character sheet per side,
   `extract.py` cuts it into parts, `puppet.py` rigs and poses them.
5. `tools/comic-history/render.py`: PNG frames and `timeline.json`. Paper moves on
   twos (12 fps), the camera moves at 30 fps.
6. `tools/comic-history/audio.py`: score and foley from the timeline, ducked under the voice.
7. `tools/comic-history/loudness.sh`: brings the mix to -14 LUFS.
8. `grade.sh` with `STYLE=comic-history` (no exposure lift; the paper stays pale).
9. `tools/qa-video.mjs --style comic-history`: brightness is scored against the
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
| `puppet` | `side`, `where` (feet), `act`, `target`, `then`, `until`, `face`, `size`, `enter` |

## Puppets

Paper puppets in the STYLE.md section 7 sense: a head with four expressions, a hat,
a torso, arms and legs, each part a cut card turning on a brass pin. They hop onto
the map, act, and hop off. The repo draws none itself; each side's parts come from
one image, a *character sheet*.

Give a side a look in the brief:

```jsonc
"sides": {"A": {"name": "Rome", "instrument": "horn",
  "puppet": {"look": "a stout Roman legionary in a red wool tunic, a bronze helmet with a red crest"}}}
```

Then run with a Gemini key from Google AI Studio. The key is read from the
environment only; never put it in a brief or commit it:

```bash
export GEMINI_API_KEY=...                  # or GOOGLE_API_KEY
bash make-comic.sh examples/comic-history/cannae.json
```

| Variable | Meaning |
|---|---|
| `GEMINI_API_KEY` / `GOOGLE_API_KEY` | key for the Gemini image API (`x-goog-api-key`) |
| `GEMINI_IMAGE_MODEL` | image model, default `gemini-2.5-flash-image` |
| `PUPPET_SHEETS` | a folder with your own `A.png`, `B.png`, ... (and `A.roles.json`); used before Gemini |

What happens:

1. `sheets.py BRIEF SHEETS_DIR` writes `prompts.json` and, with a key, one sheet per
   puppet side: flat `#00FF00` background, top row four heads (calm, angry, happy,
   shocked), middle row hat and torso, bottom row upper arm, forearm with hand, leg
   with boot. A sheet already in `out/<name>-comic/sheets/` is kept; delete it or run
   `sheets.py --force` for a new one. Without a key it prints the missing sides and
   exits 0, and `prompts.json` can be pasted into any image app; save the result as
   `<side>.png` in `PUPPET_SHEETS`.
2. `extract.py SHEET OUT_DIR` keys the green away, cuts the pieces, gives each a
   cream card edge and finds the pins. `debug.png` numbers every piece. If a sheet
   is laid out differently, put `<side>.roles.json` beside it:
   `{"roles": {"torso": 5, "leg": 8}, "flip": [8]}`.
3. `render.py ... --puppets DIR` poses each rig per frame (two-bone arms, springs on
   twos, a head pop when the expression changes, cast shadow on the map).

A puppet event, times in seconds after the beat's voice starts:

```jsonc
{"do": "puppet", "side": "B", "where": [6.5, 31.2], "at": 0.6, "act": "cheer", "until": 9.2,
 "then": [{"at": 3.6, "act": "point", "target": [12.5, 42.0]}]}
```

Acts: `stand`, `point` (at `target`), `cheer`, `angry`, `shock`, `shrug`, `slump`.
`face` is `left` or `right` (default: toward the middle), `size` is the height in
pixels at 1080 wide (default 380), `enter: "none"` skips the hop. A side without a
rig has its puppet events left out, so a brief with puppets still renders without a
key, exactly as before.

Tested here: keying both greens, cutting and rigging a plain test sheet
(`test/fixtures/puppet_sheet.py`, for tests only) and every act. Not tested here:
a real Gemini sheet (no key in this environment); if its layout fools the role
guess, use `roles.json`.

## On GitHub Actions

`.github/workflows/comic-history.yml` renders a film on GitHub's runners, so the
Gemini key never leaves GitHub. Add it once as a repository secret named
`GEMINI_API_KEY` (Settings > Secrets and variables > Actions > New repository
secret). Without the secret the run still works and the film has no puppets.

```bash
gh workflow run comic-history.yml -f brief=examples/comic-history/hastings.json
gh workflow run comic-history.yml -f brief_json="$(cat my-brief.json)"   # a brief not in the repo
gh run list --workflow comic-history.yml --limit 1                      # get the run id
gh run watch <run-id>
gh run download <run-id>                                                # the artifact below
```

Or from the Actions tab: comic-history film > Run workflow. A 45 s film takes
about 10–15 minutes. The artifact `<name>-comic-history` (kept 30 days) holds the
MP4, a contact sheet (`<name>-contact.png`, every 30th frame), the character
sheets and prompts, each puppet's `debug.png` and `timeline.json`. The log says
only whether the key is set; GitHub masks the value.

## Limits

- Puppets need an image generator (Gemini key or your own sheets); without one
  the film has none, rather than code-drawn stand-ins.
- No speech bubbles; fonts are open stand-ins (`tools/comic-history/fonts/README.md`).
- Coastlines and borders are modern (Natural Earth); old borders are drawn as patches.

Examples: `examples/comic-history/cannae.json`, `hastings.json`, `midway.json`.
