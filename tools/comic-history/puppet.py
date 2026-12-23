"""puppet.py — paper puppets for the comic-history renderer.

A puppet is built from the parts extract.py cut out of a part sheet
(OUT_DIR/index.json). Parts turn about brass pins (2D forward kinematics);
an arm that points reaches its target with two-bone IK. Every part throws a small
3-4 px shadow on the parts under it; render.py adds the larger cast shadow on
the map. Poses are sampled on twos by render.py and move with spring overshoot
(STYLE.md section 5).

Acts: stand, point (front arm reaches a target), cheer, angry (wind-up and
tremble), shock, shrug, slump. An entering puppet hops in from the side it
faces away from; a leaving one hops out.
"""
import json
import math
import os

import numpy as np

from PIL import Image, ImageDraw, ImageFilter, ImageOps

BRASS = (217, 177, 88)
INK = (43, 34, 25)
ACTS = ('stand', 'point', 'cheer', 'angry', 'shock', 'shrug', 'slump', 'worry', 'run', 'walk')
FLAT_HEAD = 1.16      # drawn characters get a slightly bigger head: faces read on a phone
HEAD_FOR = {'stand': 'calm', 'point': 'calm', 'cheer': 'happy', 'angry': 'angry', 'shock': 'shocked',
            'shrug': 'calm', 'slump': 'shocked', 'worry': 'worried', 'run': 'shocked', 'walk': 'calm'}


def rot(v, deg):
    """Rotate a vector the way PIL's Image.rotate turns pixels (counter-clockwise on screen, y down)."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c + v[1] * s, -v[0] * s + v[1] * c)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def bone_angle(d):
    """Rotation that turns a part hanging straight down to point along d."""
    return math.degrees(math.atan2(d[0], d[1]))


def has_rig(parts_dir):
    path = os.path.join(parts_dir, 'index.json')
    if not os.path.exists(path):
        return False
    return not json.load(open(path)).get('missing')


BROW = 0.24          # where an open helmet's rim sits, from crown (0) to neck (1)


def dome_of(hat):
    """The part of an open helmet above its rim, which is worn in front of the head."""
    img = hat.img.copy()
    cut = hat.pins['brow'][1]
    a = np.asarray(img.split()[3]).astype(np.float32)
    ys = np.arange(a.shape[0], dtype=np.float32)[:, None]
    fade = np.clip((cut - ys) / 3.0 + 0.5, 0, 1)         # a 3 px soft edge at the rim
    img.putalpha(Image.fromarray((a * fade).astype(np.uint8)))
    return Part(img, dict(hat.pins))


class Part:
    def __init__(self, img, pins):
        self.img = img
        self.pins = pins

    def scaled(self, k, mirror):
        img = self.img.resize((max(1, round(self.img.width * k)), max(1, round(self.img.height * k))), Image.BICUBIC)
        pins = {}
        for name, (x, y) in self.pins.items():
            x, y = x * k, y * k
            if mirror:
                x = img.width - x
                name = {'shoulder_l': 'shoulder_r', 'shoulder_r': 'shoulder_l', 'hip_l': 'hip_r', 'hip_r': 'hip_l'}.get(name, name)
            pins[name] = (x, y)
        return Part(ImageOps.mirror(img) if mirror else img, pins)


class Puppet:
    """One rigged puppet, height in pixels, facing 'right' or 'left'."""

    def __init__(self, parts_dir, height, facing='right'):
        index = json.load(open(os.path.join(parts_dir, 'index.json')))
        raw = {role: Part(Image.open(os.path.join(parts_dir, p['file'])).convert('RGBA'),
                          {k: tuple(v) for k, v in p['pins'].items()})
               for role, p in index['parts'].items()}
        head, torso, leg = raw['head_calm'], raw['torso'], raw['leg']
        natural = ((head.pins['neck'][1] - head.pins['crown'][1]) * 1.15
                   + (torso.pins['hip_l'][1] - torso.pins['neck'][1])
                   + (leg.pins['end'][1] - leg.pins['top'][1]))
        self.flat = bool(index.get('flat'))                  # drawn in code: no brass pins, bigger head
        self.head_scale = FLAT_HEAD if self.flat else 1.0
        self.limbs = index.get('limbs') if self.flat else None    # soft limbs drawn here instead of rigid parts
        natural += (head.pins['neck'][1] - head.pins['crown'][1]) * 1.15 * (self.head_scale - 1)
        self.k = height / natural
        mirror = facing == 'left'
        self.p = {role: part.scaled(self.k, mirror) for role, part in raw.items()}
        self.height = height
        self.facing = facing
        P = self.p
        self.L1 = math.dist(P['upper_arm'].pins['top'], P['upper_arm'].pins['end'])
        self.L2 = math.dist(P['forearm'].pins['top'], P['forearm'].pins['end'])
        self.leg_len = P['leg'].pins['end'][1] - P['leg'].pins['top'][1]
        hl, hr = P['torso'].pins['hip_l'], P['torso'].pins['hip_r']
        self.hip = ((hl[0] + hr[0]) / 2, (hl[1] + hr[1]) / 2)
        self.cw, self.ch = int(height * 2.2), int(height * 2.2)
        self.root = (self.cw / 2, self.ch - self.leg_len - height * 0.1)
        self.sign = 1 if facing == 'right' else -1      # front arm is the one on the facing side
        hat, self.dome = P.get('hat'), None
        if hat is not None and 'brow' in hat.pins:
            self.dome = dome_of(hat)

    # ------------------------------------------------------------------ drawing
    def place(self, canvas, part, pin, joint, angle, scale=1.0):
        """Paste part so that its pin lands on joint, turned by angle; with a 3-4 px shadow."""
        img = part.img
        px, py = part.pins[pin]
        if scale != 1.0:
            img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.BICUBIC)
            px, py = px * scale, py * scale
        c = (img.width / 2, img.height / 2)
        r = img.rotate(angle, expand=True, resample=Image.BICUBIC) if angle else img
        v = rot((px - c[0], py - c[1]), angle)
        x, y = joint[0] - (r.width / 2 + v[0]), joint[1] - (r.height / 2 + v[1])
        alpha = r.split()[3]
        off = max(2, round(self.height * 0.011))
        sh = alpha.filter(ImageFilter.GaussianBlur(off * 0.6)).point(lambda a: int(a * 0.32))
        canvas.paste((40, 30, 22), (round(x + off), round(y + off)), sh)
        canvas.paste(r, (round(x), round(y)), alpha)

    def joint_of(self, part, pin, joint, angle, other, scale=1.0):
        """Where another pin of a placed part ends up."""
        a, b = part.pins[pin], part.pins[other]
        return add(joint, rot(((b[0] - a[0]) * scale, (b[1] - a[1]) * scale), angle))

    def brass(self, d, at):
        if self.flat:
            return
        r = max(3, self.height * 0.017)
        d.ellipse((at[0] - r, at[1] - r, at[0] + r, at[1] + r), fill=BRASS, outline=INK, width=max(1, round(r * 0.35)))
        d.ellipse((at[0] - r * 0.3, at[1] - r * 0.3, at[0] + r * 0.3, at[1] + r * 0.3), fill=INK)

    def noodle(self, canvas, pts, widths_from, shadow=True):
        """One soft limb. pts = (start, joint, end): a curve that passes through the joint, with one ink outline.
        widths_from: [(from_t, colour, width_px)] painted in order, so a sleeve, cuff or boot follows the bend."""
        a, j, b = pts
        c = (2 * j[0] - (a[0] + b[0]) / 2, 2 * j[1] - (a[1] + b[1]) / 2)      # control point: the curve goes through j
        c = (c[0] * 0.8 + j[0] * 0.2, c[1] * 0.8 + j[1] * 0.2)
        curve = [((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0],
                  (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1]) for t in (i / 24 for i in range(25))]
        width = max(w for _, _, w in widths_from)
        ow = max(2, round(self.height * 0.0085))
        pad = width + ow * 3
        x0, y0 = math.floor(min(p[0] for p in curve) - pad), math.floor(min(p[1] for p in curve) - pad)
        x1, y1 = math.ceil(max(p[0] for p in curve) + pad), math.ceil(max(p[1] for p in curve) + pad)
        layer = Image.new('RGBA', ((x1 - x0) * 2, (y1 - y0) * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)

        def path(points, fill, w):
            """A round brush pressed along the curve: smooth on the bends, no notches."""
            r = w                                             # the layer is twice the size: radius = the width
            for (ax, ay), (bx, by) in zip(points, points[1:]):
                n = max(1, int(math.dist((ax, ay), (bx, by)) * 2 / max(1.0, r * 0.2)))
                for i in range(n + 1):
                    x, y = (ax + (bx - ax) * i / n - x0) * 2, (ay + (by - ay) * i / n - y0) * 2
                    d.ellipse((x - r, y - r, x + r, y + r), fill=fill)

        path(curve, INK + (255,), width + 2 * ow)
        for start, colour, w in widths_from:
            path(curve[int(start * 24):], tuple(colour) + (255,), w)
        layer = layer.resize((x1 - x0, y1 - y0), Image.LANCZOS)
        if shadow:
            off = max(2, round(self.height * 0.011))
            sh = layer.split()[3].filter(ImageFilter.GaussianBlur(off * 0.6)).point(lambda v: int(v * 0.3))
            canvas.paste((40, 30, 22), (x0 + off, y0 + off), sh)
        canvas.paste(layer, (x0, y0), layer)

    def soft_arm(self, canvas, shoulder, upper, fore):
        L = self.limbs
        unit = self.height / 440.0
        elbow = add(shoulder, rot((0, self.L1), upper))
        hand = add(elbow, rot((0, self.L2 * 0.92), fore))
        parts = [(0.0, L['sleeve'], 30 * unit), (0.5, L['fore'], 27 * unit)]
        if L.get('cuff'):
            parts.append((0.91, L['cuff'], 29 * unit))
        self.noodle(canvas, (shoulder, elbow, hand), parts)
        d = ImageDraw.Draw(canvas)
        palm = add(hand, rot((0, 9 * unit), fore))
        ow = max(2, round(self.height * 0.0085))
        r = 15.5 * unit
        d.ellipse((palm[0] - r, palm[1] - r, palm[0] + r, palm[1] + r), fill=tuple(L['skin']), outline=INK, width=ow)
        thumb = add(palm, rot((self.sign * 13 * unit, -4 * unit), fore))
        t = 7 * unit
        d.ellipse((thumb[0] - t, thumb[1] - t, thumb[0] + t, thumb[1] + t), fill=tuple(L['skin']), outline=INK, width=ow)

    def soft_leg(self, canvas, hip, foot, bend):
        """Hip to ankle with a knee that bends forward; bend 0..1."""
        L = self.limbs
        unit = self.height / 440.0
        mid = ((hip[0] + foot[0]) / 2, (hip[1] + foot[1]) / 2)
        short = max(0.0, self.leg_len - math.dist(hip, foot))          # a lowered hip has to go somewhere: the knee
        knee = (mid[0] + self.sign * (short * 1.5 + bend * 26 * unit), mid[1])
        ankle = (foot[0], foot[1] - 9 * unit)
        parts = [(0.0, L['leg'], 29 * unit)]
        if L.get('lower'):
            parts.append((0.52, L['lower'], 30 * unit))
        self.noodle(canvas, (hip, knee, ankle), parts)
        d = ImageDraw.Draw(canvas)
        ow = max(2, round(self.height * 0.0085))
        x0, x1 = sorted((foot[0] - self.sign * 16 * unit, foot[0] + self.sign * 27 * unit))
        d.rounded_rectangle((x0, foot[1] - 20 * unit, x1, foot[1] + 4 * unit), 10 * unit, fill=tuple(L['shoe']), outline=INK, width=ow)

    def arm(self, canvas, d, shoulder, upper, fore):
        if self.limbs:
            self.soft_arm(canvas, shoulder, upper, fore)
            return
        P = self.p
        self.place(canvas, P['upper_arm'], 'top', shoulder, upper)
        elbow = self.joint_of(P['upper_arm'], 'top', shoulder, upper, 'end')
        self.place(canvas, P['forearm'], 'top', elbow, fore)
        self.brass(d, elbow)
        self.brass(d, shoulder)

    def ik(self, shoulder, target):
        """Two-bone IK: absolute angles of the upper arm and forearm reaching target."""
        d = sub(target, shoulder)
        dist = max(1e-3, min(math.hypot(*d), (self.L1 + self.L2) * 0.995))
        base = bone_angle(d)
        cosa = (self.L1 ** 2 + dist ** 2 - self.L2 ** 2) / (2 * self.L1 * dist)
        alpha = math.degrees(math.acos(max(-1, min(1, cosa))))
        best = None
        for sgn in (1, -1):
            up = base + sgn * alpha
            elbow = add(shoulder, rot((0, self.L1), up))
            if best is None or elbow[1] > best[2][1]:
                best = (up, sgn, elbow)
        up, _, elbow = best
        unit = sub(target, shoulder)
        n = math.hypot(*unit) or 1
        hand = add(shoulder, (unit[0] / n * dist, unit[1] / n * dist))
        return up, bone_angle(sub(hand, elbow))

    def draw(self, s):
        """Pose s -> (RGBA image, feet point in it). s holds lean, head, tilt, pop,
        arms {'front': (out, bend) or {'ik': (dx, dy)}, 'back': ...}, legs (l, r),
        lift (px up) and squash (1 = none). Arm angles open outwards from the body."""
        P = self.p
        canvas = Image.new('RGBA', (self.cw, self.ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(canvas)
        root = (self.root[0], self.root[1] - s.get('lift', 0))
        lean = s.get('lean', 0) * self.sign * -1       # positive lean = towards where the puppet faces
        stand = root                                   # where the feet are planted
        if self.limbs:                                 # weight shifts and bobs on bending knees; feet stay put
            root = (root[0] + s.get('sway', 0.0), root[1] + s.get('bob', 0.0))
        def on_torso(pin):                             # the torso hangs from the middle of its hips
            return add(root, rot(sub(P['torso'].pins[pin], self.hip), lean))
        hips = {k: on_torso(k) for k in ('hip_l', 'hip_r')}
        hl = hips['hip_l']
        joints = {k: on_torso(k) for k in ('neck', 'shoulder_l', 'shoulder_r')}
        front = 'shoulder_r' if self.facing == 'right' else 'shoulder_l'
        back = 'shoulder_l' if front == 'shoulder_r' else 'shoulder_r'
        out_sign = {'shoulder_r': 1, 'shoulder_l': -1}

        def arm_angles(which, spec):
            if isinstance(spec, dict) and 'ik' in spec:
                return self.ik(joints[which], add(root, spec['ik']))
            o, b = spec
            sg = out_sign[which]
            return lean + sg * o, lean + sg * (o + b)

        arms = s.get('arms', {})
        ba = arm_angles(back, arms.get('back', (12, 8)))
        self.arm(canvas, d, joints[back], *ba)
        legs = s.get('legs', (0, 0))
        if self.limbs:
            knees = s.get('knees', (0.0, 0.0))
            for hip, ang, bend in (('hip_l', legs[0], knees[0]), ('hip_r', legs[1], knees[1])):
                base = (stand[0] + rot(sub(P['torso'].pins[hip], self.hip), 0)[0], stand[1] + P['torso'].pins[hip][1] - self.hip[1])
                foot = add(base, rot((0, self.leg_len), ang))
                foot = (foot[0], min(foot[1] - bend * self.height * 0.05, base[1] + self.leg_len))
                self.soft_leg(canvas, hips[hip], foot, bend)
        else:
            for hip, ang in (('hip_l', legs[0]), ('hip_r', legs[1])):
                self.place(canvas, P['leg'], 'top', hips[hip], lean * 0.2 + ang)
        self.place(canvas, P['torso'], 'hip_l', hl, lean)
        for hip in hips.values():
            self.brass(d, hip)
        name = 'head_' + s.get('head', 'calm')
        extra = '_blink' if s.get('blink') else '_talk' if s.get('talk') else ''
        head = P.get(name + extra) or P.get(name) or P['head_calm']
        ha = lean - s.get('tilt', 0) * self.sign
        pop = s.get('pop', 1.0) * self.head_scale
        hat = P.get('hat')
        if hat is not None and 'brow' in hat.pins:
            # an open helmet: its inside and cheek guards go behind the head,
            # its dome in front, and it sits on the forehead, not the crown
            crown = self.joint_of(head, 'neck', joints['neck'], ha, 'crown', pop)
            neck = self.joint_of(head, 'neck', joints['neck'], ha, 'neck', pop)
            brow = (crown[0] + (neck[0] - crown[0]) * BROW, crown[1] + (neck[1] - crown[1]) * BROW - s.get('hat_jump', 0))
            self.place(canvas, hat, 'brow', brow, ha + s.get('hat_tilt', 0), pop)
            self.place(canvas, head, 'neck', joints['neck'], ha, pop)
            self.place(canvas, self.dome, 'brow', brow, ha + s.get('hat_tilt', 0), pop)
        else:
            self.place(canvas, head, 'neck', joints['neck'], ha, pop)
            if hat is not None:
                crown = self.joint_of(head, 'neck', joints['neck'], ha, 'crown', pop)
                crown = (crown[0], crown[1] - s.get('hat_jump', 0))
                self.place(canvas, hat, 'base', crown, ha + s.get('hat_tilt', 0), pop)
        self.brass(d, joints['neck'])
        fa = arm_angles(front, arms.get('front', (12, 8)))
        self.arm(canvas, d, joints[front], *fa)
        feet = (root[0], root[1] + self.leg_len + s.get('lift', 0))
        sq = s.get('squash', 1.0)
        if abs(sq - 1) > 0.005:
            nh = max(1, round(self.ch * sq))
            canvas = canvas.resize((self.cw, nh), Image.BICUBIC)
            feet = (feet[0], feet[1] * sq)
        box = canvas.getbbox() or (0, 0, 1, 1)
        return canvas.crop(box), (feet[0] - box[0], feet[1] - box[1])


# ---------------------------------------------------------------------- motion
def settle(u, freq=2.2, decay=10.0):
    """0 -> 1 with spring overshoot: a paper part swinging onto its pin."""
    if u <= 0:
        return 0.0
    return 1 - math.exp(-decay * u) * math.cos(freq * math.tau * u)


ARMS = {
    'stand': {'front': (10, 10), 'back': (10, 10)},
    'cheer': {'front': (150, 15), 'back': (150, 15)},
    'angry': {'front': (35, 115), 'back': (35, 115)},
    'shock': {'front': (70, -25), 'back': (70, -25)},
    'shrug': {'front': (40, 85), 'back': (40, 85)},
    'slump': {'front': (3, 3), 'back': (3, 3)},
    'worry': {'front': (45, 140), 'back': (16, 30)},
    'run': {'front': (60, 80), 'back': (60, 80)},
    'point': {'back': (35, -100)},          # back hand on the hip
}
LEAN = {'worry': 5, 'run': 13, 'stand': 0, 'cheer': -3, 'angry': -8, 'shock': -10, 'shrug': 0, 'slump': 12, 'point': 4}
TILT = {'worry': 7, 'run': -3, 'stand': 0, 'cheer': -6, 'angry': 4, 'shock': -8, 'shrug': 10, 'slump': 14, 'point': 3}


def act_pose(act, u, rest_hand, target):
    """Target pose of an act, u seconds after it began."""
    s = {'lean': LEAN.get(act, 0), 'tilt': TILT.get(act, 0), 'head': HEAD_FOR.get(act, 'calm'),
         'arms': dict(ARMS.get(act, ARMS['stand'])), 'legs': (0, 0), 'lift': 0.0}
    if act == 'point':
        s['arms']['front'] = {'ik': target if target is not None else rest_hand}
    if act == 'run':                         # arms pump and legs swing for as long as the act lasts
        k = math.sin(math.tau * 2.6 * u)
        s['arms'] = {'front': (20 + 55 * k, 85), 'back': (20 - 55 * k, 85)}
        s['legs'] = (34 * k, -34 * k)
        s['lift'] = 7.0 * abs(k)
        s['knees'] = (max(0.0, math.cos(math.tau * 2.6 * u)), max(0.0, -math.cos(math.tau * 2.6 * u)))
    if act == 'walk':                        # an easy gait: the lifted leg bends, the arms swing against it
        k, c = math.sin(math.tau * 1.7 * u), math.cos(math.tau * 1.7 * u)
        s['arms'] = {'front': (10 + 24 * k, 22), 'back': (10 - 24 * k, 22)}
        s['legs'] = (19 * k, -19 * k)
        s['knees'] = (0.8 * max(0.0, c), 0.8 * max(0.0, -c))
        s['lift'] = 3.0 * abs(c)
    if act == 'angry':                       # wind-up, then a tremble
        s['lean'] += 1.6 * math.sin(70 * u)
    if act == 'shrug':
        s['tilt'] = TILT['shrug'] * (1 if int(u * 1.5) % 2 == 0 else -1)
    return s


def blend(a, b, w):
    """Pose a -> b by weight w (w can pass 1 for overshoot)."""
    out = dict(b)
    for k in ('lean', 'tilt', 'lift'):
        out[k] = a.get(k, 0) + (b.get(k, 0) - a.get(k, 0)) * w
    out['legs'] = tuple(x + (y - x) * w for x, y in zip(a.get('legs', (0, 0)), b.get('legs', (0, 0))))
    arms = {}
    for side in ('front', 'back'):
        x, y = a['arms'].get(side, (10, 10)), b['arms'].get(side, (10, 10))
        if isinstance(x, dict) or isinstance(y, dict):
            px = x['ik'] if isinstance(x, dict) else None
            py = y['ik'] if isinstance(y, dict) else None
            if px is not None and py is not None:
                arms[side] = {'ik': (px[0] + (py[0] - px[0]) * w, px[1] + (py[1] - px[1]) * w)}
            else:
                arms[side] = y if w >= 0.5 else x
        else:
            arms[side] = tuple(p + (q - p) * w for p, q in zip(x, y))
    out['arms'] = arms
    out['head'] = b['head'] if w >= 0.25 else a['head']
    return out


def pose_at(acts, tp, height, rest_hand, enter=None, leave=None, travel=0.0, phase=0.0, talk=False):
    """The pose at paper time tp. acts: [(t, act, target)], sorted. enter: the time the
    puppet lands (it hops in over 0.8 s before). leave: when it hops away. travel: how far
    (px, signed) it hops from or to the side. Returns (pose, dx) where dx shifts the puppet."""
    k = 0
    for i, (t, _, _) in enumerate(acts):
        if tp >= t:
            k = i
    t0, act, target = acts[k]
    cur = act_pose(act, tp - t0, rest_hand, target)
    if k > 0:
        tprev, pact, ptarget = acts[k - 1]
        prev = act_pose(pact, t0 - tprev, rest_hand, ptarget)
        u = tp - t0
        if u < 0.9:
            cur = blend(prev, cur, settle(u))
        if pact != act and HEAD_FOR.get(pact) != HEAD_FOR.get(act) and u < 0.1:
            cur['pop'] = 1.09
    idle = 1.8 * math.sin(math.tau * 0.55 * tp)
    cur['lean'] = cur['lean'] + idle
    cur['squash'] = 1 + 0.009 * math.sin(math.tau * 0.45 * tp + phase)          # breathing
    cur['tilt'] = cur.get('tilt', 0) + 2.2 * math.sin(math.tau * 0.27 * tp + phase * 2)
    cur['blink'] = (tp + phase) % 2.7 < 0.14
    cur['talk'] = bool(talk) and int(tp * 7) % 2 == 0
    cur['sway'] = height * 0.010 * math.sin(math.tau * 0.21 * tp + phase)          # weight from one foot to the other
    cur['bob'] = height * 0.006 * (1 + math.sin(math.tau * 0.45 * tp + phase))
    if k > 0 and 0 <= tp - t0 < 0.45 and act != acts[k - 1][1]:                     # dip before a new pose
        cur['bob'] += height * 0.035 * math.sin(math.pi * (tp - t0) / 0.45)
    front = cur['arms'].get('front')
    if not isinstance(front, dict):
        swing = 16 * math.sin(math.tau * 1.3 * tp) if talk else 3.5 * math.sin(math.tau * 0.45 * tp + phase)
        cur['arms']['front'] = (front[0] + swing * 0.5, front[1] + swing)
    back = cur['arms'].get('back')
    if not isinstance(back, dict):
        cur['arms']['back'] = (back[0] + 3 * math.sin(math.tau * 0.45 * tp + phase + 1.4), back[1])
    dx = 0.0
    for start, direction in ((enter, -1), (leave, 1)):
        if start is None:
            continue
        u = (start - tp) / 0.8 if direction < 0 else (tp - start) / 0.8
        if 0 <= u < 1:                       # in the air: two hops
            hop = abs(math.sin(math.pi * 2 * u))
            cur['lift'] = height * 0.28 * hop
            cur['legs'] = (24 * math.sin(math.tau * 2 * u), -24 * math.sin(math.tau * 2 * u))
            cur['hat_jump'] = height * 0.05 * hop
            dx = travel * u
        elif direction < 0 and -0.6 < u < 0:  # just landed: squat with overshoot
            cur['squash'] = 1 - 0.13 * math.exp(-8 * -u) * math.cos(math.tau * 2.4 * -u)
    return cur, dx
