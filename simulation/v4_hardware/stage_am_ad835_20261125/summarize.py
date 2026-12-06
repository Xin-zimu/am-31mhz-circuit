import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np


HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parents[2] / 'output/pdf/ad835_20261125'


def get(name):
    return json.loads((HERE / f'{name}_metrics.json').read_text(encoding='ascii'))


def show_waveforms(current_match=False):
    font = FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
    fig, axes = plt.subplots(3, 2, figsize=(11.7, 7.8))
    styles = [('v1', 'LM393 基带 v1 / V', 1, '#8240a5'), ('w', 'AD835 W 包络 / Vpp', 1, '#146fa5'),
              ('ant', '馈点电流包络 / mApp', 1000, '#216950')]
    cases = (('a2d50_392', None), ('a4d50_392', 'a4d50_bjt_392')) if current_match else (
        ('a4d10_final', 'a4d10_bjt'), ('a4d50_final', 'a4d50_bjt'))
    for col, (case, baseline_case) in enumerate(cases):
        record = get(case)
        data = np.genfromtxt(HERE / f'{case}_wave.csv', delimiter=',', names=True)
        for row, (node, label, scale, color) in enumerate(styles):
            ax = axes[row, col]
            ax.plot(data['t_us'], data[node]*scale, color=color, linewidth=1.45, label='AD835')
            if node == 'ant' and baseline_case:
                baseline = np.genfromtxt(HERE / f'{baseline_case}_wave.csv', delimiter=',', names=True)
                ax.plot(baseline['t_us'], 1000*baseline['ant'], color='#926127', linestyle='--', linewidth=1.1, label='2N3904')
                ax.legend(frameon=False, loc='upper right')
            ax.axvline(record['pulse_us'], color='#a4b4bf', linewidth=.8, linestyle=':')
            ax.set_xlim(-3, 16 if record['d'] == 10 else 40)
            ax.grid(alpha=.24)
            ax.spines[['top', 'right']].set_visible(False)
            if col == 0:
                ax.set_ylabel(label, fontproperties=font)
            if row == 0:
                ax.set_title(f"{record['a']} Vpp / {record['d']}% 占空比", fontproperties=font, fontsize=12)
            if row == 2:
                ax.set_xlabel('相对基带上升沿 / µs', fontproperties=font)
    load_label = '90 cm / 1812CS-392' if current_match else '90 cm / 旧 h90_nom 匹配'
    fig.suptitle(f'AD835 瞬态仿真  |  {load_label}', fontproperties=font, fontsize=17)
    fig.text(.08, .023, '参考模型输出的逐载波周期峰峰值。虚线为原分立调制及同一后级的仿真。', fontproperties=font, color='#4b657b')
    fig.subplots_adjust(left=.12, right=.98, top=.89, bottom=.13, wspace=.22, hspace=.32)
    filename = 'AD835_1812CS-392带载仿真波形.png' if current_match else 'AD835带载仿真波形.png'
    fig.savefig(OUTPUT / filename, dpi=170)
    plt.close(fig)


def show_results():
    rows = [get(f'a{a}d{d}_final') for a in (1, 2, 3, 4) for d in (10, 30, 50)]
    ref = get('a4d50_final')
    fine = get('a4d50_fine')
    clone = get('a4d50_third')
    bjt = get('a4d50_bjt')
    pad100 = get('a4d50_p100')
    open_load = get('a4d50_open')
    carrier = json.loads((HERE / f"carrier_{ref['rf_series_ohm']}_fit.json").read_text(encoding='ascii'))
    drift = max(abs(r['ant_high_drift_pct']) for r in rows)
    if drift >= 1 or any(abs(r['v1_vpp']-r['a']) > .02 for r in rows):
        raise RuntimeError('Verify the late envelope windows and v1 amplitude before summarizing')
    with (HERE / '矩阵结果.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        output = csv.DictWriter(stream, fieldnames=list(rows[0]))
        output.writeheader()
        output.writerows(rows)

    def table_row(label, record):
        ant = 1000*record['ant_hi'], 1000*record['ant_lo']
        w = f"{record['w_hi']:.3f}/{record['w_lo']:.3f}" if 'w_hi' in record else '—'
        return (f"| {label} | {record['v1_vpp']:.3f} | {w} | {1000*record['tp3_hi']:.2f}/{1000*record['tp3_lo']:.2f} | "
                f"{ant[0]:.2f}/{ant[1]:.2f} | {record['ant_m_pct']:.2f}% | {record['ant_rms_ma']:.3f} |")

    pads = [(f'AD835 参考 / 1 kΩ + {p} Ω', get(f'a4d50_p{p}')) for p in (33, 47, 68, 82)]
    def current_step(record):
        return 1000*(record['ant_hi']-record['ant_lo'])

    strongest = max([ref, pad100, *(r for _, r in pads)], key=current_step)
    near_original = get('a4d50_p33')

    def post_edge_min(name):
        wave = np.genfromtxt(HERE / f'{name}_wave.csv', delimiter=',', names=True)
        elapsed = wave['t_us']-get(name)['pulse_us']
        return 1000*float(np.min(wave['ant'][(elapsed >= 0) & (elapsed <= 2)]))
    stages = '\n'.join(table_row(label, record) for label, record in [
        ('原 2N3904 调制', bjt), (f"AD835 参考 / 1 kΩ + {ref['pad']} Ω", ref), *pads,
        ('AD835 参考 / 1 kΩ + 100 Ω', pad100), ('22 Ω 档 / 0.25 ns', fine), ('22 Ω 档 / 第三方模型', clone)])
    fit_rows = [get(name) for name in ('a4d50_bjt_392', 'a4d50_392', 'a2d50_392')]
    fit_table = '\n'.join(table_row(label, record) for label, record in zip(
        ('原 2N3904 / 4 Vpp', 'AD835 / 4 Vpp', 'AD835 / 2 Vpp'), fit_rows))
    half_ratio = current_step(fit_rows[2]) / current_step(fit_rows[1])
    matrix = '\n'.join(f"| {r['a']} / {r['d']}% | {r['v1_vpp']:.3f} | {r['pulse_us']:.3f} | "
                       f"{r['w_hi']:.3f}/{r['w_lo']:.3f} | {r['w_m_pct']:.2f}% | "
                       f"{1000*r['ant_hi']:.2f}/{1000*r['ant_lo']:.2f} | {r['ant_m_pct']:.2f}% |" for r in rows)
    text = f'''# AD835 调幅备选仿真

2026-11-26 更新 · ngspice 47 · 31 MHz 发射链路

接线见[完整展开原理图](../../../output/pdf/ad835_20261125/载波_基带_AD835调制_完整展开原理图.pdf)。

## 90 cm／1812CS-392 负载复核

沿用 [h90_392 匹配及后级](../stage_am_alt3_4_20261117/joint/h90_392.cir)，包含线圈模型、并联补偿、天线等效负载和 10 Ω 取样。AD835 保持 560 Ω／680 Ω 载波分压、1 kΩ／22 Ω 驱动接口。三组均为 50% 占空比及最大步长 0.5 ns。

| 电路或工况 | v1 仿真 Vpp | W 高/低 Vpp | 驱动输入高/低 mVpp | 馈点电流高/低 mApp | 馈点 m | 馈点总 RMS mA |
|---|---:|---:|---:|---:|---:|---:|
{fit_table}

AD835 的 2 Vpp 档馈点平台电流差为 4 Vpp 档的 **{half_ratio:.1%}**。这组比例只覆盖发射模型。近距离无线、6 m、实物调谐和电池端功耗待测。见[新版带载波形](../../../output/pdf/ad835_20261125/AD835_1812CS-392带载仿真波形.png)及[4 Vpp 导出数据](a4d50_392_metrics.json)。

复跑命令为 `py -3 run.py match392`。结果使用独立的 `*_392` 文件名。

## 11 月 25 日历史负载矩阵

以下各表沿用旧 `h90_nom`，加载电感模型为 4.775 µH。原数据继续用于比较衰减档、占空比和模型差异。见[历史带载波形](../../../output/pdf/ad835_20261125/AD835带载仿真波形.png)。

### 4 Vpp、50% 占空比对照

载波输入用 {ref['rf_series_ohm']} Ω / 680 Ω，芯片 Y1/Z 输入绝对最大峰值 **{max(abs(ref['rf_min']), abs(ref['rf_max'])):.3f} V**（含直流及谐波），Vpp 为 {ref['rf_vpp']:.3f} V。X1 高、低平台为 {ref['x_hi']:+.4f}/{ref['x_lo']:+.4f} V。AD835 输出空载夹具（1 MΩ）高、低平台为 {open_load['w_hi']:.3f}/{open_load['w_lo']:.3f} Vpp。

| 电路或工况 | v1 仿真 Vpp | W 高/低 Vpp | 驱动输入高/低 mVpp | 馈点电流高/低 mApp | 馈点 m | 馈点总 RMS mA |
|---|---:|---:|---:|---:|---:|---:|
{stages}

首测定为 **1 kΩ 串联、22 Ω 对地**，保留换阻焊位。33 Ω 对照档的馈点高低电流差为 {current_step(near_original):.2f} mApp，接近原分立方案的 {current_step(bjt):.2f} mApp。{strongest['pad']} Ω 档电流差最大，为 {current_step(strongest):.2f} mApp，馈点调制度降至 {strongest['ant_m_pct']:.2f}%。100 Ω 档的馈点调制度进一步降至 {pad100['ant_m_pct']:.2f}%。AD835 的 W 点可以形成目标包络。驱动接入后，馈点电流和调制度随衰减档变化，备选小板与原方案的整机表现仍需对照板测。

4 Vpp / 10% 档下降沿后 2 µs 内，馈点电流包络的最低值为 **{post_edge_min('a4d10_final'):.2f} mApp**，原分立方案为 **{post_edge_min('a4d10_bjt'):.2f} mApp**。22 Ω 档在参考模型中减小了原方案的下降沿下冲。

高、低平台取各平台上逐 RF 周期峰峰值的中位数，距离基带边沿至少 0.8 µs。调制度 `m=(高−低)/(高+低)`。馈点 RMS 按末段 100 µs 总波形计算。AD835 后段从直流工作点运行至 1.25 ms，只保存和统计 1.08 ms 之后的数据。12 点保存窗口前后半段的馈点高平台最大相对变化为 {drift:.3f}%。C4 在 0.25 ns 最大步长下仿真频率为 {carrier['frequency_hz']/1e6:.6f} MHz。第三方模型与参考模型使用相同的基带和载波回放信号，便于比较器件模型差异。

### 12 组调幅与馈点结果

| v1 设定 Vpp / 占空比 | v1 Vpp | 高脉宽 µs | W 高/低 Vpp | W 调制度 | 馈点高/低 mApp | 馈点调制度 |
|---|---:|---:|---:|---:|---:|---:|
{matrix}

## 供电与验证边界

- 基带段运行项目的 LM393 宏模型及 TI OPA197 宏模型，包含两个跟随器及 100 kΩ / 125 kΩ / 13 kΩ / 47 Ω 网络，X1 负载为 100 kΩ、2 pF、10 µA。X1 按 5 ns 网格重采样，PWL 对网格采样点的简化误差 ≤0.1 mV。C4 段用项目真实晶体、三个 2N3904 和 Y/Z 接口夹具自主起振，后段回放稳态波形（保留前 11 阶谐波，Y/Z 拟合残差 RMS {1e3*carrier['rf']['fit_rms_v']:.3f} mV），并运行 AD835 参考模型、两级驱动及 90 cm 天线等效网络。原分立调制对照运行带载 LM393，按其原负载校准值设置 v1 电位器。驱动供电仿真串接 50 mΩ 源内阻。
- AD835 参考模型依据手册的乘法比例、典型输入 RC/偏置及标称带宽构建。输出限流、实际双路幅相、芯片动态电流、寄生及直流转换器未建模。另跑原有第三方模型作对照，二点 `table` 限幅器件用等价的 `max/min` 表达式供 ngspice 解析。模型限制见[历史对照报告](../stage_am_ad835_2/AM-AD835.2_第三方模型双模型验证报告.md)。
- 标称 4 Vpp/50% 时 C4 和驱动的 +5 V 支路分别估计为 {carrier['supply_ma']:.2f} mA 和 {ref['vsup_ma']:.2f} mA，AD835 参考模型的每轨静态电流为 16 mA。后者为静态计算值。需用实物确认芯片动态电流、9 V 电池端 <500 mW、天线匹配及 6 m 接收端 v2 ≥4 Vpp。本轮以台式供电的电路参数画图。

可复跑脚本为 `run.py`。`carrier` 运行 C4 接口，`quick` 测近似空载和两挡衰减，`pads` 扫中间挡，`compare` 测原分立调制，`{ref['rf_series_ohm']} {ref['pad']}` 跑 12 点及模型/步长复核。网表、日志和逐载波周期包络 CSV 在本目录。
'''
    (HERE / 'AD835_仿真结果.md').write_text(text, encoding='utf-8')


if __name__ == '__main__':
    show_results()
    show_waveforms()
    show_waveforms(current_match=True)
