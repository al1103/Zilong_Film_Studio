#!/usr/bin/env python3
"""region.py — cut Natural Earth country shapes (public domain) to the area a
comic-history film needs, as {ADM0_A3: geometry} for render.py.

Usage: python3 tools/comic-history/region.py BRIEF.json OUT.json [countries.geojson]
The area is every atlas panel's view (comic.panels[].center/spanDeg) plus a
margin. A view across the 180th meridian is written in 0..360 longitudes
(Midway is 182.6); shapes west of Greenwich are then shifted by +360 to match.
Without a geojson path, the 1:50m countries file is downloaded once to
out/cache/ (from the natural-earth-vector repository on GitHub).
"""
import json
import math
import os
import sys
import urllib.request

URL = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson'
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def panel_bbox(panel, aspect=None):
    if aspect is None:                       # width / height of the frame: 16:9 for long-form (COMIC_FORMAT=long)
        aspect = 1920 / 1080 if os.environ.get('COMIC_FORMAT') == 'long' else 1080 / 1920
    lon, lat = panel['center']
    half_h = panel['spanDeg'] / 2
    half_w = half_h * aspect / max(0.2, math.cos(math.radians(lat)))
    return lon - half_w, lat - half_h, lon + half_w, lat + half_h


def brief_bbox(brief, margin=3.0):
    boxes = [panel_bbox(p) for p in brief['comic']['panels'] if p.get('kind', 'atlas') == 'atlas' and not p.get('copyOf')]
    if not boxes:
        return None
    return (min(b[0] for b in boxes) - margin, min(b[1] for b in boxes) - margin,
            max(b[2] for b in boxes) + margin, max(b[3] for b in boxes) + margin)


def geometry_bbox(geom):
    xs, ys = [], []
    polys = [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']
    for poly in polys:
        for ring in poly:
            for x, y in ring:
                xs.append(x)
                ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def keep_parts(geom, box, shift=0.0):
    """Keep only the polygons of a country that reach into the box."""
    polys = [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']
    if shift:
        polys = [[[[x + shift, y] for x, y in ring] for ring in poly] for poly in polys]
    kept = []
    for poly in polys:
        x0, y0, x1, y1 = geometry_bbox({'type': 'Polygon', 'coordinates': poly})
        if x1 >= box[0] and x0 <= box[2] and y1 >= box[1] and y0 <= box[3]:
            kept.append([[[round(x, 4), round(y, 4)] for x, y in ring] for ring in poly])
    return {'type': 'MultiPolygon', 'coordinates': kept} if kept else None


def countries_file(path=None):
    if path:
        return path
    cache = os.path.join(ROOT, 'out', 'cache', os.path.basename(URL))
    if not os.path.exists(cache):
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        print(f'[comic-history] downloading Natural Earth countries to {cache}', file=sys.stderr)
        urllib.request.urlretrieve(URL, cache + '.part')
        os.replace(cache + '.part', cache)
    return cache


def cut(brief, source):
    box = brief_bbox(brief)
    out = {}
    if box is None:
        return out
    data = json.load(open(source))
    for feature in data['features']:
        props = feature['properties']
        key = props.get('ADM0_A3') or props.get('ISO_A3')
        geom = feature.get('geometry')
        if not geom or geom['type'] not in ('Polygon', 'MultiPolygon'):
            continue
        parts = []
        for shift in ((0.0, 360.0) if box[2] > 180 else (0.0,)):
            part = keep_parts(geom, box, shift)
            if part:
                parts += part['coordinates']
        if parts:
            out[key] = {'type': 'MultiPolygon', 'coordinates': parts}
    return out


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    brief = json.load(open(sys.argv[1]))
    region = cut(brief, countries_file(sys.argv[3] if len(sys.argv) > 3 else None))
    json.dump(region, open(sys.argv[2], 'w'))
    print(json.dumps({'region': sys.argv[2], 'countries': len(region)}))
