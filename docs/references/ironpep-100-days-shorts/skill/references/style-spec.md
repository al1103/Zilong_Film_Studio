# Style spec — match the look

All numbers are reverse-engineered from the reference (vertical 576×1024 source, 30 fps, 19.6s, 26
shots, 140 BPM). Produce/export at **1080×1920** (same 9:16). Match these unless the user wants a
different feel.

## Canvas & pacing
- **Aspect**: 9:16 vertical, export 1080×1920, 30 fps.
- **Length**: ~15–25s for a Short. The reference is 19.6s / 26 shots.
- **Shot length**: ~0.3–1.1s, **average ~0.8s**. Each shot has ~3 internal key moments (pose/label
  changes) — it's alive, not a held still.
- **Cuts**: hard jump cuts. A few hard cuts get a **0.2s white flash** transition. Cuts land *loosely*
  on the music beat (≈40% on-beat — enough to feel rhythmic, not metronomic).
- **End**: hard cut (picture and music stop at full level), final frame echoes the first (loops).

## Palette (dark, moody, high-contrast)
- **Background**: dim, desaturated interior (charcoal tiles / dark room), slight vignette.
- **Character**: flat **white** body, thin **black** limbs, small black dot eyes, a hard **drop shadow**
  on the wall behind it. X-ray variant: cyan body with a **red** glowing heart/lungs.
- **Accents**: **red** (alarm/shock/heat), **teal/cyan** (cold/calm/awake), warm **amber** (payoff/warmth).
- **Science cutaways**: red + teal on near-black; organs/vessels as clean flat shapes, not photoreal.

## Typography (the packaging layer — all crisp vector, never AI-rendered)

**Punch title cards** (the emotional hits — "COLD SHOCK.", "GASP.", "NOPE.", "NEW YOU."):
- Heavy condensed sans, ALL CAPS, usually ending in a period.
- **Huge**: ~90–160 px tall on a 1080-wide frame (≈8–15% of frame height).
- **Red fill + black outline** for alarm/heat; **white fill + black outline (often on a black box)** for
  statements. Enter **hard-in** (snap, no ease), exit hard-out. One title on screen at a time.

**Subtitles / narration lines** (lower/mid):
- Smaller sans, **black text with white outline** (or white with black outline on light scenes), ~1 line.
- Entrance mostly **hard-in** (≈80%), occasional **scale-pop** or **slide-in**. Keyword words highlighted
  in a contrasting fill.

**Science labels** (on the cutaways — "SKIN", "HEART", "LUNGS", "BRAIN · NORADRENALINE"):
- Tiny ALL-CAPS tags, white/black with thin outline, hard-in/hard-out, pinned to the diagram part.

## The HUD (the game layer — the signature element)
This is what makes it read as a challenge. Keep it on across almost every shot.
- **Day counter**: `DAY x / N` (e.g. `DAY 1 / 100`) — small, black text / white outline, top-left-ish,
  *persistent* across cuts (lay it once for its span, not per shot).
- **Timer**: a `0:00 / 1:00`-style count (current time in a **white-on-black box**, the `/ limit` in grey).
  On payoff beats it becomes a **total** (`TOTAL 100:00`, `= 100 MIN`).
- **Tracker marks**: hand-drawn red **X**'s filling a printed calendar grid; a red pen draws the newest one.
- Treat the HUD as diegetic game UI, not subtitles — consistent position, consistent style, every shot.

## Audio
- **One music bed**, driving/motivational, **~130–150 BPM** (reference ≈140, C major). No voiceover.
- **Hard-cut the music** at the end (don't fade).
- **SFX**: optional and minimal — a soft whoosh/impact on a few big title pops. The reference uses
  effectively none; don't over-SFX.
- **Source**: royalty-free — a stock library track matched by BPM/mood, or an AI-generated bed (e.g.
  Suno) in the same style. Confirm licensing before publishing.

## Quick QA before export
- [ ] HUD present and consistent on (almost) every shot?
- [ ] Copy is ≤4 words/shot and readable in <0.8s?
- [ ] Modes alternate (no 3 science shots in a row)?
- [ ] Payoff restates the number + a transformation line?
- [ ] Final frame echoes the first (loops)?
- [ ] All text is crisp vector (not warped AI text)?
- [ ] Music hard-cuts at the end; 9:16 1080×1920 export?
