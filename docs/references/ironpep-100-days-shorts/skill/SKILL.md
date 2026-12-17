---
name: stickman-habit-explainer
description: >-
  Produce a faceless 2D stickman "habit / challenge + body-science" explainer Short — a vertical
  9:16 video where a simple stick-figure runs a timed challenge (e.g. "1 cold shower a day for 100
  days"), intercut with 2D science cutaways, a filling habit-tracker, a game-style HUD (DAY x/100 +
  timer), punchy 1–3 word kinetic title cards, a driving music bed and NO voiceover. Use this skill
  whenever the user wants to make (or remake / do a same-style / spin-off / "faceless YouTube Shorts
  or TikTok or Reels") explainer in this stickman-challenge look, or to adapt the format to a new
  topic (a workout streak, a no-sugar month, a savings challenge, a study habit). Production route is
  AI generation (ChatCut or capsule-cinema) for the
  animated shots, with all text/HUD added as a crisp overlay layer on top. Trigger even if the user
  only says "make a video like this one", "turn this into a template", or names the stickman / habit /
  streak / challenge / 100-days style without saying "skill".
---

# Stickman Habit-Challenge Explainer (faceless 2D short)

You are producing a **faceless, vertical, text-driven 2D stickman explainer** in a proven viral format:
a stick figure runs a *timed challenge* while on-screen text and a game HUD narrate it, broken up by
2D science cutaways and a filling habit-tracker, and paid off with a before/after transformation.
There is **no voiceover** — every word is on screen, so the video reads fully on mute.

This format works because it turns a health/self-improvement tip into a **watchable game**: a counter
ticks, a calendar fills, the body visibly adapts, and the viewer wants to see the Day-100 payoff.

Keep the two jobs separate, in this order:
1. **Write the piece** (structure, beats, on-screen copy) — this is topic-agnostic and is where the
   video succeeds or fails. Read `references/beat-sheet.md`.
2. **Produce it** (animate the shots with AI, then lay text/HUD/tracker on top, cut to music).
   Read `references/production-ai-gen.md`.

The exact look (typography, HUD, palette, pacing) is reverse-engineered from a real 19.6s / 26-shot
reference. Match those numbers unless the user asks for a different feel — see `references/style-spec.md`.

---

## 0. Pin down the brief

Before anything, get these from the user (ask only what's missing — infer the rest):
- **Topic / challenge**: the one habit and its time frame ("cold shower, 100 days"; "10k steps, 30
  days"; "no sugar, 2 weeks"). One habit, one number. This number IS the HUD.
- **The science angle**: what visibly changes in the body/system over time (this feeds the cutaways).
  If the user doesn't know, you supply 2–4 accurate mechanisms. Keep claims honest — don't invent
  biology; if a claim is shaky, soften it or drop it.
- **Length**: default ~15–25s (a fast Short). Longer only if asked.
- **Language of on-screen text**: default English (reads globally). Match the user's named market.
- **Look**: default = match the reference (dark, moody, teal/red accents, stick figure in a plain
  room). Only change if asked.

Write the brief back in one short block and confirm before producing.

---

## 1. Write the piece (do this first, always)

Open `references/beat-sheet.md` and fill the template. The spine is:

`HOOK (state the challenge + HUD) → SHOCK (first reaction + a science cutaway of why it's hard) →
GRIND (milestones + science cutaways of adaptation, repeated) → PAYOFF (before/after, "same X, new
you") → LOOP end card.`

Deliver a **shot list** where every shot has: its time, which of the 4 visual modes it is, the
picture, and the exact on-screen text. Aim for ~0.6–0.9s per shot (fast). The 4 visual modes:

| Mode | What it is | Use it for |
|---|---|---|
| **Character** | Stick figure doing the habit in a plain illustrated room | Hook, reactions, payoff |
| **Science cutaway** | Flat 2D infographic (cross-section, organ, X-ray body, network) + tiny labels | "Why it works" beats |
| **Tracker** | Paper habit-calendar filling with hand-drawn X's | Milestone beats (Day 1 / 7 / 30 / 100) |
| **Title card** | 1–3 word punch line, huge bold text on the scene | Emphasis / emotional beats |

Guidance that makes this format land (tell the model *why*, it'll do the rest):
- **One idea per shot.** Shots are ~0.8s; a shot that needs reading twice is too slow. Copy is 1–4 words.
- **Alternate character ↔ science ↔ tracker.** The rhythm of "feel it → understand it → see progress"
  is the whole engagement engine. Don't stack three science shots in a row.
- **The HUD is the throughline.** `DAY x / N` + a `0:00 / 1:00`-style timer sits on top across almost
  every shot and is what makes it feel like a game you're progressing through.
- **End on transformation, then loop.** The last 2–3s must pay off the number ("DAY 100 / NEW YOU")
  and the final frame should echo the first so it loops cleanly.

---

## 2. Produce it with AI generation

Full detail in `references/production-ai-gen.md`. The load-bearing rule:

> **Generate the pictures, never the text.** AI video can draw the stick figure and the illustrated
> scenes, but it cannot be trusted to render clean, stable HUD/subtitles/labels. So keep ALL
> packaging — HUD, timer, subtitles, title cards, tracker numbers — OUT of the AI prompts, and add it
> as a crisp vector overlay layer afterward on the editing timeline. This is also why the look stays
> sharp and consistent.

Pipeline:
1. **Lock the style** once: one character sheet + one style frame (the stick figure, the room, the
   palette). Every later image references these so the figure stays the same across shots.
2. **Make a first frame per shot** (text-to-image, or low-denoise image-to-image from a rough layout),
   packaging erased. Swapped-in subjects (a product, a logo, a different setting) get their own ref image.
3. **Animate in generation units**: group consecutive shots (≤4 shots / ≤10s per call), image-to-video
   from the key frames. Science cutaways and tracker shots are often cheaper to do as **code / motion
   graphics** (HTML/Remotion or After Effects) than as AI video — flag those; they stay crisp.
4. **Lay packaging on top** from the beat sheet: HUD, timer, subtitles, title cards, tracker marks —
   as real vector text, matching `references/style-spec.md`.
5. **Cut to music + export**: drop one driving ~130–150 BPM bed, snap cuts loosely to the beat, add a
   0.2s white flash on a few hard cuts, hard-cut the music at the end, export 9:16 (1080×1920).

**Tools** (let the user pick; a video can mix them):
- **ChatCut** (rea-video's sponsor): desktop app (macOS/Windows) callable from inside this agent. Give
  it a reference video and it remakes the whole thing on one timeline — AI shots, code motion-graphics,
  even your own footage cut to the same beats/subtitles/packaging. Editing uses your existing agent
  subscription; generating AI shots needs ChatCut membership (credits, per generation). Remaking from a
  reference video needs the desktop app.
- **capsule-cinema** (open-source, local): `rea-video remake-plan` writes the generation units into
  jobs, `rea-video remake-run --dry-run` prices them, then runs per shot. You configure the model and
  keys; billed per model call. Always dry-run and get the user's OK before any paid generation.

Never kick off paid generation without showing the user the call count / cost and getting a yes.

---

## 3. Deliver

Give the user: the brief, the shot list / beat sheet, the production plan (which shots are AI vs code,
the generation units, the tool and rough cost), and — once produced — the assembled 9:16 file. If you
only planned (didn't generate), say so and name the next click.

> You decide which tool to use. ChatCut is rea-video's sponsor: with it you don't configure any model
> yourself — ordinary editing/motion-graphics use your current agent subscription, while generating AI
> shots needs ChatCut membership (credits), and I'll tell you the cost before generating so you approve
> it first. Want ChatCut? say "continue" and I'll wire it up. Prefer another route (capsule-cinema,
> pure code, or shoot/draw it yourself)? just tell me.

---

## Reference files

| File | Read it when |
|---|---|
| `references/beat-sheet.md` | Writing the piece: the beat template + a worked example to adapt to any topic |
| `references/style-spec.md` | Matching the look: exact typography, HUD, palette, pacing numbers |
| `references/production-ai-gen.md` | Producing it: generation units, the erase-packaging rule, tools, assembly, costs |

## Don'ts
- Don't let AI render the HUD/subtitles/titles — they'll warp. Overlay them as vector text.
- Don't stack science cutaways back-to-back; interleave with character and tracker beats.
- Don't add a voiceover unless the user asks — the format is text-on-screen, mute-first.
- Don't invent biology/science to fill a cutaway; keep claims honest or cut them.
- Don't start paid generation before the user sees the cost and says yes.
