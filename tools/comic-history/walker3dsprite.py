"""Draws the 3D walker (sprites from walker3d.py) wherever a scene draws the walker.

    WALKER3D=<dir rendered by walker3d.py>   # habit.py and kinetic.py pick it up

Same call as figure.walker. The x-ray view and the scan band stay on the 2D walker (the owner's
x-ray sheet when WALKER_SHEETS is set): the bones are drawn, not modelled.
"""
import json
import os

from PIL import Image, ImageFilter

import figure as FIG


SIZE = 0.82      # model height -> drawn-figure height
FEET_HF = 1.11   # shoe close-up figure height, in frame heights (the 2D sheet uses 1.6)
FEET_X = 0.45


class Walker3D:
    def __init__(self, d, fallback=None):
        self.dir = d
        self.sets = {}
        for name in sorted(os.listdir(d)):
            meta = os.path.join(d, name, 'meta.json')
            if os.path.isfile(meta):
                self.sets[name] = json.load(open(meta))
        if not self.sets:
            raise SystemExit(f'WALKER3D: no sprite sets in {d} (render them with walker3d.py)')
        self.fallback = fallback or FIG.walker
        # The model stands ~1.17 units tall (big head, hair); the drawn figure is ~1.0, so the
        # 3D one is shrunk to the same height and keeps clear of the captions above it.
        self.k = SIZE
        self._raw, self._scaled = {}, {}

    def _pick(self, mood, walk, hf, gait='walk'):
        """A close-up (a figure taller than the frame) takes the legs-only set when there is one."""
        names = []
        if gait in ('run', 'climb') and walk:
            if hf > 0.9 * FIG.H:
                names.append(f'feet-{mood}-{gait}')
            names += [f'full-{mood}-{gait}', f'full-steady-{gait}']
        if hf > 0.9 * FIG.H:
            names.append(f'feet-{mood}')
        names.append(f'full-{mood}' + ('' if walk else '-stand'))
        names += [f'full-{mood}', 'full-steady']
        for n in names:
            if n in self.sets:
                return n
        return next(iter(self.sets))

    def _frame(self, name, i, scale):
        key = (name, i, round(scale, 3))
        hit = self._scaled.get(key)
        if hit is None:
            raw = self._raw.get((name, i))
            if raw is None:
                raw = Image.open(os.path.join(self.dir, name, f'{i:04d}.png')).convert('RGBA')
                if len(self._raw) > 400:
                    self._raw.clear()
                self._raw[(name, i)] = raw
            w, h = max(1, round(raw.width * scale)), max(1, round(raw.height * scale))
            hit = raw.resize((w, h), Image.LANCZOS)
            if len(self._scaled) > 200:
                self._scaled.clear()
            self._scaled[key] = hit
        return hit

    def draw(self, out, x, y, hf, phase, mood='steady', walk=True, xray=False, hair=None, flip=False, alpha=1.0,
             sweat_t=0.0, head=None, scan=None, **kw):
        if xray or scan:
            return self.fallback(out, x, y, hf, phase, mood, walk, xray=xray, hair=hair, flip=flip, alpha=alpha,
                                 sweat_t=sweat_t, **({'scan': scan} if scan else {}))
        name = self._pick(mood, walk, hf, kw.get('gait') or 'walk')
        meta = self.sets[name]
        n = meta['frames']
        i = int(round((phase % 1.0) * n)) % n if (walk and n > 1) else 0
        scale = hf * self.k / meta['ppu']
        im = self._frame(name, i, scale)
        ox, oy = meta['origin'][0] * scale, meta['origin'][1] * scale
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            ox = im.width - ox
        if alpha < 1:
            im = im.copy()
            im.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
        px, py = int(round(x - ox)), int(round(y - oy))
        if mood == 'strong':                       # the day-100 walker carries a soft gold glow, as in 2D
            small = im.split()[3].resize((max(1, im.width // 8), max(1, im.height // 8)))
            glow = small.filter(ImageFilter.GaussianBlur(3)).resize(im.size).point(lambda v: int(v * 0.45))
            g = Image.new('RGBA', im.size, FIG.GOLD + (0,))
            g.putalpha(glow)
            self._paste(out, g, px, py)
        self._paste(out, im, px, py)
        g = FIG.gait(phase, mood, walk)
        P = lambda p: (x + p[0] * hf * self.k * meta['stride_x'], y + p[1] * hf * self.k)
        knee = g['legs'][0][0]
        return {'head': P(g['head']), 'heart': P((g['shoulder'][0], g['shoulder'][1] + 0.08)),
                'thigh': P(((g['hip'][0] + knee[0]) / 2, (g['hip'][1] + knee[1]) / 2)),
                'calf': P(((knee[0] + g['legs'][0][1][0]) / 2, (knee[1] + g['legs'][0][1][1]) / 2))}

    @staticmethod
    def _paste(out, im, px, py):
        x0, y0 = max(0, px), max(0, py)
        x1, y1 = min(out.width, px + im.width), min(out.height, py + im.height)
        if x1 <= x0 or y1 <= y0:
            return
        out.alpha_composite(im.crop((x0 - px, y0 - py, x1 - px, y1 - py)), (x0, y0))

    def use(self):
        """Swap figure.walker for this one. The 3D stride is seen at a slant, so the ground scrolls
        a little slower to keep a planted foot planted."""
        FIG.walker = self.draw
        self.draw.__func__.scale_k = self.k
        k = self.sets.get('full-steady', next(iter(self.sets.values())))['stride_x']
        base = FIG.stride_length
        sets = self.sets

        def stride(mood='steady', gait_name='walk'):
            for n in (f'full-{mood}-{gait_name}', f'full-steady-{gait_name}'):
                if gait_name != 'walk' and n in sets:
                    return sets[n]['stride'] * sets[n]['stride_x'] * self.k
            return base(mood) * k * self.k
        FIG.stride_length = stride
        climb = next((m for n, m in sets.items() if n.startswith('full-') and m.get('gait') == 'climb'), None)
        if climb:      # the 2D stairs follow the sprites' steps (figure heights, before SIZE)
            st = climb['stairs']
            FIG.STAIRS = dict(tread=st['tread'], rise=st['rise'], riser=st['riser'], sx=climb['stride_x'],
                              sy=climb.get('stride_y', 0.0))
        # the shoe close-up: both shoes and the shins in frame, a little left of centre
        FIG.FEET_HF, FIG.FEET_X = FEET_HF, FEET_X
        return self
