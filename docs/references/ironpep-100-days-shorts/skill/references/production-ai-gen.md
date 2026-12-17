# Production — AI generation route

How to turn the beat sheet (`beat-sheet.md`) into the finished 9:16 file using AI generation for the
animated shots. Read `style-spec.md` for the look you're matching.

## The one rule that keeps it looking right

> **Generate the pictures, never the text.**

AI video can draw a stick figure and a flat illustrated room, but it will **warp HUD numbers,
subtitles, labels and title cards**, and it drifts the character between shots. So:
- Keep **all packaging out of the AI** — HUD, timer, subtitles, title cards, science labels, tracker
  marks. Erase any such text from reference frames before feeding them in.
- Add packaging **afterward** as a crisp vector overlay on the edit timeline (After Effects, Premiere,
  CapCut, Remotion, or ChatCut's timeline). This is also what keeps the look sharp and consistent.
- Lock the character **once** and reference it everywhere, so the stick figure stays the same person.

## Pipeline

### 1. Lock the style (once)
Make **one character sheet** (the stick figure: white body, black limbs, dot eyes, the X-ray variant)
and **one style frame** (the room + palette + lighting). Every later image references these. If the user
is swapping the subject (a product, a brand, a different setting), make a reference image for that too.

### 2. First frame per shot
For each shot in the beat sheet, create its **first frame** — composition + pose + which visual mode:
- **text-to-image** from a prompt that cites the character sheet + style frame, **or**
- **low-denoise image-to-image** from a rough layout / the reference frame (packaging erased).
Keep it clean and text-free. Save as `redrawn/shotNN.png`.

### 3. Group into generation units, then animate
Group **consecutive** shots into one image-to-video call where they fit:
- **≤4 shots** and **≤10s** per call; cut a long stretch at a scene change first.
- Feed **one key frame per shot** (fixes composition + look); swapped items get their own image.
- Let the model generate ambience; you'll replace/ignore any audio it makes.

Example unit table (mirror the beat sheet; trim generated clips to the real shot lengths):

| Unit | Shots | Time | Generate | Inputs |
|---|---|---|---|---|
| G1 | #1–#4 | 0.0–3.6s | multi-shot from key frames | 4 first-frames |
| G2 | #5–#6 | 3.6–5.4s | gen 4s, trim to 1.7s | 2 first-frames |
| …   | …     | …         | …                      | … |

**Cheaper/sharper as code, not AI:** science cutaways (cross-sections, X-ray, networks), the
tracker/calendar, and any pure kinetic-type card are usually better built as **motion graphics**
(HTML/Remotion or After Effects) than generated — they stay crisp and exact. Mark those shots "code"
in the plan and only send genuinely character-animated shots to AI video.

### 4. Lay packaging on top
From the beat sheet + `style-spec.md`, add on the timeline: persistent `DAY x / N` HUD, the timer /
total, subtitles (hard-in), punch title cards (huge red/white, hard-in), science labels, and the
red hand-drawn tracker X's. Real vector text only.

### 5. Edit to music + export
One ~130–150 BPM driving bed; snap cuts loosely to the beat; 0.2s white flash on a few hard cuts; hard-cut
the music at the end; echo the first frame on the last; export **1080×1920, 30 fps**.

## Tools (user picks; a video can mix them)

| Route | What it is | Good for | Cost / conditions |
|---|---|---|---|
| **ChatCut** (rea-video sponsor) | AI video editor, desktop (macOS/Windows) + web, callable from inside this agent | Remake a whole reference video on one timeline: AI shots, code motion-graphics, and your own footage cut to the same beats/subtitles/packaging | Sign in, no model config. Editing/motion-graphics use your existing agent subscription; generating AI shots needs ChatCut membership (credits). Remaking from a reference video needs the desktop app. |
| **capsule-cinema** (open-source, local) | Local per-shot generation pipeline; `rea-video remake-plan` writes the jobs, `remake-run` executes | Automated shot-by-shot AI generation wired straight from a rea-video breakdown | Local setup; you configure model + keys; billed per model call. Always `remake-run --dry-run` first and get the user's OK. |
| **Write code** | Have a strong coding model build the animation in HTML/Remotion or After Effects | Science cutaways, tracker, kinetic type, HUD — the crisp motion-graphics shots | Agent/model subscription; frameworks free (Remotion needs a license for companies); needs Node.js |
| **Do it yourself** | Draw/animate or shoot by hand, assemble on the timeline | Full creative control | No tool fee |

### Wiring from a rea-video breakdown
If you have a rea-video decomposition of a reference (`out/<name>/`):
- `rea-video plan out/<name>` — writes the remake plan (generation units, inputs) into the report's
  second part. Set intent in `out/<name>/remake/intent.yaml` first (model, what to swap).
- `rea-video remake out/<name>` — does what it can automatically, leaves the rest as placeholders with a
  per-shot `remake/status.md`; add produced clips to `remake/mine.json` and rerun.
- For capsule-cinema: `scripts/remake_reference.py prepare out/<name>` → `run <jobs.json> --dry-run`
  (paid: confirm with the user) → run.

## Cost gate
Never start paid generation before the user sees **how many calls / roughly how much** and says yes.
Show the dry-run numbers first, then wait for a clear "go".
