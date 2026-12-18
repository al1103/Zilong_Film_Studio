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
9. `tools/comic-history/kit.py`: the publishing kit beside the MP4: `<out>.srt`
   (captions as shown, for a voice you record yourself), `<out>.kit.md` (title,
   description, tags) and `<out>-thumb-1..3.png` (a frame with 2–4 big words).
10. `tools/qa-video.mjs --style comic-history --layout timeline.json --kit auto`:
   brightness against the paper band (`qa.brightness["comic-history"]` in
   `opuscraft.config.json`), length (43–65 s), the phone layout and the kit.
11. By default (`narration.noVoiceCut` in `opuscraft.config.json`; `NO_VOICE=0` skips it,
   `NO_VOICE=1` forces it): `audio.py --no-voice --no-music` mixes ambience, foley and hard
   SFX only, no music (owner 18/12, `delivery` in `opuscraft.config.json`; `DELIVER_MUSIC=1`
   puts the music back), still dipping where the lines go so your own voice sits on top,
   at -20 LUFS, and writes `<out>-no-voice.mp4` beside the narrated cut. The score is kept
   apart as `$WORK/music-stem.wav`. Pair it with `<out>.srt` and record
   the voice yourself.

## Made for phones (Shorts lessons)

The defaults follow the shared phone and packaging layer of `docs/retention-rules.md`:

- Captions are one line in a bigger box (56 px) at 74.5% of the height, above the
  title and buttons at the bottom.
- Map words are 1.2x bigger (never under 30 px) with a paper halo; towns and pins
  are bigger; country borders are thicker. A patch label shrinks to fit its patch.
- A colour key (each side's swatch and name) sits at the top right for the whole
  film. Turn it off with `"comic": {"legend": false}`.
- Numbers, stamps and the closing title are nudged, while they are read, to stay
  above the caption and left of the like/comment rail (`safeZone` in
  `shotcraft/retention-rules.json`). A pin whose card would run under the rail turns
  its card to the left (`"label": "left"` forces that). `"comic": {"safeZone": false}`
  turns the nudging off.
- `render.py ... --layout` writes `timeline.json` with a `layout` report and stops
  before drawing: cards still in the bottom zone or the rail, cards that cover each
  other, the smallest card text and the smallest puppet on screen. QA scores it.
- QA's **visual** score follows the picture layer of `docs/retention-rules.md`:
  every side an event names is declared in `comic.sides` (A to D, one fixed colour
  each), no event but a blot sets its own colour, every beat has an event, at most
  two number cards per beat, two big cards (number, title, stamp) land at least
  0.5 s apart, the twist beat changes the map (patch, arrow, band, route, tear or
  blot), no still stretch over 3 s, and at feed size (a third of the width) card
  text stays 10 px or more and the smallest puppet 60 px tall or more. The puppet
  sheets themselves stay as drawn.
- A `number` event takes `compare`, an everyday comparison drawn under the number
  (`"compare": "about a full Wembley Stadium"`). Every number from 1,000 up needs one.

### Publishing kit and series

```jsonc
"publish": {
  "title": "Six minutes at Midway",
  "description": "Two sentences.",
  "tags": ["midway", "ww2", "shorts"],
  "thumbnails": [{"text": "4 carriers vs 3"}, {"text": "From high above", "at": 30.5}, {"text": "The war turned"}]
},
"series": {"kind": "battle", "era": "modern", "subject": "Pacific War", "lang": "en"}
```

Thumbnails are frames from the hook, the twist and the payoff (or `at` seconds)
with 2–4 words in a big card; without `publish` the film's own number pairs and
stamps are used. A thumbnail text that mostly repeats the title is reported.
`node tools/series-check.mjs a.json b.json c.json` checks a run of briefs in
publishing order: no same subject, or same era and kind, back to back; no more
than two of a kind in a row; one language.

## Voice

Without `OPUSCRAFT_TTS_CMD` the voice is ffmpeg's flite. `make-comic.sh` picks
`OPUSCRAFT_FLITE_VOICE=rms` and, for Shorts, `OPUSCRAFT_FLITE_TEMPO=1.23` (about 185 words a
minute while talking). Any `OPUSCRAFT_TTS_CMD` from `docs/narration.md` works too and sounds
far better. A beat's `say` field is what the voice reads (`"nineteen forty two"`);
captions keep `narration`. Keep the same voice settings between runs, or beat
lengths change.

## Brief format

The brief is an ordinary brief (`name`, `genre`, `beats[].narration`, `role`; a `story` brief also has `premise` and `beats[].story` = `proof` / `human`, see `docs/retention-rules.md`) plus `comic`. `genre` is `history` (default), `story` or `longform` and picks the rules QA scores against. `"format": "long"` renders 1920x1080 for long-form films (`docs/longform.md`); the default is the 1080x1920 Short.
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

Laid out two to a row on the page. Every panel has `id`, `kind` (`atlas`,
`field` or `scene`), `center` [lon, lat] and `spanDeg` (width in degrees). Optional:
`dark` (night or defeat grade), `compass` and `scaleBar` (screen px).
A panel with `copyOf` repeats another panel, with that panel's paper already pasted.

- **atlas**: `owners` {ADM0_A3: side}, `labels` [[text, size, [lon, lat]]],
  `towns` [[name, [lon, lat], "above"|"below"|"right"]]. Across the 180th meridian,
  write longitudes as 0..360 (Midway is 182.6).
- **scene** (a flat stage for people, rooms and title cards; no `center`): positions are
  fractions of the panel. `image` (a backdrop the owner drew, looked up in `$BACKDROPS`),
  `horizon`, `indoor`, `sky`, `ground`, `props` [{kind: hill|water|wheat|bush|fence|desk|screen|shelf|window, at, w, h}].
  History sets (tools/comic-history/histprops.py): `wall`, `tower`, `ship`, `boat`, `tent`, `house`, `hill-town`, `ice`,
  `sea`, `chain`, `logs`, `cannon`, `sun`, `moon`, `fire`; added 18/12 (A4, batch 1): `stakes` (sharpened stakes in a river
  bed at low tide, tips in the air) and `stakes-hidden` (the same stakes under the high tide), `elephant`,
  `elephant-trumpet`, `elephant-back` (a war elephant standing, trumpeting, backing off; never hurt), `camel`, `altars`
  (a receding row of twelve plain stone altars, no fire or statues), `parasol` (a royal parasol with a small bird on top),
  `scale` / `scale-light` (a balance: gold against 25 / 22 silver coins), `headframe` (a mine winding tower with its engine
  house), `chimney` (a works chimney with smoke), `mountains` (a range of snow-capped peaks); `elephant` and `camel` face left, add `-r` to face right (`elephant-trumpet-r`).
  A prop may take `side` (its colour: the elephant's saddle cloth, the camel's bags, the parasol's silk) or `colour`.
  `split` {left: {label, sky, ground}, right: {...}} shows then | now side by side with a label on each half.
  The side key is shown on map panels only.
- **field** (a battlefield drawn as a paper map): `rivers`, `woods`, `roads`
  {path, width}, `ridges` {path, slope}, `villages` [name, at, n], `farms`,
  `placeNames`, `water`.

### Camera

`{panel, enter: punch|page|slide|drop|whip|cut|stay, zoom: [z0, z1], focus: [[x, y], [x, y]]}`;
focus is a fraction of the panel. `punch` (the default for beat 1 of a Short) starts already
inside the panel and pushes in for 0.45 s with a small shake, so frame 0 is a full, moving map
and never an empty page (docs/retention-rules.md, Khung mở đầu). Long films keep `page`.

### Music

`comic.music` picks the score under the comic beats; paper foley, side instruments and the
ducking under the voice stay the same:

| value | sound | for |
|---|---|---|
| `march` (default) | light comic march, bass on the beat, glockenspiel ticks | battles, borders, anything played for laughs |
| `mystery` | low D minor drone that swells, a soft heartbeat, sonar pings, far bells, a distant wash | curiosities, empty or quiet places (Point Nemo) |
| `pulse` | bright electronic loop: kick on the beat, off-beat hats, A minor bass arpeggio, a chord stab every two bars | science and number facts, the kinetic look |

Dark panels keep their low strings with either. To change only the music of a film already
rendered, set `"music"` in its `timeline.json`, run `audio.py` (and `--no-voice`) and
`loudness.sh` again, and copy the new audio onto the existing mp4 with ffmpeg; the picture
is not drawn again.

### Ambience and foley (18/12)

The delivered cut has no music, so each place gets its own bed. `comic.ambience` sets the default
and `beats[i].ambience` the bed of one beat: `room`, `river`, `sea`, `wind`, `gale`, `desert`, `rain`,
`storm`, `crowd`, `market`, `cheer`, `hall`, `fire`, `birds`, `night`, `mine`. `beats[i].foley` is a list of
`{"kind", "at", "until", "level"}` with times from the start of the beat, like events: `oars`, `hooves`,
`march`, `steps`, `coins`, `hammer`, `pick`, `quill`, `creak`, `splash`, `thunder`, `cheer`, `whoosh`,
`riser`, `boom`, `bell`, `ding`. With either field set, arrows whoosh, blots sound by colour and titles and
numbers land with a low thud. A brief without them mixes exactly as before. The no-voice cut is levelled
to −20 LUFS (true peak ≤ −1 dBTP) to leave room for the voice dubbed over it; the reference cut with
the machine voice is −14 LUFS.

Small-caps cards print digits as lining figures (the IM Fell small caps print old-style figures that read
as `8o`, `ı8ı6`); titles that do not fit at 56 px wrap to two lines; a slip or year tag on a pushed-in
camera moves in with the crop so it never sits off the top of the frame.

### Look: page (Lemo demo film)

Default for history briefs since 18/12 (owner's choice): a `genre: "history"` brief with no `comic.look` gets `comic.historyLook` from opuscraft.config.json (`"page"`); write `"look": "paper"` to keep the old look.
`"comic": {"look": "page"}` is the paper look as the Lemo comic-history demo film plays it
(shotcraft/lemo-opuscar/styles/comic-history/STYLE.md; demo "One Piece of Paper"): the same
map, cards and paper actions, but the story is told by two big characters bickering over the
land. Puppets are drawn 1.3× bigger, and the brief leans on `bubble` events (each side shouts
its claim: "MINE!", "MY TURN!") and ends on a `stack` climax (the land rising one layer per
change of hands). The stage rules (checkStage) stay as they are. Tested 18/12 on
`examples/comic-history/pheasant-island-page.json`: QA 12/12, sample in
pheasant-island/v2/. Only the style is recreated in code; no Lemo asset is copied.

### Look: kinetic

`comic.look` picks the picture: `"paper"` (default: the paper map, cards and puppets, all of
this page) or `"kinetic"`: big moving type and a live infographic on flat colour, for
science, numbers and everyday facts with no map. Same brief, narration, captions, sound,
kit (thumbnails in a heavy sans on an ink card) and QA (`--style kinetic`, brightness band
70-200); `tools/comic-history/kinetic.py` draws it in place of `region.py` and `render.py`,
so no map and no puppets. Example: `examples/comic-history/paper-fold-moon.json`.

- Each beat sets `"kinetic": {"bg": "yellow" | "blue" | "coral" | "green" | "purple" |
  "orange" | "ink" | "cream", "stage": "gauge" | "plain"}` and enters by `camera.enter`:
  `punch` (frame 0), `cut`, `slide` (colour wipe), `whip` (fast wipe); a `tear` event makes
  the old colour rip apart (the twist).
- Cards slam in one at a time: `stamp` (a word or two), `number` (a big figure, `compare`
  under it), `title`, `tag`. Over a gauge they share one slot above the stage; on a plain
  beat `"slot": "top"` or `"mid"` (default) lets two stand together.
- `"stage": "gauge"` shows a live quantity: the fold counter, a stack whose height is read
  out in everyday units, and `comic.marks` (`[{"text": "Everest", "h": 8849}]`, metres)
  sliding past as the camera zooms out three times at a step. `gauge` events move it:
  `{"do": "gauge", "to": 23, "at": 0.2, "until": 1.6}` (`"from"` restarts it). It is
  built for doubling (0.1 mm x 2^n); other quantities need a new stage in `kinetic.py`.
- `strip` is a paper strip that keeps getting longer, with a line under it.
- Everything sits in the phone's safe zone; the layout check in `timeline.json` covers it.
- Explainer props (genre `explainer`, see [explainer.md](explainer.md)): `prop` draws a coded
  object (`"prop": "phone" | "satellite" | "clock" | "earth"`, `x`, `y`, `size`, `label`,
  `bob`; a phone's `drift: {at, until}` slides its dot off the road and marks the true spot),
  `ring` sends waves from a point (`pulse`, or `grow` once to `r`), `beam` runs a dashed signal
  `from` → `to`, and `versus` puts two panels side by side (`left`/`right` `{label, result}`,
  `ahead` reveals the winner, whose result counts up). With `explainer.steps` a step rail at the
  top shows which numbered step the beat is on (`step` per beat). `tools/comic-history/props.py`
  draws the objects; example `examples/comic-history/gps-einstein.json`.
- Challenge pieces (genre `challenge`, see [challenge.md](challenge.md)): with `challenge` in the
  brief a HUD top left shows `DAY x/N` over the running count (`challenge.per` x day, in
  `challenge.unit`), counting up to each beat's `day` and back to day 1 in the closing pull back;
  `calendar` crosses days off a grid of N up to its `day` (milestone days outlined in gold);
  `curve` draws a line chart point by point (`points` `[x, y, "label"]`, `xRange`, `yRange`,
  `ticks`, `xLabel`, `yLabel`, `bands`; `settled` carries it into the next beat without a pop);
  `"prop": "pedometer"` is a phone showing a step counter (`count: {from, to, at, until, goal,
  unit}`). A beat's `tone` (`pain`, `mechanism`, `reward`) colours its captions red, cyan or gold.
  Example `examples/comic-history/steps-100-days.json`.

### Look: 3d

`"look": "3d"` renders the same gauge film as a real 3D scene in Blender
(`tools/comic-history/fold3d.py`, EEVEE): a sheet on a garden table that really folds (a hinged
flap up to fold 10), then a stack that grows past a coffee mug, a house, the Burj Khalifa,
Everest, the edge of space and the Moon while the camera pulls out in one continuous move,
with depth of field, sky turning to space, clouds and a glowing beam at the end. Captions,
cards, the fold counter, height readouts and landmark labels are composited on top by
`kinetic.py --plate`, so narration, captions, `.srt`, sound, kit and QA (`--style 3d`,
brightness 60-200) stay as in the kinetic look. Example:
`examples/comic-history/paper-fold-moon-3d.json`.

- Per beat, `"kinetic": {"set3d": "climb" | "desk" | "ribbon" | "orbit"}` picks the shot:
  `climb` (default; the stack and the pull-out), `desk` (close on a sheet straining at fold 7),
  `ribbon` (one fold-strip running off down the road), `orbit` (above the Moon, looking back
  down the beam to Earth). Entries are cuts or a short white flash; `slide`/`whip`/`tear` read
  as a flash.
- The world is real scale (metres, Earth radius 6371 km, Moon at 384,400 km); each frame
  scales it so the framed height is about one unit, which keeps EEVEE precise from 0.1 mm to
  the Moon. Past fold 31 the stack is drawn at least 9% as wide as it is tall (capped at
  500 km) and glows, or it would be thinner than a pixel.
- Speed: about 4 s a frame at 0.75 of 1080x1920 with 10 samples on 4 CPU cores (software GL),
  so a 50 s Short takes about 1.5 hours. `make-comic.sh` runs `BLENDER_JOBS` (default 2)
  Blender processes over halves of the film, `PLATE_SCALE` (0.75) and `PLATE_SAMPLES` (10)
  trade time for detail, and plates already on disk are kept (`PLATES_FRESH=1` starts over).
- Like the gauge, it is built for doubling paper; another subject needs its own scene script.

### Hook card

`comic.hook` puts a big card on frame 0 of a Short: `{"text": "Outnumbered. Still won.",
"sub": "optional second line", "until": 1.6}`, a plain string, or `false` to turn it off.
2 to 5 words, set in capitals at 96–150 px and centred at 40% of the height; it flies off at
`until` (default: 1.8 s, or just before beat 1's first number, title or stamp card). Without
`comic.hook` the card uses beat 1's first sentence when it has 5 words or fewer, else the
first thumbnail text, else the title. The march and a hit start at 0 s with it. The render
writes `layout.opening` in timeline.json, and QA scores **opening**.

### Events

Each has `do` and `at` (seconds after the beat's voice starts); optional `id`,
`until`, `side`, `big` (a drum roll before it). A card (`number`, `pin`, `stamp`,
`slip`, `title`, ...) with `until` lifts off the map at that time, so later cards can use its spot. A card on a panel the film comes back to stays there until its `until`, so give one to every card that should not be seen on the next visit.

| `do` | fields |
|---|---|
| `tag`, `slip` | `text` (year tag; small paper slip) |
| `number` | `text`, `sub`, `where`, `compare` |
| `pin`, `stamp` | `text`, `where`, `size`; a pin also `label` (`left`); a stamp also `light` (cream ink for a night or dark panel) |
| `title` | `text`, `sub`, `y` (a long `text` shrinks to fit the panel, 18/12) |
| `patch` | `poly`, `side`, `label`, `labelSize` |
| `band` | `path`, `widthKm`, `side`, `label` |
| `arrow` | `from`, `to`, `widthKm`, `side`, `advance`, `until` |
| `blot` | `where`, `radiusKm`, `colour` (`fire`, `smoke`, ...) |
| `cut`, `tear` | scissors along `poly`; tear `target` into `pieces` |
| `route` | `path`, `side`, `style` (`march` or `trail`) |
| `rain` | `until` |
| `puppet` | `side` or `who` (a `comic.cast` member), `where` (feet), `act`, `target`, `then`, `until`, `face`, `size`, `enter`; `close: true` fills the panel with the head and chest (a reaction or one person living the consequence) |
| `prop` | `object` (`letter`, `coin`, `cannonball`, `calendar`, `clock`, `hourglass`, `crate`, `key`), `text` (a letter's lines split by `/`, a coin's value, a calendar's `MONTH/DAY`, a clock's `9:00`), `where`, `size`, `side` |
| `counter` | `from`, `to`, `count` (seconds of ticking, default 1.6), `format` (`{:,.0f}`), `prefix`, `suffix`, `sub`, `compare`, `where`, `until` |
| `bubble` | `side` or `who` (the speaker: the latest puppet of that side on the panel), `text` (a short shout, 1–3 words), `size` (default 60), `where` (only without a speaker), `until`. An opaque speech card in a heavy face above the speaker's head, its tail to the mouth; it pops in and just goes. One bubble on screen at a time, upper half only |
| `stack` | `poly` (the land, map or panel coords), `layers` (sides in order, default `["A","B"]`), `every` (seconds between slabs, default 0.22), `lift` (px per layer, default 26). The land rises as a pile of paper slabs, one per change of hands, each in its side's colour: the "four layers, one lifetime" climax |

A puppet hops in 0.8 s before its `at` and hops out for 0.8 s after its `until`. If the same character stays on one panel across beats, keep one puppet event (its `until` and `then` times count from its own beat, so they may run past that beat) instead of ending it and starting a new one: two copies of the same face cross each other on screen otherwise (seen 18/12 in Constantinople and Diomede).

## Puppets

A side's puppet sheet is `<side>.png` (`A.png`). A long film with several characters a side lists
them in `comic.cast` ({`side`, `name`, `kind`: `bird` for an animal, `puppet.look`}); each gets its own
sheet `<name>.png` and puppet events pick one with `who`. Limb pieces must be cut straight across at the
joints (see `docs/puppet-sheet-guide.md`), or the arm grows when the pieces are joined.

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
   `<side>.png` in `PUPPET_SHEETS`. Working rule for this repo
   ([CLAUDE.md](../CLAUDE.md)): give the owner these prompts first, wait for the
   sheets, then render.
2. `extract.py SHEET OUT_DIR` keys the green away, cuts the pieces, gives each a
   cream card edge and finds the pins. `debug.png` numbers every piece. If a sheet
   is laid out differently, put `<side>.roles.json` beside it:
   `{"roles": {"torso": 5, "leg": 8}, "flip": [8]}`.
   An open-faced helmet (a dark lining band above a gap between cheek guards) gets a
   `brow` pin: the helmet is then drawn behind the head and only its dome in front,
   so the face shows. Closed hats are drawn over the head as before.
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
(`test/fixtures/puppet_sheet.py`, for tests only, `--open-hat` for a helmet) and every
act. Ten hand-made sheets (Waterloo, Cannae, Hastings, Midway) cut and pose correctly. Not tested here:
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
MP4, its `.srt`, `.kit.md` and three thumbnails, a contact sheet (`<name>-contact.png`, every 30th frame), the character
sheets and prompts, each puppet's `debug.png` and `timeline.json`. The log says
only whether the key is set; GitHub masks the value.

## Limits

- Puppets come from your own sheets first, then Gemini; for any side still without
  a rig, `comic.characters: "flat"` (the default since Dec 18, owner's choice
  "2D phẳng") draws a flat 2D character in code (`tools/comic-history/flatcast.py`):
  a coat in the side's colour, eyes with whites, a nose, one cel shade, and the
  dress of the story's time and place (owner, Dec 18: "vẽ nhân vật đẹp hơn ... dính
  liền với thực tế trong câu truyện"). Pick it in `puppet.flat`:
  - `outfit`: a period preset: baroque-noble, baroque-soldier, tricorne-soldier,
    napoleonic, kepi-soldier, ww1, roman, medieval, viking, king, queen, lady-1800s,
    civilian-1800s, gentleman-1900s, tudor, ottoman, sailor, arctic, hessian-grenadier
    (1776, mitre cap), townsfolk-1518, townswoman-1518 (veil), dai-viet-1288 (Trần, short
    hair, round-necked tunic, no armour), yuan-lamellar (cone helmet of iron plates with a plated
    neck guard, `lamellar-helmet`; laced `lamellar` armour over a thick coat), regency-official
    (1800-1820 tailcoat, cravat, top hat), mali-court-1300s (white cotton robe and turban),
    mamluk-1300s (qaba closed to the right, `collar: "crossover"`, belt, turban). Hats `mitre`,
    `veil` and `lamellar-helmet`, `armour: "lamellar"` (`armourColour`), `collar: "round"` and
    `"turbanTail": true` (a turban end down the chest, the Mali king's sign) can also be set by hand.
  - `figure`: a famous long-dead person from `tools/comic-history/figures.json`
    (louis-xiv, philip-iv, napoleon, washington, lincoln, julius-caesar,
    queen-victoria, henry-viii, mansa-musa), known by dress, hair and hat only.
  - Any single key overrides both: hat, hair, hairColour, beard, coat, coat2, vest,
    trim, coatLength, collar, lapels, epaulettes, crossbelt, sash, armour, cape,
    arms, cuffs, legs, legsColour, heel, feather, plume (full list in the
    script's docstring).
  When the story names a real ruler or general, use their figure; otherwise use the
  outfit of the side's army or people in that year. See every look at once with
  `python3 tools/comic-history/flatcast.py --gallery OUT_DIR`.
  Before and after: [docs/img/flat-figures-so-sanh-truoc-sau.jpg](img/flat-figures-so-sanh-truoc-sau.jpg);
  every outfit and figure: [docs/img/flat-figures-bo-trang-phuc-va-nhan-vat.jpg](img/flat-figures-bo-trang-phuc-va-nhan-vat.jpg).
  No portrait faces, no living or modern political people, no flags, badges or
  symbols. Old briefs (`hat`, `beard: true`, `cape`) still work.
- **Research before drawing** (owner 18/12: "mỗi lần vẽ về lịch sử thì phải tìm hiểu thông tin
  trên mạng trước khi vẽ"). Before any history character is drawn, look up on the web what the real
  people wore at that place and date (museum pages, portraits' catalogue notes, encyclopaedia pages),
  and the events and places too. Every look must point at what was read:
  - each figure in `figures.json` carries `sources` ([{url, says}]), and `unverified` for what no
    source settled;
  - each outfit has an `era` and `sources` in `tools/comic-history/outfit-sources.json`;
  - any key a brief sets itself (hat, coat, armour...) needs `puppet.flat.sources` in that brief, and a
    `notes` line where no source describes the side exactly.
  `python3 tools/comic-history/flatcast.py --check BRIEF` lists what is missing (exit 1); `make-comic.sh`
  stops when flatcast finds research missing (exit 3). Sides drawn from the owner's own sheets are not
  checked. The first check (18/12) corrected: Henry VIII and `tudor` had a ruff (Elizabethan, too late),
  Napoleon's usual coat is the green chasseur coat with a plain bicorne, Victoria's crown is the small
  silver-diamond one over a widow's cap, Philip IV's trim is gold with a golilla collar, Louis XIV holds
  his hat in Rigaud's portrait, legionaries wear mail, janissaries a white börk and a moustache only,
  and Lincoln's beard dates from November 1860. Old briefs cannae, hastings, midway and waterloo have
  puppets with only a `look` prompt and fail the check: research them before they render without sheets.
  `"characters": "none"` keeps the old rule (no sheet, no puppet).
- Gemini's free tier gives the image model no quota (HTTP 429, limit 0): the key's
  Google project needs billing on, or draw the sheets in another app.
- No speech bubbles; fonts are open stand-ins (`tools/comic-history/fonts/README.md`).
- Coastlines and borders are modern (Natural Earth); old borders are drawn as patches.

Examples: `examples/comic-history/cannae.json`, `hastings.json`, `midway.json`.
