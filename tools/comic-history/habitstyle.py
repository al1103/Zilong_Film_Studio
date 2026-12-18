"""habitstyle.py — which sound profile, format and layout a habit brief uses.

Repo owner 18/12: "mỗi 1 video âm thanh khác nhau và format làm khác nhau của 100day".
Each 100-day video picks one sound profile ("habit.sound") and one format ("habit.format")
from shotcraft/habit-formats.json; tools/variety-check.mjs blocks a pair the last few
100-day videos used. habit.py, body3d.py and make-habit.sh read the tempo from here, so the
picture and the music agree on the beat.

A brief without "habit.sound" / "habit.format" plays the old defaults (drive, rewind).
"habit.bpm" in the brief wins over the profile's tempo; leave it out to use the profile's.
"habit.layout": {"hud": "strip", "words": "left", "cut": "whip"} overrides the format's layout.
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
TABLE_PATH = os.path.join(ROOT, 'shotcraft', 'habit-formats.json')
_TABLE = None


def table():
    global _TABLE
    if _TABLE is None:
        with open(TABLE_PATH) as fh:
            _TABLE = json.load(fh)
    return _TABLE


def sound_name(brief):
    name = (brief.get('habit') or {}).get('sound') or table()['defaults']['sound']
    if name not in table()['sounds']:
        raise ValueError(f'habit.sound "{name}" is not one of {", ".join(table()["sounds"])}')
    return name


def format_name(brief):
    name = (brief.get('habit') or {}).get('format') or table()['defaults']['format']
    if name not in table()['formats']:
        raise ValueError(f'habit.format "{name}" is not one of {", ".join(table()["formats"])}')
    return name


def sound(brief):
    return dict(table()['sounds'][sound_name(brief)], name=sound_name(brief))


def layout(brief):
    lay = dict(table()['formats'][format_name(brief)].get('layout', {}))
    lay.update({k: v for k, v in ((brief.get('habit') or {}).get('layout') or {}).items()})
    allowed = table()['layouts']
    for key, default in (('hud', 'boxes'), ('words', 'center'), ('cut', 'flash')):
        lay.setdefault(key, default)
        if lay[key] not in allowed[key]:
            raise ValueError(f'habit.layout.{key} "{lay[key]}" is not one of {", ".join(allowed[key])}')
    return lay


def bpm(brief):
    h = brief.get('habit') or {}
    if h.get('bpm'):
        return float(h['bpm'])
    return float(sound(brief).get('bpm', 140))


if __name__ == '__main__':          # python3 habitstyle.py BRIEF.json  -> the tempo, for make-habit.sh
    import sys
    print(bpm(json.load(open(sys.argv[1]))))
