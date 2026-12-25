#!/usr/bin/env python3
"""Kiểm file cảnh ink3d trước khi vẽ: đúng khuôn, đúng từ vựng, đòn không hụt, không ai bị che (dùng bộ kiểm của anime3d).

python3 tools/ink3d/check.py CANH.json [--json]      thoát 0 đạt, 1 có lỗi
"""

import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def anime_check():
    """check.py của anime3d, đọc bộ từ vựng của ink3d và dàn bằng khung hình của ink3d."""
    path = os.path.join(os.path.dirname(HERE), 'anime3d', 'check.py')
    spec = importlib.util.spec_from_file_location('anime_check', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.path.remove(os.path.dirname(path))
    sys.path.append(os.path.dirname(path))
    import fight

    mod.CATALOG.clear()
    mod.CATALOG.update(fight.CATALOG)
    fight.director.Film, fight.director.Plain = fight.Fight, fight.director.Film
    return mod


if __name__ == '__main__':
    raise SystemExit(anime_check().main(sys.argv))
