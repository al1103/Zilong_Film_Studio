"""Shot sizes and camera moves inside one drawn panel (owner 24/12: "góc cam các kiểu thì sao").

A beat's camera.shots cuts its panel into several framings:
  {"at": s, "size": "wide"|"medium"|"close"|"detail", "on": who|"all"|"geese"|"fire",
   "move": "push"|"pull"|"pan"|"tilt", "to": who (pan), "roll": degrees}
Geometry only: render.py hands in where the people and cards are, in panel pixels. A card or a
speaking head is never cut off: the frame widens until they sit inside the safe area.
"""
import math

ZOOM = {'wide': 1.0, 'medium': 1.35, 'close': 1.85, 'detail': 1.85}
MAX_ZOOM = 1.85                      # past this the drawing turns soft
MOVE = 0.07                          # how much a push or pull changes the size
SAFE = (0.05, 0.13, 0.95, 0.69)      # left, top, right, bottom of the screen a head or card must stay in
CARD_RIGHT = 0.87                    # cards also stay clear of the like/comment buttons
EYE = 0.42                           # where the middle of the subject sits, from the top


def union(boxes):
    boxes = [b for b in boxes if b]
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def body(x, feet, h, part):
    """A puppet's box by shot size: feet at (x, feet), h tall."""
    half, low = {'close': (0.24, 0.52), 'medium': (0.32, 0.3), 'wide': (0.35, -0.02), 'head': (0.25, 0.6),
                 'legs': (0.3, -0.02)}[part]
    top = 0.5 if part == 'legs' else 1.06
    return (x - h * half, feet - h * top, x + h * half, feet - h * low)


def roll_scale(roll, width, height):
    """How much wider the crop must be so a rolled frame has no empty corner."""
    a = math.radians(abs(roll))
    return math.cos(a) + max(height / width, width / height) * math.sin(a)


def fit(subject, heads, cards, zoom, pw, ph, aspect, roll=0.0, top=SAFE[1], others=()):
    """(centre x, centre y, view height) near `zoom` on `subject`, with `heads` and `cards` inside the safe area.
    `others` are the heads of people the shot is not about: they end up wholly in or wholly out of frame."""
    k = roll_scale(roll, aspect, 1.0)
    tallest = ph / k
    h = min(tallest, ph / min(MAX_ZOOM, max(1.0, zoom)))
    must = [(b, SAFE[2]) for b in heads] + [(b, CARD_RIGHT) for b in cards]
    while True:
        w = h * aspect
        sx, sy = (subject[0] + subject[2]) / 2, (subject[1] + subject[3]) / 2
        cx, cy = sx, sy + (0.5 - EYE) * h
        if must:
            x0 = max(b[2] - (right - 0.5) * w for b, right in must)     # smallest centre that keeps every right edge in
            x1 = min(b[0] + (0.5 - SAFE[0]) * w for b, _ in must)
            y0 = max(b[3] - (SAFE[3] - 0.5) * h for b, _ in must)
            y1 = min(b[1] + (0.5 - top) * h for b, _ in must)
            cx = min(max(cx, x0), x1) if x0 <= x1 else (x0 + x1) / 2
            cy = min(max(cy, y0), y1) if y0 <= y1 else (y0 + y1) / 2
        cx = min(max(cx, w * k / 2), pw - w * k / 2)
        cy = min(max(cy, h * k / 2), ph - h * k / 2)

        def halved(x):                           # someone else's face sliced by the side of the frame
            return [o for o in others if o[0] < x - w / 2 < o[2] or o[0] < x + w / 2 < o[2]]
        for o in halved(cx):
            for x in (o[2] + w / 2, o[0] - w / 2):                       # slide until that face is out of frame
                x = min(max(x, w * k / 2), pw - w * k / 2)
                if not halved(x) and all(x - w / 2 + w * SAFE[0] <= b[0] + 1 and b[2] <= x - w / 2 + w * right + 1 for b, right in must):
                    cx = x
                    break
        inside = all(cx - w / 2 + w * SAFE[0] <= b[0] + 1 and b[2] <= cx - w / 2 + w * right + 1
                     and cy - h / 2 + h * top <= b[1] + 1 and b[3] <= cy - h / 2 + h * SAFE[3] + 1 for b, right in must)
        if (inside and not halved(cx)) or h >= tallest - 0.5:
            return (cx, cy, h)
        h = min(tallest, h * 1.04)


def views(shot, subject, heads, cards, pw, ph, aspect, top=SAFE[1], other=None, others=()):
    """(start view, end view, roll) of one shot. `other` is (subject, heads) where a pan or tilt begins or ends."""
    size, move = shot.get('size', 'wide'), shot.get('move', 'push')
    zoom, roll = ZOOM.get(size, 1.0), float(shot.get('roll', 0))
    if roll:
        zoom = max(zoom, roll_scale(roll, aspect, 1.0))
    if move in ('pan', 'tilt') and other:
        a = fit(subject, heads, cards, zoom, pw, ph, aspect, roll, top)
        b = fit(other[0], other[1], cards, zoom, pw, ph, aspect, roll, top)
        h = max(a[2], b[2])                                              # one size the whole way across
        a = fit(subject, heads, cards, ph / h, pw, ph, aspect, roll, top)
        b = fit(other[0], other[1], cards, ph / h, pw, ph, aspect, roll, top)
        return (a, b, roll) if move == 'pan' else (b, a, roll)           # a tilt climbs from the legs to the face
    loose = fit(subject, heads, cards, zoom * (1 - MOVE), pw, ph, aspect, roll, top, others)
    tight = fit(subject, heads, cards, zoom * (1 + MOVE), pw, ph, aspect, roll, top, others)
    if loose[2] - tight[2] < loose[2] * 0.03:                            # already at a limit: still move a little
        h = tight[2] * 0.95
        if h >= ph / MAX_ZOOM and not cards:
            tight = (tight[0], tight[1], h)
    return (tight, loose, roll) if move == 'pull' else (loose, tight, roll)
