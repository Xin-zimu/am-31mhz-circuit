"""MODFIX-1 adopted case: RMRG 47 ohm + 1k/330 divider at the driver interface."""
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
HW = HERE.parents[1] / 'simulation' / 'v4_hardware'
sys.path.insert(0, str(HW / 'stage_am_ad835_1/scripts'))
from rf_study import EXE, read_raw

BASE = (HW / 'stage_am_alt3_4_20261117/joint/h100_392.cir').read_text(encoding='utf-8')
s = BASE.replace('RMRG mrftap 0 10\n', 'RMRG mrftap 0 47\n')
s = s.replace('CDRV tp3 drv_b 10n', 'CDRV drv_x drv_b 10n\nRIF_S tp3 drv_x 1000\nRIF_P drv_x 0 330')
s = s.replace('save v(v1)', 'save v(drv_b) v(drv_x) v(v1)')
s = s.replace('write h100_392.raw', 'write modfix47_div.raw')
(HERE / 'modfix47_div.cir').write_text(s, encoding='utf-8')
with (HERE / 'modfix47_div.log').open('w') as log:
    subprocess.run([str(EXE), '-b', 'modfix47_div.cir'], cwd=HERE,
                   stdout=log, stderr=subprocess.STDOUT, check=True, timeout=1200)

d = read_raw(HERE / 'modfix47_div.raw')


def key(d, node):
    for k in d:
        if k.lower().endswith(f'({node})') or k.lower() == node:
            return k
    raise KeyError(node)


t = d[key(d, 'time')]
v1 = d[key(d, 'v1')]
hi = v1 > 0.75 * v1.max()
lo = v1 < 0.25 * v1.max()


def mid(mask):
    idx = np.where(mask)[0]
    runs = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
    r = max(runs, key=len)
    a, b = r[0], r[-1]
    q = (b - a) // 4
    m = np.zeros(len(t), bool)
    m[a + q:b - q + 1] = True
    return m


mh, ml = mid(hi), mid(lo)
for node in ['tp3', 'drv_x', 'drv_b', 'vant']:
    x = d[key(d, node)]
    ah, al = x[mh].max() - x[mh].min(), x[ml].max() - x[ml].min()
    print(f'{node:8s} hi={ah*1e3:8.2f} lo={al*1e3:8.2f} m={(ah-al)/(ah+al):.3f}')