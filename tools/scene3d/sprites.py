"""Draws a cut puppet sheet in any pose with a thick ink outline (builds on comic-history/sheetwalker.py)."""
import math
import os
import sys

from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'comic-history'))
sys.path.insert(0, HERE)
import sheetwalker as SW  # noqa: E402
import base as B  # noqa: E402

INK = (38, 26, 40)


class Posed(SW.SheetWalker):
    def pose_state(self, rig, s):
        J, Ln, P = rig['j'], rig['len'], rig['pieces']
        walk, run, c, up = s['walk'], s['run'], s['crouch'], s['arm']
        legs = []
        for off in (0.0, 0.5):
            f = 2 * math.pi * (s['phase'] + off)
            amp = 24 + 16 * run
            th_w = amp * math.sin(f)
            kn_w = 4 + (55 + 40 * run) * max(0.0, math.cos(f + 0.5)) ** 1.6
            th_s, kn_s = (4 if off == 0 else -3), 2
            th = th_s + (th_w - th_s) * walk + c * 68
            kn = kn_s + (kn_w - kn_s) * walk + c * 122
            t, k = math.radians(th), math.radians(th - kn)
            knee = (Ln['thigh'] * math.sin(t), Ln['thigh'] * math.cos(t))
            ankle = (knee[0] + Ln['shin'] * math.sin(k), knee[1] + Ln['shin'] * math.cos(k))
            foot = -0.6 * k * walk * (1 - c)
            legs.append({'th': t, 'k': k, 'knee': knee, 'ankle': ankle, 'foot': foot})
        fw, fh = P['foot']['size']
        ja = J['foot']['a']
        low = -1e9
        for leg in legs:
            for cx in (0.05 * fw, 0.95 * fw):
                vx, vy = cx - ja[0], fh - ja[1]
                a = -leg['foot']
                low = max(low, leg['ankle'][1] + (-vx * math.sin(a) + vy * math.cos(a)))
        lean_deg = 5 + 14 * run + 34 * c
        lean = math.radians(lean_deg)
        T = J['torso']
        ax = math.atan2(T['top'][0] - T['hip'][0], T['hip'][1] - T['top'][1])
        d_torso = -(lean - ax)
        def on_torso(pt):
            vx, vy = pt[0] - T['hip'][0], pt[1] - T['hip'][1]
            co, si = math.cos(d_torso), math.sin(d_torso)
            return (vx * co + vy * si, -vx * si + vy * co)
        arms = []
        for i, off in enumerate((0.5, 0.0)):
            f = 2 * math.pi * (s['phase'] + off)
            a = math.radians((24 + 30 * run) * math.sin(f) * walk + lean_deg * 0.35 + 40 * c)
            b = a + math.radians(10 + 22 * walk + 50 * run + 45 * c)
            if up:
                a = a + (math.radians(148 if i else 128) - a) * up
                b = b + (math.radians(172 if i else 150) - b) * up
            arms.append({'a': a, 'b': b})
        head_deg = lean_deg * 0.35 + s['tilt']
        return {'legs': legs, 'arms': arms, 'ground': low, 'd_torso': d_torso,
                'neck': on_torso(T['neck']), 'shoulder': on_torso(T['shoulder']),
                'd_head': -math.radians(head_deg)}

    def sprite(self, s):
        rig = self.rig
        q = self.pose_state(rig, s)
        scale = B.FIGURE_H / self.height(rig)
        layer = Image.new('RGBA', (B.CANVAS_W, B.CANVAS_H), (0, 0, 0, 0))
        origin = (B.CANVAS_W / 2, B.GROUND - q['ground'] * scale)
        self._figure(rig, layer, origin, scale, q, 'steady', far_dark=0.14, head='head_' + s['head'])
        # thick ink outline round the whole figure
        al = layer.split()[3]
        grown = al.point(lambda v: 255 if v > 90 else 0).filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(1.0))
        out = Image.new('RGBA', layer.size, INK + (0,))
        out.putalpha(grown)
        out.alpha_composite(layer)
        if s['flip']:
            out = out.transpose(Image.FLIP_LEFT_RIGHT)
        return out

def key(s):
    """Two states that draw the same picture share one sprite file."""
    return (round(s['walk'], 2), round(s['phase'] % 1.0, 3) if s['walk'] else 0, round(s['crouch'], 2),
            round(s['arm'], 2), s['head'], s['flip'], round(s['tilt'], 1), s['run'])
