#!/usr/bin/env python3
"""Kiểm file cảnh anime3d trước khi vẽ: đúng khuôn, đúng từ vựng (catalog.json), rồi dàn cảnh
thử để bắt đòn hụt, việc đè nhau, máy quay bị che.

  python3 tools/anime3d/check.py CANH.json [--json]      thoát 0 đạt, 1 có lỗi

--json: in {"problems": [...], "notes": [...], "timeline": [...]} cho tools/write-anime3d.mjs.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
with open(os.path.join(HERE, 'catalog.json'), encoding='utf-8') as _f:
    CATALOG = json.load(_f)
ATTACKS = {n for kind in CATALOG['moves'].values() for n, m in kind.items() if 'hit' in m}


def _names(d):
    return ', '.join(d)


def _one_of(v, options):
    """Giá trị là một chữ có trong danh sách (model có thể trả về list hay object vào chỗ này)."""
    return isinstance(v, str) and v in options


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) < 1e6


def _unknown(d, allowed, where, bad):
    for k in d:
        if k not in allowed:
            bad.append(f'{where}: không có trường "{k}" (có: {_names(allowed)})')


def _place(v, ids, where, bad):
    """Một chỗ đứng: tên chỗ, id nhân vật, hoặc [x, y]."""
    if isinstance(v, str) and (v in CATALOG['marks'] or v in ids):
        return
    if isinstance(v, list) and len(v) == 2 and all(_number(x) for x in v):
        return
    bad.append(f'{where}: "{v}" không phải chỗ có tên, id nhân vật hay [x, y] (chỗ có tên: {_names(CATALOG["marks"])})')


def _shape(spec):
    """Lỗi khuôn: thiếu trường, sai kiểu, sai từ vựng. Chưa cần dàn cảnh."""
    bad = []
    lim = CATALOG['limits']
    if not isinstance(spec, dict):
        return ['file cảnh phải là một object JSON']
    _unknown(spec, ['name', 'title', 'format', 'set', 'light', 'seed', 'actors', 'shots'], 'file cảnh', bad)
    if not re.fullmatch(r'[a-z0-9-]{1,60}', str(spec.get('name', ''))):
        bad.append('name: chỉ chữ thường, số và gạch nối')
    if not _one_of(spec.get('format', '9:16'), ('9:16', '16:9')):
        bad.append('format: "9:16" hoặc "16:9"')
    for key, options in (('set', CATALOG['sets']), ('light', CATALOG['lights'])):
        if not _one_of(spec.get(key), options):
            bad.append(f'{key}: "{spec.get(key)}" không có (có: {_names(options)})')
    if not isinstance(spec.get('seed', 1), int):
        bad.append('seed: số nguyên')
    actors = spec.get('actors')
    if (
        not isinstance(actors, list)
        or not lim['actors'][0] <= len(actors) <= lim['actors'][1]
        or not all(isinstance(a, dict) for a in actors)
    ):
        return [*bad, f'actors: cần {lim["actors"][0]} đến {lim["actors"][1]} nhân vật']
    ids = [str(a.get('id', '')) for a in actors]
    if len(set(ids)) != len(ids):
        bad.append('actors: trùng id')
    kinds = {}
    for a in actors:
        where = f'nhân vật "{a.get("id")}"'
        _unknown(a, ['id', 'cast', 'at', 'face', 'pose'], where, bad)
        if not re.fullmatch(r'[a-z0-9-]{1,20}', str(a.get('id', ''))) or str(a.get('id')) in CATALOG['marks']:
            bad.append(f'{where}: id chỉ chữ thường, số, gạch nối, và không trùng tên chỗ đứng')
        if not _one_of(a.get('cast'), CATALOG['cast']):
            bad.append(f'{where}: chưa có hình "{a.get("cast")}" (có: {_names(CATALOG["cast"])})')
            continue
        kinds[str(a.get('id'))] = CATALOG['cast'][a['cast']]['kind']
        _place(a.get('at'), [], f'{where}, at', bad)
        if a.get('face') is not None:
            _place(a['face'], ids, f'{where}, face', bad)
        if not _one_of(a.get('pose', 'guard'), ('guard', 'stand')):
            bad.append(f'{where}: pose là "guard" hoặc "stand"')
    casts = {str(a.get('id')): a['cast'] for a in actors if str(a.get('id')) in kinds}
    if sum(k == 'giant' for k in kinds.values()) > lim['giants']:
        bad.append(f'actors: nhiều nhất {lim["giants"]} người đá trong một phim')
    shots = spec.get('shots')
    if (
        not isinstance(shots, list)
        or not lim['shots'][0] <= len(shots) <= lim['shots'][1]
        or not all(isinstance(s, dict) for s in shots)
    ):
        return [*bad, f'shots: cần {lim["shots"][0]} đến {lim["shots"][1]} cảnh']
    total = 0
    count = 0
    for n, s in enumerate(shots, 1):
        where = f'cảnh {n}'
        _unknown(s, ['dur', 'see', 'speed', 'camera', 'acts'], where, bad)
        dur = s.get('dur')
        if not _number(dur) or not lim['shotSeconds'][0] <= dur <= lim['shotSeconds'][1]:
            bad.append(f'{where}: dur từ {lim["shotSeconds"][0]} đến {lim["shotSeconds"][1]} giây')
            dur = 1
        total += dur
        if not isinstance(s.get('see'), str) or len(s['see'].split()) < 3:
            bad.append(f'{where}: see cần một câu tả điều phải thấy, để so với khung hình')
        speed = s.get('speed', 1)
        if not _number(speed) or not lim['speed'][0] <= speed <= lim['speed'][1]:
            bad.append(f'{where}: speed từ {lim["speed"][0]} (quay chậm) đến {lim["speed"][1]}')
        _camera(s.get('camera'), ids, where, bad)
        acts = s.get('acts', [])
        if not isinstance(acts, list) or not all(isinstance(a, dict) for a in acts):
            bad.append(f'{where}: acts là danh sách việc')
            continue
        count += len(acts)
        for m, a in enumerate(acts, 1):
            _act(a, ids, kinds, casts, dur, f'{where}, việc {m}', bad)
    if not lim['seconds'][0] <= total <= lim['seconds'][1]:
        bad.append(f'shots: cả phim {total:g} giây, cần từ {lim["seconds"][0]} đến {lim["seconds"][1]}')
    if count > lim['acts']:
        bad.append(f'shots: {count} việc, nhiều nhất {lim["acts"]}')
    return bad


def _camera(c, ids, where, bad):
    where = f'{where}, camera'
    if not isinstance(c, dict):
        bad.append(f'{where}: thiếu')
        return
    _unknown(c, ['type', 'on', 'side', 'move'], where, bad)
    if not _one_of(c.get('type'), CATALOG['cameras']):
        bad.append(f'{where}: type "{c.get("type")}" không có (có: {_names(CATALOG["cameras"])})')
    on = c.get('on')
    if not isinstance(on, list) or not on or not all(_one_of(w, ids) for w in on) or len(set(map(str, on))) != len(on):
        bad.append(f'{where}: on là danh sách id nhân vật (có: {_names(ids)})')
    elif c.get('type') == 'over' and len(on) != 2:
        bad.append(f'{where}: "over" cần đúng 2 người: qua vai người đầu, nhìn người sau')
    elif c.get('type') == 'close' and len(on) != 1:
        bad.append(f'{where}: "close" chỉ quay 1 người')
    if not _one_of(c.get('side', 'front'), CATALOG['cameraSides']):
        bad.append(f'{where}: side "{c.get("side")}" không có (có: {_names(CATALOG["cameraSides"])})')
    if not _one_of(c.get('move', 'still'), CATALOG['cameraMoves']):
        bad.append(f'{where}: move "{c.get("move")}" không có (có: {_names(CATALOG["cameraMoves"])})')


def _act(a, ids, kinds, casts, dur, where, bad):
    _unknown(a, ['who', 'do', 'at', 'to', 'target', 'side', 'result', 'heavy'], where, bad)
    who = a.get('who')
    if not _one_of(who, kinds):
        bad.append(f'{where}: who "{who}" không có trong actors')
        return
    table = CATALOG['moves'][kinds[who]]
    do = a.get('do')
    if not _one_of(do, table):
        bad.append(f'{where}: {who} không biết "{do}" (có: {_names(table)})')
        return
    info = table[do]
    if casts[who] not in info.get('only', [casts[who]]):
        bad.append(f'{where}: "{do}" chỉ dành cho {_names(info["only"])}')
    if not _number(a.get('at', 0)) or not 0 <= a.get('at', 0) < dur:
        bad.append(f'{where}: at là giây tính từ đầu cảnh, từ 0 đến dưới {dur:g}')
    if info.get('to'):
        if a.get('to') is None or a.get('to') == who:
            bad.append(f'{where}: "{do}" cần "to": chỗ có tên hoặc id người khác')
        else:
            _place(a['to'], ids, f'{where}, to', bad)
    if info.get('target') and (not _one_of(a.get('target'), kinds) or a.get('target') == who):
        bad.append(f'{where}: "{do}" cần "target": id của người khác')
        return
    if info.get('side') and not _one_of(a.get('side'), CATALOG['sides']):
        bad.append(f'{where}: "{do}" cần "side" ({_names(CATALOG["sides"])})')
    if 'hit' not in info:
        if a.get('result') is not None or a.get('heavy'):
            bad.append(f'{where}: "{do}" không phải đòn đánh, bỏ result và heavy')
        return
    result = a.get('result', 'hit')
    hits_giant = kinds[a['target']] == 'giant'
    if not _one_of(result, CATALOG['results']):
        bad.append(f'{where}: result "{result}" không có (có: {_names(CATALOG["results"])})')
    elif hits_giant and result in ('block', 'down'):
        bad.append(f'{where}: người đá không "{result}"; dùng hit, miss hoặc shatter')
    elif not hits_giant and result == 'shatter':
        bad.append(f'{where}: chỉ người đá mới "shatter"; người thì dùng down')
    elif do == 'smash' and result == 'block':
        bad.append(f'{where}: không ai đỡ nổi "smash"; dùng miss, hit hoặc down')
    if not isinstance(a.get('heavy', False), bool):
        bad.append(f'{where}: heavy là true hoặc false')


def _advice(film):
    """Lưu ý không chặn: nhịp và chớp hình."""
    notes = []
    heavy = [e['f'] / 24 for e in film.events if e['kind'] == 'blow' and e['heavy'] and e['f'] < film.frames]
    for i, t in enumerate(heavy):
        if len([x for x in heavy[i:] if x - t < 1]) > CATALOG['limits']['heavyPerSecond']:
            film.problems.append(
                f'giây {t:.1f}: quá {CATALOG["limits"]["heavyPerSecond"]} đòn "heavy" trong 1 giây, chớp dồn gây chói mắt'
            )
            break
    late = [e for e in film.events if e['kind'] == 'blow' and e['f'] >= film.frames]
    for e in late:
        film.problems.append(f'{e["where"]}: phim hết trước khi đòn chạm; kéo dài cảnh hoặc cho đòn bắt đầu sớm hơn')
    for n, v in enumerate(film.cams):
        if v['f1'] - v['f0'] > 60 and not any(v['f0'] <= e['f'] <= v['f1'] for e in film.events) and v['move'] == 'still':
            notes.append(f'cảnh {n + 1}: hơn 2,5 giây không có việc gì và máy đứng yên; thêm việc hoặc cho máy "push"')
    return notes


def timeline(film):
    """Lúc nào có gì, để người viết cảnh đọc lại."""
    out = []
    for e in film.events:
        if e['kind'] in ('blow', 'burst', 'land', 'fall', 'roar') and e['f'] < film.frames:
            n = film.shot_of(e['f'])
            what = f'{e["who"]} {e["do"]} -> {e["on"]}: {e["result"]}' if e['kind'] == 'blow' else f'{e["who"]} {e["kind"]}'
            out.append({'shot': n + 1, 'second': round(e['f'] / 24 - film.starts[n], 2), 'what': what})
    return out


def full(spec):
    bad = _shape(spec)
    if bad:
        return bad, [], []
    import director

    film = director.Film(spec)
    notes = _advice(film)
    return list(dict.fromkeys(film.problems)), [*film.notes, *notes], timeline(film)


def report(path):
    try:
        with open(path, encoding='utf-8') as f:
            spec = json.load(f)
    except ValueError as error:
        return [f'không đọc được JSON: {error}'], []
    bad, notes, _ = full(spec)
    return bad, notes


def main(argv):
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding='utf-8')
    args = [a for a in argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        print(__doc__)
        return 2
    try:
        with open(args[0], encoding='utf-8') as f:
            spec = json.load(f)
        bad, notes, when = full(spec)
    except ValueError as error:
        bad, notes, when = [f'không đọc được JSON: {error}'], [], []
    if '--json' in argv:
        print(json.dumps({'problems': bad, 'notes': notes, 'timeline': when}, ensure_ascii=False))
    else:
        for e in when:
            print(f'cảnh {e["shot"]}, giây {e["second"]:.2f}: {e["what"]}')
        print('\n'.join([f'lưu ý: {n}' for n in notes] + [f'LỖI {b}' for b in bad]) or 'đạt')
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
