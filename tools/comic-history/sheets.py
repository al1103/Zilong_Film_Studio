#!/usr/bin/env python3
"""sheets.py — part sheets for the comic-history puppets, from Google's Gemini
image API, one sheet per side that has a "puppet" in the brief.

Usage: python3 tools/comic-history/sheets.py BRIEF.json SHEETS_DIR [--force]

For every side in comic.sides with a "puppet" ({"look": "..."}), this writes
SHEETS_DIR/<side>.png: one character's parts (four expression heads, hat, torso,
upper arm, forearm with hand, leg) on flat chroma green, ready for extract.py.

- A sheet that is already there is kept (so a sheet made in another app and saved
  under that name is used as is). --force makes them again.
- The key is read from GEMINI_API_KEY (or GOOGLE_API_KEY). Without one nothing is
  generated and the film is made without puppets.
- GEMINI_IMAGE_MODEL picks the model (default gemini-2.5-flash-image).
- SHEETS_DIR/prompts.json always gets the prompts, so they can be pasted into
  any image app instead.

Prints JSON: {"sheets": {"A": path, ...}, "missing": [...], "reason": ...}.
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

API = 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
DEFAULT_MODEL = 'gemini-2.5-flash-image'

LAYOUT = (
    'Lay the pieces out as a parts sheet with wide green space between them, nothing touching or overlapping: '
    'top row, four large round heads of the same character facing the viewer, expressions from left to right: '
    'calm, angry, happy, shocked. Middle row: the hat or helmet on its own, and the torso on its own '
    '(front view, with no head, no arms and no legs). Bottom row, left to right, each drawn upright with the '
    'joint end at the top: one upper arm (shoulder at the top), one forearm with its hand (elbow at the top), '
    'one leg with its boot (hip at the top). Draw each piece only once.'
)

STYLE = (
    'A character parts sheet for cut-out paper animation. The background is one perfectly flat, pure chroma '
    'green (#00FF00) with no texture, no gradient and no shadows. Each piece looks like hand-painted card cut '
    'out with scissors: flat printed colours in a warm, muted print palette, a thin warm-black ink outline, '
    'a little paper texture. Comic proportions: an oversized round head, a short body. '
    'No text, no letters, no numbers, no flags, no emblems or political symbols, no brass pins, '
    'no assembled figure. No green anywhere on the character (green is keyed out with the background). '
    'The character personifies a country or an army, not any real person.'
)


def prompt_for(side, spec):
    name = spec.get('name', f'side {side}')
    look = spec['puppet'].get('look', f'a soldier of {name}')
    return f'{STYLE} The character: {look}, personifying {name}. {LAYOUT}'


def api_key():
    return os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY')


def request(model, key, prompt, image_config=True):
    gen = {'responseModalities': ['IMAGE']}
    if image_config:
        gen['imageConfig'] = {'aspectRatio': '1:1'}
    body = json.dumps({'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': gen}).encode()
    req = urllib.request.Request(API.format(model=model), data=body, method='POST',
                                 headers={'Content-Type': 'application/json', 'x-goog-api-key': key})
    with urllib.request.urlopen(req, timeout=180) as res:
        return json.load(res)


def image_from(response):
    """The first image in a generateContent response, as bytes."""
    for cand in response.get('candidates', []):
        for part in (cand.get('content') or {}).get('parts', []):
            data = part.get('inlineData') or part.get('inline_data')
            if data and data.get('data'):
                return base64.b64decode(data['data'])
    reason = [c.get('finishReason') for c in response.get('candidates', [])] or response.get('promptFeedback')
    raise RuntimeError(f'no image in the response ({reason})')


def http_error(err):
    body = err.read()[:8000].decode('utf8', 'replace')
    try:
        body = json.loads(body)['error']['message']
    except (ValueError, KeyError, TypeError):
        body = body[:300]
    return f'Gemini returned HTTP {err.code}: {body}'


def generate(prompt, out_path, key, model):
    try:
        res = request(model, key, prompt)
    except urllib.error.HTTPError as err:
        text = http_error(err)
        if err.code != 400 or 'imageConfig' not in text and 'image_config' not in text:
            raise RuntimeError(text) from None
        try:                                                     # older models take no imageConfig
            res = request(model, key, prompt, image_config=False)
        except urllib.error.HTTPError as err2:
            raise RuntimeError(http_error(err2)) from None
    with open(out_path, 'wb') as f:
        f.write(image_from(res))


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    if len(args) < 2:
        print(__doc__)
        return 1
    brief = json.load(open(args[0]))
    out_dir = args[1]
    os.makedirs(out_dir, exist_ok=True)
    sides = {k: v for k, v in brief.get('comic', {}).get('sides', {}).items() if v.get('puppet')}
    prompts = {k: prompt_for(k, v) for k, v in sides.items()}
    json.dump(prompts, open(os.path.join(out_dir, 'prompts.json'), 'w'), indent=1, ensure_ascii=False)
    key, model = api_key(), os.environ.get('GEMINI_IMAGE_MODEL', DEFAULT_MODEL)
    sheets, missing, reason = {}, [], None
    for side, prompt in prompts.items():
        path = os.path.join(out_dir, f'{side}.png')
        if os.path.exists(path) and '--force' not in argv:
            sheets[side] = path
            continue
        if not key:
            missing.append(side)
            reason = 'no GEMINI_API_KEY'
            continue
        print(f'[sheets] {side}: asking {model} for a part sheet', file=sys.stderr, flush=True)
        try:
            generate(prompt, path, key, model)
            sheets[side] = path
        except (RuntimeError, urllib.error.URLError, OSError) as err:
            missing.append(side)
            reason = str(err)
            print(f'[sheets] {side}: {err}', file=sys.stderr, flush=True)
    print(json.dumps({'sheets': sheets, 'missing': missing, 'reason': reason}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
