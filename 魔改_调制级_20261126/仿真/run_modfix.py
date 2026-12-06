"""RMRG 10/47/100 ohm comparison on the frozen h100_392 deck. Only RMRG changes."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
HW = HERE.parents[1] / 'simulation' / 'v4_hardware'
sys.path.insert(0, str(HW / 'stage_am_ad835_1/scripts'))
from rf_study import EXE, read_raw

BASE = (HW / 'stage_am_alt3_4_20261117/joint/h100_392.cir').read_text(encoding='utf-8')
CASES = {'rmrg10': '10', 'rmrg47': '47', 'rmrg100': '100'}


def run_case(name, val):
    s = BASE.replace('RMRG mrftap 0 10\n', f'RMRG mrftap 0 {val}\n')
    assert f'RMRG mrftap 0 {val}' in s
    s = s.replace('write h100_392.raw', f'write {name}.raw')
    cir = HERE / f'{name}.cir'
    cir.write_text(s, encoding='utf-8')
    with (HERE / f'{name}.log').open('w') as log:
        subprocess.run([str(EXE), '-b', str(cir)], cwd=HERE,
                       stdout=log, stderr=subprocess.STDOUT, check=True, timeout=1200)
    return name, read_raw(HERE / f'{name}.raw')


def key(d, node):
    for k in d:
        if k.lower().endswith(f'({node})') or k.lower() == node:
            return k
    raise KeyError(node)


def plateau_stats(d):
    t = d[key(d, 'time')]
    v1 = d[key(d, 'v1')]
    tp3 = d[key(d, 'tp3')]
    hi = v1 > 0.75 * v1.max()
    lo = v1 < 0.25 * v1.max()

    def mid_mask(mask):
        idx = np.where(mask)[0]
        # split into contiguous runs, keep the longest run's middle 50%
        runs = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
        run = max(runs, key=len)
        a, b = run[0], run[-1]
        q = (b - a) // 4
        out = np.zeros(len(t), bool)
        out[a + q:b - q + 1] = True
        return out

    mh, ml = mid_mask(hi), mid_mask(lo)
    ah = float(tp3[mh].max() - tp3[mh].min())
    al = float(tp3[ml].max() - tp3[ml].min())
    m = (ah - al) / (ah + al)
    return {'v1_vpp': float(v1.max() - v1.min()),
            'tp3_hi_vpp': ah, 'tp3_lo_vpp': al, 'mod_depth': m,
            'window_us': float((t[-1] - t[0]) * 1e6)}


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=3) as ex:
        results = list(ex.map(lambda kv: run_case(*kv), CASES.items()))
    print(f"{'case':10s} {'V1 Vpp':>8s} {'TP3 hi mVpp':>12s} {'TP3 lo mVpp':>12s} {'m':>8s}")
    for name, d in results:
        s = plateau_stats(d)
        print(f"{name:10s} {s['v1_vpp']:8.3f} {s['tp3_hi_vpp']*1e3:12.2f} "
              f"{s['tp3_lo_vpp']*1e3:12.2f} {s['mod_depth']:8.3f}")