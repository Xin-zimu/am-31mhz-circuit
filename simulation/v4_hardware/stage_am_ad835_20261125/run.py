from concurrent.futures import ThreadPoolExecutor
import csv
from functools import partial
import json
from pathlib import Path
import re
import subprocess
import sys

import numpy as np


HERE = Path(__file__).resolve().parent
HW = HERE.parent
sys.path.insert(0, str(HW / 'stage_am_ad835_1/scripts'))
from rf_study import EXE, read_raw

BASE = (HW / 'stage_am_alt3_3_20261117/joint/h90_nom.cir').read_text()
RF = BASE.split('* RF attenuation/coupling')[0]
ANTENNA_DECKS = {
    'h90_nom': HW / 'stage_am_alt3_3_20261117/joint/h90_nom.cir',
    'h90_392': HW / 'stage_am_alt3_4_20261117/joint/h90_392.cir',
}
BJT_MODEL = '.model 2N3904' + RF.split('.model 2N3904', 1)[1].split('.options', 1)[0]
OPA = '.include ../stage_am_ad835_1/sources/OPA197_TI_original.lib\n'
THIRD_PARTY = (HW / 'stage_am_ad835_2/models/third_party_GLuisF/ad835.sub').read_text(encoding='latin1')
# The two table points implement a unity-slope limiter at the supply rails.
THIRD_PARTY = THIRD_PARTY.replace('table(V(10),V(5),V(5),V(8),V(8))', '{max(V(5),min(V(8),V(10)))}')

# A behavioral reference for interface design. Output current, stability, noise,
# and dynamic supply current are outside its scope.
REFERENCE = '''
.subckt AM_REF x y z w vp vn
RX x 0 100k
RY y 0 100k
RZ z 0 60k
CX x 0 2p
CY y 0 2p
CZ z 0 2p
IX x 0 10u
IY y 0 10u
IZ z 0 50u
IQ vp vn 16m
BPROD p 0 V={V(x)*V(y)/1.05+0.993*V(z)}
RBW p f 10
CBW f 0 63.662p
BOUT o 0 V={max(-2.2,min(2.2,V(f)))}
ROUT o w 0.1
.ends AM_REF
'''


def build(name, amplitude, duty, pad, model, step, rf_series, antenna='h90_nom'):
    antenna_deck = ANTENNA_DECKS[antenna].read_text(encoding='utf8')
    driver = 'CDRV' + antenna_deck.split('\nCDRV', 1)[1].split('.control')[0]
    bb = (HW / f'LM393_20k_D{duty}_A{amplitude}.cir').read_text(encoding='utf8').split('.options')[0]
    bb = '* ' + bb
    if model == 'original':
        if amplitude == 4:
            bb = re.sub(r'RVAT PWM_RAW V1 \S+', 'RVAT PWM_RAW V1 931.278', bb)
            bb = re.sub(r'RVAB V1 0 \S+', 'RVAB V1 0 19068.722', bb)
        modulation = BASE.split('* RF attenuation/coupling')[1].split('* Explicit output follower')[0]
        modulation = '* RF attenuation/coupling' + modulation
        modulation = re.sub(r'\bvm\b', 'v1', modulation)
        probe = 'v(tp3) v(tp3)'
        circuit = RF + bb + modulation + driver
    else:
        device, definition = ('XAM x rf rf w vp vn AM_REF', REFERENCE)
        if model == 'third':
            device, definition = ('XAM x 0 rf 0 vn rf w vp AD835', THIRD_PARTY)
        output = f'RISO w tp3 1k\nRPAD tp3 0 {pad}\n' + driver if pad else 'RTEST tp3 0 1meg\nVTEST w tp3 0\n'
        probe = 'v(rf) v(w) v(x) i(vp) i(vn)'
        carrier = (HERE / f'carrier_{rf_series}.inc').read_text(encoding='ascii')
        t, _, x = repeated_baseband(baseband(amplitude, duty, bb))
        bbx = pwl('x', t, x)
        circuit = '* AD835 driven by independently simulated C4 and baseband\nVSUP vs 0 5\nRRAIL vs vcc 0.05\n' + BJT_MODEL + carrier + bbx + f'''
VP vp 0 5
VN vn 0 -5
{device}
''' + output + definition
    sense = 'v(drv_b) v(drv_c) v(drv_e) v(ef_e) v(ant_feed) i(vant)' if pad or model == 'original' else ''
    return circuit + f'''
.options method=trap maxord=2 reltol={'1e-5' if model == 'original' else '1e-4'} trtol=7 itl4=100
.control
set filetype=binary
set num_threads=1
save v(out) v(tp3) i(vsup) {'v(v1) i(v5)' if model == 'original' else ''} {probe} {sense}
tran {step}n {'2m 1.83m' if model == 'original' else '1.25m 1.08m'} {step}n {'uic' if model == 'original' else ''}
write {name}.raw
quit
.endc
'''


def simulate(name, source, compatibility=False):
    cir = HERE / f'{name}.cir'
    source, control = source.rsplit('.control', 1)
    cir.write_text(source + '\n.end\n', encoding='utf8')
    wrapper = HERE / f'{name}_run.cir'
    mode = 'set ngbehavior=ps\n' if compatibility else ''
    wrapper.write_text(f'* Runner\n.control\n{mode}source {cir.name}\n' + control, encoding='ascii')
    with (HERE / f'{name}.log').open('w') as log:
        subprocess.run([str(EXE), '-b', wrapper.name], cwd=HERE, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=400)
    raw = HERE / f'{name}.raw'
    data = read_raw(raw)
    raw.unlink()
    return data


def pwl(node, t, signal):
    indices = [0]
    to_split = [(0, len(t)-1)]
    while to_split:
        first, last = to_split.pop()
        linear = signal[first] + (signal[last]-signal[first])*(t[first:last+1]-t[first])/(t[last]-t[first])
        error = abs(signal[first:last+1]-linear)
        mid = int(np.argmax(error))
        if error[mid] > 1e-4:
            to_split.extend(((first, first+mid), (first+mid, last)))
        else:
            indices.append(last)
    indices.sort()
    pairs = [f'{t[i]:.13g} {signal[i]:.9g}' for i in indices]
    lines = [' '.join(pairs[i:i+6]) for i in range(0, len(pairs), 6)]
    return f'VBB_{node} {node} 0 PWL(' + '\n+ '.join(lines) + ')\n'


def baseband(amplitude, duty, bb):
    name = f'bb_a{amplitude}d{duty}'
    cached = HERE / f'{name}_regular.inc'
    if cached.exists():
        return cached.read_text(encoding='ascii')
    data = simulate(name, bb + f'''
VP vp 0 5
VN vn 0 -5
XPRE V1 vb vp vn vb OPAx197
RBBM vb sum 100k
RBBN vn sum 125k
RBBG sum 0 13k
XPOST sum mod vp vn mod OPAx197
RXISO mod x 47
RX x 0 100k
CX x 0 2p
IX x 0 10u
{OPA}
.options reltol=1e-4 method=gear maxord=2 trtol=3
.control
set filetype=binary
set num_threads=1
save v(v1) v(x) i(v5) i(vp) i(vn)
tran 20n 2m 1.76m 20n uic
write {name}.raw
quit
.endc
''', compatibility=True)
    t = data['time']
    assert t[-1] >= 0.0019999
    grid = np.arange(48001)*5e-9
    source = ''.join(pwl(node, grid, np.interp(grid+.00176, t, data[f'v({node})'])) for node in ('v1', 'x'))
    cached.write_text(source, encoding='ascii')
    return source


def repeated_baseband(source):
    def parse(s):
        pairs = np.fromstring(s.split('PWL(', 1)[1].split(')', 1)[0].replace('\n+', '\n'), sep=' ').reshape(-1, 2)
        return pairs[:, 0], pairs[:, 1]

    first, second = source.split('VBB_x ', 1)
    tv, v = parse(first)
    tx, x = parse(second)
    half = (v.max()+v.min())/2
    j = np.flatnonzero((v[:-1] < half) & (v[1:] >= half))
    rises = tv[j] + (tv[j+1]-tv[j])*(half-v[j])/(v[j+1]-v[j])
    phase_zero = rises[-2]-2e-6
    period = rises[-1]-rises[-2]
    phase = np.unique(np.concatenate(([0], tv-phase_zero, tx-phase_zero)))
    phase = phase[(phase >= 0) & (phase < period)]
    n = int(np.ceil(.00126/period))
    sample_times = np.concatenate([phase+k*period for k in range(n)])
    return (sample_times, np.tile(np.interp(phase+phase_zero, tv, v), n),
            np.tile(np.interp(phase+phase_zero, tx, x), n))


def carrier_fixture(series):
    name = f'carrier_{series}'
    ref = RF + f'''
RS out rf {series}
RP rf 0 680
RY rf 0 100k
CY rf 0 2p
RZ rf 0 60k
CZ rf 0 2p
IY rf 0 10u
IZ rf 0 50u
.control
set filetype=binary
set num_threads=1
save v(out) v(rf) i(vsup)
tran .25n 2.04m 2m .25n uic
write {name}.raw
quit
.endc
'''
    data = simulate(name, ref)
    t = data['time']
    assert t[-1] >= .0020399
    s = data['v(rf)']
    center = np.trapezoid(s, t)/(t[-1]-t[0])
    i = np.flatnonzero((s[:-1] < center) & (s[1:] >= center))
    crossings = t[i] + (t[i+1]-t[i])*(center-s[i])/(s[i+1]-s[i])
    freq = 1/np.mean(np.diff(crossings))
    ta = np.linspace(crossings[-101], crossings[-1], 7200, endpoint=False)
    phase = 2*np.pi*freq*(ta-ta[0])
    phases = np.array([phase*k for k in range(1, 12)])
    fit_matrix = np.column_stack((np.ones(len(ta)), np.cos(phases).T, np.sin(phases).T))
    inc = []
    summary = {'frequency_hz': freq, 'supply_ma': -1000*np.trapezoid(data['i(vsup)'], t)/(t[-1]-t[0])}
    for node in ('out', 'rf'):
        y = np.interp(ta, t, data[f'v({node})'])
        values = np.linalg.lstsq(fit_matrix, y, rcond=None)[0]
        residual = y-fit_matrix@values
        summary[node] = {'min': float(min(y)), 'max': float(max(y)), 'fit_rms_v': float(np.std(residual))}
        terms = [f'{values[0]:.10g}']
        for idx in range(1, 12):
            terms.append(f'({values[idx]:.10g})*cos({2*np.pi*freq*idx:.13g}*time)+({values[idx+11]:.10g})*sin({2*np.pi*freq*idx:.13g}*time)')
        inc.append(f'BC4_{node} {node} 0 V={{' + '\n+ +'.join(terms) + '}\n')
    (HERE / f'{name}.inc').write_text(''.join(inc), encoding='ascii')
    (HERE / f'{name}_fit.json').write_text(json.dumps(summary, indent=2), encoding='ascii')
    print(json.dumps(summary), flush=True)


def run(case, antenna='h90_nom'):
    name, amplitude, duty, pad, model, step, rf_series = case
    data = simulate(name, build(*case, antenna=antenna))
    t = data['time']
    assert t[-1] >= (0.0019999 if model == 'original' else .0012499), f'{name}: incomplete transient, {t[-1]}'
    if model == 'original':
        v1 = data['v(v1)']
    else:
        v1_net = (HERE / f'bb_a{amplitude}d{duty}_regular.inc').read_text()
        tv, bv, _ = repeated_baseband(v1_net)
        v1 = np.interp(t, tv, bv)
    threshold = (np.quantile(v1, .02) + np.quantile(v1, .98))/2
    high = v1 > threshold
    edges = t[np.flatnonzero(high[1:] != high[:-1]) + 1]
    carrier = data['v(out)']
    center = np.mean(carrier)
    start = np.flatnonzero((carrier[1:] >= center) & (carrier[:-1] < center)) + 1
    assert len(start) > 4500, f'{name}: carrier missing'
    mtime = t[start[:-1]]
    clean = np.min(abs(mtime[:, None] - edges), axis=1) > 0.8e-6
    hx = high[start[:-1]] & clean
    lx = ~high[start[:-1]] & clean
    single_high = max(e for e in edges if t[0]+5e-6 < e < t[-1]-41e-6 and high[np.searchsorted(t, e)])
    stop = next(e for e in edges if e > single_high)
    record = dict(name=name, a=amplitude, d=duty, pad=pad, model=model, step_ns=step, rf_series_ohm=rf_series,
                  antenna=antenna,
                  f_mhz=1e-6/np.mean(np.diff(t[start])), pulse_us=1e6*(stop-single_high),
                  v1_vpp=float(np.median(v1[start[:-1]][hx])-np.median(v1[start[:-1]][lx])))
    wave = {'t_us': 1e6*(mtime-single_high), 'v1': v1[start[:-1]]}
    for node, label in [('v(w)', 'w'), ('v(tp3)', 'tp3'), ('i(vant)', 'ant')]:
        if node not in data:
            continue
        signal = data[node][start[0]:start[-1]]
        at = start[:-1]-start[0]
        envelope = np.maximum.reduceat(signal, at)-np.minimum.reduceat(signal, at)
        hi, lo = float(np.median(envelope[hx])), float(np.median(envelope[lx]))
        record.update({label+'_hi': hi, label+'_lo': lo, label+'_m_pct': 100*(hi-lo)/(hi+lo)})
        wave[label] = envelope
    if 'v(rf)' in data:
        yrf, x = data['v(rf)'], data['v(x)'][start[:-1]]
        record.update(rf_min=float(yrf.min()), rf_max=float(yrf.max()), rf_vpp=float(np.ptp(yrf)),
                      x_hi=float(np.median(x[hx])), x_lo=float(np.median(x[lx])))
        wave['x'] = x
    if 'v(ef_e)' in data:
        vce = data['v(drv_c)'] - data['v(drv_e)']
        record['qce_vce_min'] = float(vce.min())
        start_at = np.searchsorted(t, t[-1]-100e-6)
        record['ant_rms_ma'] = 1e3 * np.sqrt(np.trapezoid(data['i(vant)'][start_at:]**2, t[start_at:])/(t[-1]-t[start_at]))
        split = (t[-1]+t[0])/2
        first_hi = np.median(wave['ant'][hx & (mtime < split)])
        last_hi = np.median(wave['ant'][hx & (mtime >= split)])
        record['ant_high_drift_pct'] = float(100*(last_hi-first_hi)/last_hi)
        for source in ('vsup', 'v5', 'vp', 'vn'):
            node = f'i({source})'
            if node in data:
                mean = np.trapezoid(data[node][start_at:], t[start_at:])/(t[-1]-t[start_at])
                record[f'{source}_ma'] = float(-1000*mean if source != 'vn' else 1000*mean)
    export = abs(wave['t_us']-20) <= 24
    with (HERE / f'{name}_wave.csv').open('w', encoding='ascii', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(wave)
        writer.writerows(zip(*(col[export] for col in wave.values())))
    (HERE / f'{name}_metrics.json').write_text(json.dumps(record, indent=2), encoding='ascii')
    print(json.dumps(record), flush=True)
    return record


if __name__ == '__main__':
    if sys.argv[1:] == ['match392']:
        cases = [('a4d50_392', 4, 50, 22, 'reference', .5, 560),
                 ('a2d50_392', 2, 50, 22, 'reference', .5, 560),
                 ('a4d50_bjt_392', 4, 50, 0, 'original', .5, 560)]
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(partial(run, antenna='h90_392'), cases))
        sys.exit()
    if 'carrier' in sys.argv:
        carrier_fixture(560)
        sys.exit()
    if 'baseband' in sys.argv:
        for a in (1, 2, 3, 4):
            for d in (10, 30, 50):
                bb = (HW / f'LM393_20k_D{d}_A{a}.cir').read_text(encoding='utf8').split('.options')[0]
                baseband(a, d, '* ' + bb)
        sys.exit()
    if 'quick' in sys.argv:
        bb = (HW / 'LM393_20k_D50_A4.cir').read_text(encoding='utf8').split('.options')[0]
        baseband(4, 50, '* ' + bb)
        cases = [('a4d50_p100', 4, 50, 100, 'reference', .5, 560),
                 ('a4d50_p22', 4, 50, 22, 'reference', .5, 560),
                 ('a4d50_open', 4, 50, 0, 'reference', .5, 560)]
    elif 'compare' in sys.argv:
        cases = [(f'a4d{d}_bjt', 4, d, 0, 'original', .5, 560) for d in (10, 50)]
    elif 'pads' in sys.argv:
        cases = [(f'a4d50_p{p}', 4, 50, p, 'reference', .5, 560) for p in (33, 47, 68, 82)]
    elif 'third' in sys.argv:
        cases = [('a4d50_third', 4, 50, 22, 'third', .5, 560)]
    else:
        rf_series = int(sys.argv[1]) if len(sys.argv) > 1 else 560
        pad = int(sys.argv[2]) if len(sys.argv) > 2 else 22
        cases = [(f'a{a}d{d}_final', a, d, pad, 'reference', .5, rf_series)
                 for a in (4, 1, 2, 3) for d in (10, 50, 30)]
        cases += [('a4d50_third', 4, 50, pad, 'third', .5, rf_series),
                  ('a4d50_fine', 4, 50, pad, 'reference', .25, rf_series)]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run, cases))
