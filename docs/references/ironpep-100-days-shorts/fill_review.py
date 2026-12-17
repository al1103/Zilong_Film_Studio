import json, io

P = r"C:\Users\phamt\Downloads\rea-video-main\rea-video-main\out\snaptik\review_answers.json"
d = json.load(io.open(P, encoding="utf-8"))
d["by"] = "claude"

# Per-shot: (role, point, desc, extra_evidence, diagram)
# diagram=True -> add small code_render alt (infographic/particle look); else pure anim_2d
S = {
 1:("hook","Sets the challenge: one 1-minute cold shower a day","2D stickman stands under a running shower in a flat-illustrated bathroom; HUD shows Day 1, timer 0:00/1:00", False),
 2:("context","Commits to the 100-day timeframe","Same stickman/shower scene; big title 'FOR 100 DAYS'; HUD Day 1", False),
 3:("info","Explains the skin's cold receptors firing on contact","2D illustrated cross-section of skin with cold receptors; red/teal diagram, 'COLD SHOCK'", True),
 4:("emotion","Shows the body's shock reaction — a gasp","Stickman gasps, arms clenched, mouth open; title 'GASP'", False),
 5:("evidence","Blood vessels constrict under cold","2D illustrated blood-vessel cross-section with flowing cells; 'VESSELS SQUEEZE'", True),
 6:("context","Day 1 logged on the habit tracker","2D illustrated paper checklist page, hand drawing the first X; 'DAY 1'", False),
 7:("emotion","The reluctance to start — 'nope'","Stickman stands reluctant, eyes shut, in the bathroom; title 'NOPE'", False),
 8:("info","Forcing a slow, controlled breath","Stickman reaches toward the shower knob; title 'BREATHE'", False),
 9:("context","Doing it every single day","Stickman in shower, steady posture; title 'EVERY DAY'", False),
 10:("context","Day 7 — a week in","2D paper checklist with a row of X's; 'DAY 7'", False),
 11:("info","Cold triggers noradrenaline — wide awake","2D illustrated brain with glowing network/dots; 'WIDE AWAKE', label BRAIN - NORADRENALINE", True),
 12:("info","The body starts to adapt","Stickman shown as a 2D X-ray with glowing heart/lungs overlay in the shower; 'YOUR BODY / LEARNS'", False),
 13:("context","Day 30 milestone","2D paper checklist, month filled with X's; 'DAY 30'", False),
 14:("info","Breathing stays calm now","2D X-ray stickman, calm posture, heart/lungs glow; 'CALM BREATHING'", False),
 15:("evidence","Vessels reopen — a warm rush follows","2D illustrated vessel cross-section reopening, warm tones; 'WARM RUSH'", True),
 16:("turn","No hesitation stepping in anymore","Stickman confident, hand on hip in shower; 'NO HESITATION'", False),
 17:("context","Day 60","2D paper checklist two months of X's; 'DAY 60'", False),
 18:("conclusion","Calm even in the cold","Stickman relaxed, arms up, under shower; 'CALM IN THE COLD'", False),
 19:("evidence","The shock response itself shrinks","2D illustrated skin/receptor cross-section, reduced reaction; 'SHOCK SHRINKS'", True),
 20:("context","Day 100 — tracker complete","2D paper checklist fully marked with X's; 'DAY 100'", False),
 21:("context","Day 100 close-up, totals the time","Close-up of the completed checklist, '1:00 = 100 MIN'; 'DAY 100'", False),
 22:("info","100 minutes of cold, all added up","Stickman in shower, HUD TOTAL 99:57; '100 MINUTES OF COLD'", False),
 23:("info","Reinforces the 100-minute total","Stickman in shower, HUD TOTAL 100:00; '100 MINUTES OF COLD'", False),
 24:("conclusion","Same cold water, a changed response","Two stickman silhouettes (before dark / after light) side by side; 'SAME COLD'", False),
 25:("conclusion","A new, transformed you","Stickman stands renewed, arms open, in the bathroom; 'NEW YOU'", False),
 26:("cta","End card — loops back to Day 1","Stickman under shower, HUD resets to Day 1 0:00/1:00; clean end frame", False),
}

for sh in d["shots"]:
    n = int(sh["id"].split("_")[1])
    role, point, desc, diagram = S[n]
    if diagram:
        sh["label_probs"] = {"anim_2d": 0.82, "code_render": 0.15}
        ev = [
            {"what": "Flat vector infographic: clean illustrated cross-section/organ with stable lines and solid fills, elements animate on a frozen 2D plane — no 3D parallax, no sensor noise, no AI frame-drift", "where": "whole frame"},
            {"what": "Designer motion-graphic diagram (skin/vessels/brain/X-ray) built as a 2D animated infographic, not photographed or rendered in 3D", "where": "central diagram"},
        ]
    else:
        sh["label_probs"] = {"anim_2d": 0.9}
        ev = [
            {"what": "Flat 2D vector stickman character (rounded white body, dot eyes, simple limbs) with a hard drop-shadow on the tiled wall; lines and fills stay stable frame to frame — classic 2D/After-Effects animation, limited 'on twos' motion", "where": "character"},
            {"what": "Hand-authored illustrated bathroom backdrop stays locked behind the character with no 3D camera parallax; shower water is simple 2D white streaks — not live action, not 3D render, not AI video", "where": "background"},
        ]
    sh["evidence"] = ev
    sh["image_source"] = "anim_2d"
    sh["description"] = desc
    sh["narrative"] = {"role": role, "point": point}
    sh["embedded_assets"] = []   # no real user footage anywhere
    sh["ai_edits"] = []

# Top-level cast
d["cast"] = {
 "style": "Faceless 2D animated explainer in a stickman / line-art look: a flat white vector stick figure in a detailed illustrated bathroom, intercut with 2D motion-graphic science diagrams (skin, blood vessels, brain, X-ray body), a hand-drawn paper habit-tracker, and bold full-screen kinetic-typography title cards. Dark, moody palette with teal/red accents; a persistent game-like HUD (Day x/100, timer x/1:00).",
 "characters": [
   {"id":"A","name":"Stickman","kind":"2D vector stick figure","look":"Rounded white body, thin black limbs, small dot eyes, no face detail; sometimes shown as a cyan X-ray with glowing red heart/lungs","role":"The person taking the 100-day cold-shower challenge","voice":"none (no voiceover)","shots":["shot_001","shot_002","shot_004","shot_007","shot_008","shot_009","shot_012","shot_014","shot_016","shot_018","shot_022","shot_023","shot_024","shot_025","shot_026"]}
 ],
 "scenes": [
   {"id":"S1","where":"Illustrated bathroom / shower stall (tiled wall, overhead shower pipe, shelf, fire extinguisher, window)","when":"across 100 days","look":"flat 2D illustration, dim moody lighting, character drop-shadow on wall","shots":["shot_001","shot_002","shot_004","shot_007","shot_008","shot_009","shot_012","shot_014","shot_016","shot_018","shot_022","shot_023","shot_025","shot_026"]},
   {"id":"S2","where":"Science-diagram inserts (skin receptors, blood vessels, brain, X-ray body)","when":"cutaways","look":"2D motion-graphic infographics, red/teal on dark","shots":["shot_003","shot_005","shot_011","shot_015","shot_019"]},
   {"id":"S3","where":"Paper habit-tracker / calendar","when":"milestone beats","look":"illustrated notebook page, hand-drawn X marks","shots":["shot_006","shot_010","shot_013","shot_017","shot_020","shot_021"]}
 ],
 "props":[
   {"name":"Shower + HUD timer","note":"On-screen game-style HUD: Day x/100 and a 0:00–1:00 count","shots":["shot_001","shot_012","shot_022"]},
   {"name":"Habit-tracker page","note":"Hand-drawn checklist that fills with X's over the 100 days","shots":["shot_006","shot_020"]}
 ]
}

# Top-level story
d["story"] = {
 "summary": "A faceless 2D stickman explainer: taking one 1-minute cold shower a day for 100 days, and how the body adapts — from the initial cold shock to calm, 'same cold, new you'.",
 "hook": "Opens on the stickman under a cold shower with a game-like 'Day 1 / 0:00 /1:00' HUD and the title '1 MIN COLD SHOWER A DAY — FOR 100 DAYS', framing it as a challenge you can watch progress.",
 "highlights": [
   "Habit-streak HUD (Day x/100 + 1:00 timer) turns a health tip into a watchable game/challenge (0-20s)",
   "Alternating character beats with 2D science cutaways (skin receptors, vessels, brain, X-ray) makes the 'why it works' feel credible (2-15s)",
   "Punchy one- to two-word kinetic title cards (COLD SHOCK, GASP, WIDE AWAKE, NEW YOU) carry the whole narration with no voiceover — reads fully on mute",
   "Before/after payoff 'SAME COLD / NEW YOU' lands the transformation in the last 2s"
 ]
}

# Aspects: this is NOT live action, so lighting/camera are design notes, not a shoot
d["aspects"] = {
 "camera": {"setups":"n/a — fully 2D animated; 'camera' moves are 2D pans/pushes on illustrated layers","gear_guess":"No camera. Built in 2D animation software (After Effects-style) with illustrated/vector assets"},
 "lighting": {"lighting_overall":"Illustrated/painted lighting, not photographed: dim bathroom ambience with teal rim accents and glow on diagram/X-ray shots"},
 "grade": {"grade_overall":"Dark, moody, slightly desaturated with red + teal accents — part of the illustration, not a color grade of footage"},
 "editing": {"editing":"Fast cuts (~0.3-1s/shot) synced loosely to a 140 BPM music bed; jump cuts and short white flash transitions; HUD + kinetic titles drive pacing"},
 "format": {"format":"Vertical 9:16 faceless explainer / educational short (TikTok/Reels/Shorts), text-on-screen narration, no voiceover"}
}

# Packaging: all overlay text is styled kinetic typography / titles (keep as text overlays)
for t in d["packaging"]["text"]:
    t["kind"] = "styled_text"

json.dump(d, io.open(P,"w",encoding="utf-8"), ensure_ascii=False, indent=1)
print("written", P, "shots:", len(d["shots"]))
