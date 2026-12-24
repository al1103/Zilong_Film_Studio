#!/usr/bin/env python3
"""cast.py OUT_DIR — nhân vật 2D (nét dày, viền trắng) cho phim "2D trên map 3D" (tools/world25/).

Mỗi nhân vật ra nhiều PNG 640x900 nền trong: <tên>-<dáng>.png, dáng walk00..walk15, calm, blink, talk, shock, worry, happy, point.
Vẽ bằng code, không dùng ảnh ngoài. Chân đứng ở y=GROUND, tâm x=CX.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

K, W, H, CX, GROUND = 2, 640, 900, 310, 860
INK, WHITE = (40, 28, 38, 255), (255, 255, 255, 255)
FACES = ('calm', 'blink', 'talk', 'shock', 'worry', 'happy')


def rgb(c, f=1.0):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (255,)


def spline(pts, n=10, closed=True):
    out, m = [], len(pts)
    for i in range(m if closed else m - 1):
        p0, p1, p2, p3 = (pts[(i + k) % m] if closed else pts[max(0, min(m - 1, i + k))] for k in (-1, 0, 1, 2))
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    return out if closed else out + [pts[-1]]


class Pen:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.im = Image.new('RGBA', (w * K, h * K))
        self.d = ImageDraw.Draw(self.im)

    def dots(self, pts, w, c):
        q = [(x * K, y * K) for x, y in pts]
        self.d.line(q, fill=c, width=int(w * K), joint='curve')
        for x, y in q:
            r = w * K / 2
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=c)

    def limb(self, pts, w, c, o=8, bend=True):
        q = spline(pts, 8, closed=False) if bend and len(pts) > 2 else pts
        self.dots(q, w + 2 * o, INK)
        self.dots(q, w, c)

    def blob(self, pts, c, o=8, smooth=True, shade=None):
        q = spline(pts) if smooth else pts
        self.dots(q + q[:1], 2 * o, INK) if o else None
        self.d.polygon([(x * K, y * K) for x, y in q], fill=c)
        if shade:                                   # mảng tối phẳng: phần hình nằm bên trái đường x = shade
            m = Image.new('L', self.im.size)
            ImageDraw.Draw(m).polygon([(x * K, y * K) for x, y in q], fill=255)
            edge, dark = shade
            cut = Image.new('L', self.im.size)
            ImageDraw.Draw(cut).polygon([(0, 0), ((edge + 14) * K, 0), ((edge - 14) * K, self.h * K), (0, self.h * K)], fill=255)
            self.im.paste(Image.new('RGBA', self.im.size, dark), (0, 0), Image.composite(m, Image.new('L', m.size), cut))

    def oval(self, x, y, rx, ry, c, o=8):
        if o:
            self.d.ellipse(((x - rx - o) * K, (y - ry - o) * K, (x + rx + o) * K, (y + ry + o) * K), fill=INK)
        self.d.ellipse(((x - rx) * K, (y - ry) * K, (x + rx) * K, (y + ry) * K), fill=c)

    def line(self, pts, w=7, c=INK):
        self.dots(spline(pts, 6, closed=False) if len(pts) > 2 else pts, w, c)

    def save(self, path, flip=False):
        a = self.im.split()[3]
        g = a.filter(ImageFilter.GaussianBlur(7 * K / 2)).point(lambda v: 255 if v > 20 else 0).filter(ImageFilter.GaussianBlur(1.6))
        b = Image.new('RGBA', self.im.size, (255, 253, 246, 255))
        b.putalpha(g)
        b.alpha_composite(self.im)
        b = b.resize((self.w, self.h), Image.LANCZOS)
        (b.transpose(Image.FLIP_LEFT_RIGHT) if flip else b).save(path)


def face(p, x, y, mood, skin, beard=False, small=1.0):
    """Mặt nhìn chếch phải; (x, y) là tâm đầu."""
    s = small
    wide = mood == 'shock'
    for ex in (4, 64):
        cx, cy = x + ex * s, y + 6
        if mood == 'blink':
            p.line([(cx - 17, cy + 4), (cx, cy + 10), (cx + 17, cy + 4)], 7)
            continue
        if mood == 'happy':
            p.line([(cx - 17, cy + 8), (cx, cy - 8), (cx + 17, cy + 8)], 8)
            continue
        r = 25 if wide else 20
        p.oval(cx, cy, r, r * 1.28, WHITE, 4)
        q = 8 if wide else 12.5
        p.oval(cx + (1 if wide else 5), cy + 2, q, q * 1.25, INK, 0)
        p.oval(cx + (4 if wide else 9), cy - 4, 4.5, 5, WHITE, 0)
    lift = {'shock': -58, 'worry': -44, 'happy': -46}.get(mood, -38)
    tilt = {'worry': 10, 'shock': 6}.get(mood, -2)
    p.line([(x - 14 * s, y + lift + tilt), (x + 18 * s, y + lift)], 9)
    p.line([(x + 50 * s, y + lift), (x + 82 * s, y + lift + tilt)], 9)
    p.line([(x + 36 * s, y + 28), (x + 46 * s, y + 38), (x + 35 * s, y + 42)], 6)        # mũi
    if not beard:
        p.oval(x + 80 * s, y + 46, 13, 8, rgb((238, 138, 118)), 0)
        p.oval(x - 22 * s, y + 50, 15, 9, rgb((238, 138, 118)), 0)
    mx, my = x + 32 * s, y + 68
    if mood in ('shock', 'talk'):
        ry = 25 if mood == 'shock' else 15
        p.oval(mx, my + 4, 17 if mood == 'shock' else 20, ry, rgb((104, 28, 40)), 6)
        p.oval(mx, my + 4 + ry * .5, 10, ry * .38, rgb((226, 100, 96)), 0)
    elif mood == 'worry':
        p.line([(mx - 20, my + 8), (mx, my - 2), (mx + 20, my + 8)], 7)
    elif mood == 'happy':
        p.blob([(mx - 26, my - 6), (mx, my - 1), (mx + 26, my - 6), (mx + 16, my + 18), (mx, my + 23), (mx - 16, my + 18)], rgb((104, 28, 40)), 6)
    else:
        p.line([(mx - 18, my - 2), (mx, my + 6), (mx + 20, my - 4)], 7)


def leg(p, hip, a, bend, w, cloth, shoe, sole=None, L=108):
    k = (hip[0] + math.sin(a) * L, hip[1] + math.cos(a) * L)
    b = a - bend
    f = (k[0] + math.sin(b) * L, k[1] + math.cos(b) * L)
    p.limb([hip, k, f], w, cloth, bend=False)
    c, s = math.cos(b * .7), math.sin(b * .7)
    toe = (f[0] + 44 * c, f[1] + 12 - 44 * s)
    heel = (f[0] - 8 * c, f[1] + 12 + 8 * s)
    p.limb([heel, toe], 38, shoe)
    if sole:
        p.dots([(heel[0] + 14 * s, heel[1] + 15), (toe[0] + 14 * s, toe[1] + 15)], 9, sole)


SKIN = rgb((250, 204, 168))


def hero(out):
    hood, dark, jean, jean2, hair = rgb((246, 116, 40)), rgb((210, 84, 28)), rgb((66, 100, 164)), rgb((46, 72, 124)), rgb((84, 50, 38))

    def draw(name, mood='calm', ph=None, arm='phone'):
        p = Pen()
        walk = ph is not None
        s = math.sin(ph) if walk else 0
        bob = -8 * abs(math.sin(ph)) if walk else 0
        y = lambda v: v + bob
        flex = lambda q: max(0, math.sin(q + 1.9)) * 1.0 + .08
        hip = (302, y(632))
        # tay xa
        if arm == 'up':
            p.limb([(346, y(442)), (412, y(470)), (438, y(392))], 46, dark); p.oval(440, y(372), 23, 25, SKIN)
        else:
            a = .5 * s if walk else -.05
            e = (344 + math.sin(-a) * 76, y(442) + math.cos(a) * 76)
            p.limb([(344, y(442)), e, (e[0] + 20 - 26 * a, e[1] + 66)], 46, dark); p.oval(e[0] + 22 - 26 * a, e[1] + 82, 23, 24, SKIN)
        if walk:
            leg(p, (hip[0] + 14, hip[1]), -.5 * s, flex(ph + math.pi), 58, jean2, rgb((214, 214, 222)), rgb((178, 60, 52)))
        else:
            leg(p, (hip[0] + 34, hip[1]), .04, .04, 58, jean2, rgb((214, 214, 222)), rgb((178, 60, 52)))
        p.blob([(188, y(430)), (222, y(404)), (258, y(420)), (258, y(580)), (214, y(592)), (182, y(566))], rgb((66, 158, 146)), shade=(204, rgb((46, 122, 114))))
        p.blob([(190, y(498)), (228, y(494)), (230, y(556)), (192, y(552))], rgb((90, 186, 170)), 5)
        leg(p, (hip[0] - (6 if walk else 22), hip[1]), .5 * s if walk else -.02, flex(ph) if walk else .03, 58, jean, rgb((250, 250, 252)), rgb((226, 78, 62)))
        p.blob([(252, y(410)), (306, y(400)), (360, y(410)), (386, y(500)), (382, y(630)), (306, y(642)), (232, y(630)), (232, y(500))], hood, shade=(268, dark))
        p.blob([(290, y(548)), (330, y(542)), (372, y(548)), (380, y(606)), (330, y(612)), (282, y(606))], dark, 4)
        p.blob([(222, y(388)), (240, y(350)), (300, y(366)), (350, y(396)), (322, y(424)), (262, y(424))], dark)
        for x in (322, 346):
            p.line([(x, y(412)), (x + 3, y(462))], 6, rgb((255, 250, 240)))
        hx, hy = 306, 262 + bob * 1.25
        p.oval(hx + 6, hy + 4, 110, 114, SKIN)
        p.oval(hx - 64, hy + 22, 18, 24, SKIN, 7); p.line([(hx - 70, hy + 16), (hx - 60, hy + 24), (hx - 68, hy + 32)], 5, rgb((206, 142, 112)))
        p.blob([(hx - 62, hy - 4), (hx - 88, hy + 48), (hx - 116, hy + 10), (hx - 126, hy - 54), (hx - 92, hy - 118), (hx - 30, hy - 146), (hx + 26, hy - 136), (hx + 58, hy - 156),
                (hx + 84, hy - 122), (hx + 120, hy - 86), (hx + 124, hy - 30), (hx + 92, hy - 58), (hx + 54, hy - 44), (hx + 20, hy - 66), (hx - 18, hy - 40), (hx - 44, hy - 50)], hair,
               shade=(hx - 66, rgb((60, 34, 28))))
        p.line([(hx - 42, hy - 108), (hx + 4, hy - 122), (hx + 44, hy - 112)], 11, rgb((132, 84, 60)))
        face(p, hx + 8, hy + 6, mood, SKIN)
        # tay gần
        if arm == 'phone':
            h = (414, y(478) + (3 * math.sin(2 * ph) if walk else 0))
            p.limb([(284, y(452)), (322, y(540)), h], 50, hood)
            px, py = h[0] + 8, h[1] - 78
            p.blob([(px, py), (px + 54, py - 12), (px + 74, py + 82), (px + 20, py + 94)], rgb((34, 36, 50)), 6, smooth=False)
            p.blob([(px + 7, py + 7), (px + 48, py - 2), (px + 65, py + 75), (px + 24, py + 84)], rgb((120, 238, 255)), 0, smooth=False)
            p.oval(h[0] + 12, h[1] + 2, 25, 25, SKIN)
        elif arm == 'up':
            p.limb([(278, y(452)), (214, y(500)), (196, y(424))], 50, hood); p.oval(194, y(402), 24, 26, SKIN)
        elif arm == 'point':
            p.limb([(284, y(452)), (370, y(486)), (452, y(462))], 50, hood); p.limb([(478, y(458)), (512, y(450))], 18, SKIN, 7); p.oval(470, y(460), 25, 24, SKIN)
        elif arm == 'rat':                                            # cầm đuôi con chuột chết nhấc lên
            fur, tail = rgb((122, 104, 96)), rgb((226, 156, 150))
            p.limb([(284, y(452)), (372, y(478)), (452, y(396))], 50, hood)
            p.limb([(468, y(392)), (476, y(440)), (466, y(486))], 8, tail, 5)
            p.blob([(466, y(478)), (500, y(520)), (502, y(580)), (478, y(622)), (462, y(640)), (446, y(622)), (424, y(580)), (430, y(520))], fur, shade=(446, rgb(fur, .76)))
            for x, yy in ((432, 536), (500, 536), (430, 590), (502, 590)):
                p.limb([(x, y(yy)), (x + (-16 if x < 460 else 16), y(yy + 12))], 9, tail, 5)
            p.oval(438, y(604), 14, 13, tail, 6); p.oval(492, y(604), 14, 13, tail, 6)
            for x in (452, 478):
                p.line([(x - 6, y(600)), (x + 6, y(612))], 4); p.line([(x + 6, y(600)), (x - 6, y(612))], 4)
            p.oval(464, y(646), 7, 6, tail, 4)
            p.oval(458, y(384), 25, 25, SKIN)
        else:
            p.limb([(272, y(452)), (244, y(540)), (264, y(612))], 50, hood); p.oval(266, y(632), 24, 25, SKIN)
        p.save(f'{out}/hero-{name}.png')

    for i in range(16):
        draw(f'walk{i:02d}', ph=2 * math.pi * i / 16)
    for m in FACES:
        draw(m, m, arm='up' if m == 'shock' else 'phone')
        draw(f'{m}-free', m, arm='down')
    draw('point', 'talk', arm='point')
    draw('rat', 'worry', arm='rat')
    draw('rat-talk', 'talk', arm='rat')


def villager(out, name, tunic, hose, skin=SKIN, hair=None, beard=None, cover=None, dress=False, tool=None, apron=None, long_hair=False, cup=False):
    dark = rgb(tunic, .76)

    def draw(mood, pose=None):
        p = Pen()
        up = mood == 'shock' and not pose
        if long_hair:
            p.blob([(CX - 104, 250), (CX - 124, 380), (CX - 96, 486), (CX - 30, 470), (CX + 40, 476), (CX + 100, 488), (CX + 124, 380), (CX + 104, 250)], rgb(hair, .8))
        if tool:
            tx, top = 476, 150 if up else 196
            p.limb([(tx, top + 60), (tx - 14, GROUND - 6)], 13, rgb((146, 100, 60)), 6)
            if tool == 'fork':                                       # chĩa gỗ hai răng
                p.limb([(tx, top + 70), (tx - 22, top + 30), (tx - 24, top - 40)], 11, rgb((146, 100, 60)), 6)
                p.limb([(tx, top + 70), (tx + 22, top + 30), (tx + 24, top - 40)], 11, rgb((146, 100, 60)), 6)
        for x in (-32, 34):
            p.limb([(CX + x, 660), (CX + x, 812)], 48, hose); p.limb([(CX + x - 6, 836), (CX + x + 34, 838)], 36, rgb((96, 66, 48)))
        b, w = (816, 124) if dress else (706, 104)
        p.blob([(CX - 62, 412), (CX, 402), (CX + 62, 412), (CX + 82, 560), (CX + w, b - 14), (CX + w * .5, b), (CX, b - 6), (CX - w * .5, b), (CX - w, b - 14), (CX - 82, 560)], tunic, shade=(CX - 42, dark))
        if apron:
            p.blob([(CX - 50, 590), (CX + 58, 590), (CX + 76, 770), (CX + 6, 782), (CX - 62, 770)], apron, 5, shade=(CX - 34, rgb(apron, .86)))
        p.limb([(CX - 78, 578), (CX, 588), (CX + 78, 578)], 17, rgb((104, 70, 46)), 6)
        if apron:                                                     # túi thuốc và bó lá ở thắt lưng
            p.blob([(CX + 34, 596), (CX + 78, 596), (CX + 84, 650), (CX + 56, 664), (CX + 30, 650)], rgb((150, 104, 64)), 6)
            for a in (-12, 0, 12):
                p.limb([(CX - 48, 592), (CX - 50 + a, 640)], 9, rgb((104, 148, 70)), 4)
        far, near = [(CX - 58, 452), (CX - 104, 528), (CX - 92, 612)], [(CX + 60, 452), (CX + 106, 528), (CX + 92, 612)]
        if up:
            far, near = [(CX - 58, 452), (CX - 128, 476), (CX - 144, 396)], [(CX + 60, 452), (CX + 130, 476), (CX + 146, 396)]
        if tool:
            near = [(CX + 60, 452), (CX + 122, 540), (464, 508 if not up else 470)]
        if pose == 'reach':                                            # với tay về phía trước (vạch cổ, chỉ, dắt bò)
            near = [(CX - 20, 452), (CX + 76, 486), (CX + 170, 420)]
        if cup:
            near = [(CX + 60, 452), (CX + 70, 540), (CX - 6, 560)]
        for pts, c in ((far, dark), (near, tunic)):
            p.limb(pts, 46, c); e = pts[-1]; dy = -20 if up and not (tool and pts is near) else 16
            p.oval(e[0] + (6 if tool and pts is near else 0), e[1] + dy, 23, 25, skin)
        if cup:
            p.blob([(CX - 62, 520), (CX - 4, 520), (CX - 12, 584), (CX - 54, 584)], rgb((168, 116, 70)), 6, smooth=False)
            p.oval(CX - 33, 520, 28, 8, rgb((126, 200, 214)), 5)
        x, y = CX, 276
        if cover:
            p.blob([(x - 122, y + 92), (x - 136, y - 10), (x - 100, y - 104), (x, y - 150), (x + 100, y - 104), (x + 136, y - 10), (x + 122, y + 92), (x + 74, y + 142), (x, y + 156), (x - 74, y + 142)], cover, shade=(x - 84, rgb(cover, .82)))
        p.oval(x + 6, y, 100, 106, skin)
        if beard:
            p.blob([(x - 94, y + 8), (x - 84, y + 74), (x - 40, y + 124), (x + 14, y + 142), (x + 66, y + 118), (x + 102, y + 66), (x + 106, y + 8), (x + 70, y + 40), (x + 36, y + 34), (x - 20, y + 42)], beard, 7, shade=(x - 54, rgb(beard, .8)))
        if hair:
            p.blob([(x - 78, y - 6), (x - 98, y + 58), (x - 120, y + 20), (x - 122, y - 50), (x - 74, y - 120), (x + 6, y - 136), (x + 84, y - 112), (x + 120, y - 46), (x + 116, y + 14), (x + 92, y - 40), (x + 30, y - 58), (x - 30, y - 50)], hair, shade=(x - 70, rgb(hair, .78)))
        face(p, x + 4, y + 2, mood, skin, beard=bool(beard))
        p.save(f'{out}/{name}-{pose or mood}.png')

    for m in FACES:
        draw(m)
    draw('worry', 'reach')


def cow(out):
    """Bò nhìn ngang, đầu bên trái: calm, tail (nhấc đuôi), look (quay nhìn)."""
    w, h, g = 1000, 760, 726
    hide, patch, pink = rgb((248, 238, 222)), rgb((150, 84, 52)), rgb((240, 170, 158))

    def draw(pose):
        p = Pen(w, h)
        up = pose == 'tail'
        tail = [(842, 262), (916, 190), (932, 96), (896, 60)] if up else [(842, 262), (892, 330), (888, 450), (896, 520)]
        p.limb(tail, 16, hide, 7)
        t = tail[-1]
        p.blob([(t[0] - 20, t[1] - 22), (t[0] + 24, t[1] - 20), (t[0] + 22, t[1] + 34), (t[0] - 4, t[1] + 52), (t[0] - 26, t[1] + 26)], patch, 7)
        for x, c in ((372, .84), (790, .84), (300, 1), (720, 1)):
            p.limb([(x, 480), (x, g - 42)], 58, rgb(hide, c)); p.limb([(x - 8, g - 20), (x + 8, g - 20)], 36, rgb((92, 74, 66)))
        p.blob([(700, 520), (776, 520), (770, 572), (736, 590), (704, 570)], pink)
        p.blob([(236, 330), (288, 236), (450, 214), (640, 222), (800, 232), (862, 300), (856, 440), (790, 528), (560, 552), (340, 534), (246, 452)], hide)
        for q in ([(480, 226), (610, 224), (640, 320), (560, 392), (470, 330)], [(720, 260), (812, 262), (830, 372), (762, 432), (704, 356)], [(330, 420), (430, 408), (452, 500), (380, 520), (316, 488)]):
            p.blob(q, patch, 0)
        p.dots([(330, 532), (560, 549), (782, 526)], 9, rgb(hide, .84))
        dy = -26 if pose == 'look' else 0
        p.blob([(330, 270), (300, 420), (220, 430), (150, 350 + dy), (220, 230 + dy)], hide)                       # cổ
        p.limb([(150, 214 + dy), (128, 160 + dy)], 20, rgb((232, 214, 176)), 7); p.limb([(258, 210 + dy), (286, 160 + dy)], 20, rgb((232, 214, 176)), 7)
        p.blob([(118, 238 + dy), (52, 222 + dy), (40, 258 + dy), (108, 278 + dy)], patch); p.blob([(286, 236 + dy), (352, 222 + dy), (362, 258 + dy), (296, 278 + dy)], patch)
        p.blob([(122, 214 + dy), (204, 192 + dy), (284, 214 + dy), (290, 310 + dy), (262, 400 + dy), (204, 420 + dy), (146, 400 + dy), (116, 310 + dy)], hide)
        p.blob([(122, 218 + dy), (196, 198 + dy), (190, 300 + dy), (150, 330 + dy), (122, 300 + dy)], patch, 0)
        p.blob([(132, 368 + dy), (204, 348 + dy), (276, 368 + dy), (280, 424 + dy), (204, 452 + dy), (128, 424 + dy)], pink)
        for x in (172, 236):
            p.oval(x, 396 + dy, 9, 12, rgb((150, 74, 74)), 0)
            p.oval(x, 288 + dy, 21, 25, WHITE, 4); p.oval(x + 3, 292 + dy, 11, 14, INK, 0); p.oval(x + 7, 286 + dy, 4, 5, WHITE, 0)
        p.line([(180, 428 + dy), (204, 434 + dy), (228, 428 + dy)], 6)
        p.save(f'{out}/cow-{pose}.png')

    for q in ('calm', 'look', 'tail'):
        draw(q)


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    out = argv[1]
    os.makedirs(out, exist_ok=True)
    hero(out)
    villager(out, 'reeve', rgb((164, 66, 54)), rgb((128, 104, 78)), hair=rgb((128, 78, 44)), beard=rgb((142, 86, 48)), tool='fork')
    villager(out, 'mother', rgb((94, 134, 104)), rgb((120, 98, 76)), cover=rgb((240, 230, 208)), dress=True)
    villager(out, 'child', rgb((206, 166, 78)), rgb((142, 116, 86)), hair=rgb((222, 176, 92)))
    villager(out, 'elder', rgb((104, 112, 156)), rgb((112, 100, 92)), beard=rgb((204, 200, 192)), cover=rgb((84, 92, 134)))
    villager(out, 'healer', rgb((132, 62, 88)), rgb((120, 98, 76)), cover=rgb((246, 238, 220)), dress=True, apron=rgb((232, 214, 176)))
    villager(out, 'girl', rgb((126, 172, 196)), rgb((130, 106, 84)), skin=rgb((252, 214, 190)), hair=rgb((186, 112, 58)), dress=True, long_hair=True)
    villager(out, 'girlcup', rgb((126, 172, 196)), rgb((130, 106, 84)), skin=rgb((252, 214, 190)), hair=rgb((186, 112, 58)), dress=True, long_hair=True, cup=True)
    cow(out)
    print(f'{len(os.listdir(out))} PNG -> {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
