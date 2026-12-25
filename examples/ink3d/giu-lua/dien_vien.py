"""Nơi và hai nhân vật của phim "Giữ lửa". Phải gọi `use` trước khi tạo Track, vì chân tự đặt theo cao độ mặt sân."""

import math  # noqa: F401

import numpy as np  # noqa: F401

import places
from bones import DEF  # noqa: F401
from shots import *  # noqa: F401,F403
from shots import cast

places.use('temple', 'night')
cast('bac', weapon='broom', hair='flame', mark=True)  # Bấc: người quét đền
cast('up', kind='giant')  # kẻ úp đèn: áo tơi, mặt nạ sáp, chụp sắt trên xích
