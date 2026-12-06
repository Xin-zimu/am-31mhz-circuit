"""重建元器件总表（库存驱动）。

事实源：AM31MHz_采购台账_基准_20261110_2008.xlsx「已有与未购买 / 采购明细」
需求源：04_缺料台账_20261117.xlsx「电阻 / 电容」+「可调与换值件」
购物车：2026-11-19 09:31 用户淘宝长截图，逐段切分核对，本项目 37 项、¥212.59。
        其中已下单的部分移入「在途订单」，其余仍为未付款。
在途  ：2026-11-25 18:33 淘宝订单截图（616×6879，切 8 段逐项核对），5 单已付款、已发货未收货，
        实付合计 ¥189.03。在途件不计入「在手」，单列「在途」列并参与缺口抵扣。
输出：05_元器件总表_20261125.xlsx / .md
"""
import os
import re
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'simulation/v4_hardware/procurement_20261031/AM31MHz_采购台账_基准_20261110_2008.xlsx'
LEDGER = ROOT / '项目管理/04_缺料台账_20261117.xlsx'
OUTX = Path(os.environ.get('BOM_XLSX', ROOT / '项目管理/05_元器件总表_20261125.xlsx'))
OUTM = Path(os.environ.get('BOM_MD', ROOT / '项目管理/05_元器件总表_20261125.md'))
TODAY = '2026-11-25'
RX_BOM = '../outputs/31mhz_1uh_rx_bom_20261125/31MHz_1uH_接收板BOM_20261125.xlsx'
TX_GUIDE = '../simulation/v4_hardware/stage_am_ad835_2/AD835备选小板接线与调试方案_20261125.md'

FONT = '微软雅黑'
THIN = Side(style='thin', color='BFBFBF')
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HDR_FILL = PatternFill('solid', fgColor='1F4E79')
HDR_FONT = Font(name=FONT, size=10, bold=True, color='FFFFFF')
BODY = Font(name=FONT, size=9)
BOLD = Font(name=FONT, size=9, bold=True)
F_DONE = PatternFill('solid', fgColor='E2EFDA')
F_TEACH = PatternFill('solid', fgColor='FFF2CC')
F_CART = PatternFill('solid', fgColor='DDEBF7')
F_SHIP = PatternFill('solid', fgColor='D9E1F2')
F_GAP = PatternFill('solid', fgColor='FCE4D6')
F_NO = PatternFill('solid', fgColor='EDEDED')
F_WARN = PatternFill('solid', fgColor='FFE699')
WRAP = Alignment(wrap_text=True, vertical='top')
CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)

BRANDS = {'YAGEO', 'VISHAY', 'Vishay', 'TI', 'onsemi', 'TDK', 'BOURNS', 'Rubycon',
          'KNSCHA', 'Dersonic', '风华', 'BOOMELE', 'XFCN', 'HCTL', '金航标', '长电',
          'LIMING', 'TOCOS', 'CCO', 'UNI-ROYAL', '华星机电', '莱联', 'G-Switch',
          'MYOUNG', '天球', '嘉立创'}
UNIT = {'k': 1e3, 'M': 1e6, 'p': 1, 'n': 1e3, 'u': 1e6, 'µ': 1e6, None: 1}


def parse_val(*texts):
    s = ' '.join(t or '' for t in texts)
    m = re.search(r'(\d+(?:\.\d+)?)\s*(k|M)?\s*Ω', s)
    if m:
        return 'R', round(float(m.group(1)) * UNIT[m.group(2)])
    m = re.search(r'(\d+(?:\.\d+)?)\s*(p|n|µ|u)F', s)
    if m:
        return 'C', round(float(m.group(1)) * UNIT[m.group(2)], 2)
    return None, None


def key_val(k):
    t = re.sub(r'（.*?）', '', str(k)).strip()
    m = re.match(r'^(\d+(?:\.\d+)?)\s*(k|M|p|n|u|µ)?', t)
    if not m:
        return None
    return float(m.group(1)) * UNIT[m.group(2)]


def split_spec(text):
    parts = [p.strip() for p in re.split(r'[；;]', text or '') if p.strip()]
    brand = next((p for p in parts if p in BRANDS), '')
    mpn = parts[0] if parts else ''
    rest = [p for p in parts[1:] if p != brand]
    return mpn, brand, '；'.join(rest)


def classify(name):
    if '电位器' in name or '微调' in name:
        return '微调 / 电位器'
    if '电阻' in name:
        return '电阻'
    if '电容' in name:
        return '电容'
    if any(k in name for k in ('电感', '线圈', '骨架', '磁芯')):
        return '电感与磁性'
    if any(k in name for k in ('三极管', '二极管', '运算', '比较器', '晶振', 'IC',
                               '放大器', '稳压', '开关')):
        return '半导体 / IC'
    if any(k in name for k in ('天线', '铜线', '尼龙', '鱼线', '夹线', '拉杆')):
        return '天线与机械'
    if '电池' in name:
        return '电源附件'
    return '连接器与结构'


# ---------- 1. 需求 ----------
wb4 = openpyxl.load_workbook(LEDGER, data_only=True)


def read_need(sheet):
    out = {}
    for row in wb4[sheet].iter_rows(min_row=4, values_only=True):
        k, need = row[0], row[1]
        if not isinstance(k, str) or not k.strip() or not isinstance(need, (int, float)):
            continue
        out[k.strip()] = dict(need=need, use=row[5] or '', tag=row[6] or '')
    return out


R_NEED = read_need('电阻')
C_NEED = read_need('电容')
C_NEED.setdefault('2.2p', dict(need=1, use='S04 晶体振荡板负载；CK 两档的低档', tag='已定值'))
C_NEED.setdefault('30p', dict(need=0, use='CTUNE 备档（电感偏低角点 CT2）', tag='备档'))
C_NEED.setdefault('39p', dict(need=0, use='CTUNE 备档（电感偏低角点 CT2）', tag='备档'))
C_NEED.setdefault('4.7n', dict(need=0, use='备用（老师件 472）', tag='无需求'))
C_NEED.setdefault('100u', dict(need=3, use='CVREF；去耦', tag='库存覆盖'))
C_NEED.setdefault('27p', dict(need=2, use='CT1 固定段（470nH 起点）', tag='须购'))
R_NEED.setdefault('953', dict(need=1, use='RMEAS，S05 独立 LC 板取样', tag='精度件 0.1%'))


def need_of(kind, val):
    table = {'R': R_NEED, 'C': C_NEED}.get(kind)
    if not table:
        return dict(need=None, use='', tag='')
    best = None
    for k, v in table.items():
        kv = key_val(k)
        if kv is not None and abs(kv - val) < 1e-6:
            best = v
            break
    return best or dict(need=None, use='', tag='')


# ---------- 2. 已到手 ----------
wbb = openpyxl.load_workbook(BASE, data_only=True)
stock = [dict(no=int(r[0]), group=r[1] or '', status=r[2] or '', name=r[3] or '',
              spec=r[4] or '', qty=r[5], src=r[7] or '', note=r[11] or '', ref=r[10] or '')
         for r in wbb['已有与未购买'].iter_rows(min_row=4, values_only=True)
         if isinstance(r[0], (int, float))]

wsp = wbb['采购明细']
hdr = [c.value for c in wsp[1]]
purch = {}
for r in wsp.iter_rows(min_row=2, values_only=True):
    d = dict(zip(hdr, r))
    if d.get('编号'):
        purch[int(d['编号'])] = d

rows = []
for s in stock:
    if s['group'].startswith('③'):
        continue
    m = re.search(r'(\d+)$', str(s['ref']))
    p = purch.get(int(m.group(1))) if m else None
    if p is None:
        key = (s['spec'] or '').split('；')[0].strip()
        p = next((v for v in purch.values()
                  if key and str(v.get('型号/商品选项') or '').strip() == key), None)
    mpn, brand, extra = split_spec(s['spec'])
    params = pkg = platform = shop = price = amount = order = ''
    if p:
        mpn = p.get('型号/商品选项') or mpn
        b = p.get('品牌') or ''
        brand = brand or ('' if ('未显示' in b or '未提供' in b) else b)
        params = p.get('标称参数/规格') or extra
        pkg = p.get('封装/引脚/包装') or ''
        platform = p.get('商城/平台') or ''
        shop = p.get('店铺/供应商') or ''
        order = p.get('购物车状态') or ''
        sub_, fre_, qty_ = p.get('商品小计(元)'), p.get('运费(元)'), p.get('总数量')
        if isinstance(sub_, (int, float)):
            amount = round(float(sub_) + float(fre_ or 0), 2)
            if isinstance(qty_, (int, float)) and qty_:
                price = round(amount / qty_, 4)
    else:
        params, platform = extra, ''
    shop = shop or s['src']
    kind, val = parse_val(s['name'], s['spec'])
    if '电位器' in s['name']:
        kind = None
    nd = need_of(kind, val) if kind else dict(need=None, use='', tag='')
    have = s['qty'] if isinstance(s['qty'], (int, float)) else None
    st = '已到手·老师发放' if s['group'].startswith('②') else '已到手·自购'
    if '封装不符' in (s['status'] or '') or any(k in (params + pkg) for k in ('SMD', '0805', '贴片')):
        st = '已到手·自购（封装不符）'
    rows.append(dict(cat=classify(s['name']), name=s['name'], mpn=mpn, brand=brand,
                     params=params, pkg=pkg, use=nd['use'] or '', need=nd['need'],
                     have=have, status=st, platform=platform, shop=shop, price=price,
                     amount=amount, order=order, note=s['note'][:300],
                     kind=kind, val=val))

# 2026-11-25：把「购物车…覆盖」的旧表述改为在途事实
for r in rows:
    r['use'] = (r['use'] or '').replace('直插位由购物车 16V 20 只覆盖',
                                        '直插位由 zave 直插 16V 5×11 20 只覆盖（在途）')

# ---------- 3. 购物车（2026-11-25：已下单的 26 项移入第 3b 节「在途」） ----------
CART = [
    ('天线与机械', '鱼线（尼龙拉线替代）', '0.3mm 约1000米', '天天特卖工厂', 1, 6.51, '3 条扶正 1 m 导体，禁用金属拉线', None),
    ('天线与机械', '双通六角尼龙柱 M2×30', 'M2×30（20只/白色）', '力烁旗舰店', 1, 2.78, 'PCB 隔离柱，不是天线 Ø30 垫高件', None),
    ('电容', '云母电容 11pF', 'CMDB2A11PJ 100V 11pF，脚距 P=6mm', '好博特', 1, 2.20, 'COUT 输出耦合', 1),
    ('微调 / 电位器', 'CYM1 可调电容 3/18P', '薄膜微调 3–18pF', '深圳赛格和泰电子', 3, 0.60, '微调备用件', None),
    ('电感与磁性', '1812CS-332X 贴片绕线电感', '1812，3.3µH', '猎芯商城', 2, 2.50, '加载电感对照：90cm 需并 68pF（在途）', 1),
    ('电感与磁性', '1812CS-392X 贴片绕线电感', '1812，3.9µH', '猎芯商城', 2, 4.50, '加载电感主选（固定 90–100cm，配 8.2pF）', 2),
    ('连接器与结构', '单面散热焊盘间距转接板', 'SOP-8 带散热焊盘转 DIP', '易津电子', 5, 0.30, '贴片件上万能板（OPA197 无散热焊盘，用不上）', None),
]
NOTE = {
    'RJ15': '冗余：已有 PY 10Ω 0.1%（10 只），建议删除',
    '100µF 16V': '脚距 2mm，万能板需掰脚；覆盖 100µF 直插缺口',
    '云母电容 11pF': '脚距 6mm，万能板需掰脚 90°，注意瓷片应力',
    'M2×30': '非天线 Ø30 垫高件，仅用于 PCB 固定',
    '953Ω': '两个历史订单均未成交（嘉立创已取消、淘宝未付款）；本轮购物车 ×10 未付款',
    '10Ω 0.1%': '芃赞 SKU 为 10 只包邮，×1 份＝10 只，满足台账「≥5 只」',
    '27pF': '精度 ±5%（台账要求 ±2%，±2% 无货源），降级须记录；×2 份＝20 只',
    '8.2pF': 'SKU 写 ±0.2、图上写 ±0.5，下单页须核对；392 加载电感的配套固定段',
    '2N3904': '标题写 S8550/SS8050，SKU 才是 2N3904；非 onsemi 原厂，RF 级优先用在手 BU 件',
    '78FR47K': '标题写 78FR15M/78FR22K，SKU 才是 47K；到货须逐只量电感（±10% 本就要测）',
    'CYM1': '3–18pF，覆盖不到 CK 的 2.4pF 档，勿当 CK 微调',
    'SOIC8 转直插': '需求 5 片（1 用+1 备+1 换档），当前 5 片',
    '单面散热焊盘': 'OPA197 是普通 SOIC-8 无 exposed pad；与 LHY-A 功能重叠，建议删',
}
cart_rows = []
for cat, name, spec, shop, qty, price, use, need in CART:
    kind, val = parse_val(name, spec)
    if cat.startswith('微调'):
        kind = None
    cart_rows.append(dict(cat=cat, name=name, mpn='', brand='', params=spec, pkg='',
                          use=use, need=need, have=0, status='购物车未付款',
                          platform='淘宝/天猫', shop=shop, price=price,
                          amount=round(price * qty, 2), order=f'购物车 {TODAY}（未付款）',
                          note=next((v for k, v in NOTE.items() if k in name), ''),
                          qty=qty, kind=kind, val=val))

# ---------- 3b. 在途订单（2026-11-25 截图核对） ----------
# 来源：D:\qq\wenjian\screenshot_20261125_183324.jpg（616×6879，切 8 段逐项核对）
# 明细项：(类别, 元件名, 规格/选项, 份数, 每份只数, 单价 元/份, 用途, 备注)
ORDERS = [
    dict(no='A1', platform='天猫', shop='risym旗舰店', paid=26.89, freight=0.0,
         ship='已揽件 · 预计 11-26 送达',
         note='1/4W 金属膜电阻 1% 100 只/份；36K、43Ω 两档 1.72，其余 1.68',
         items=[
             ('电阻', '金属膜电阻 15kΩ', '1/4W 1% 100只/份', 1, 100, 1.68, 'RMT 15k', ''),
             ('电阻', '金属膜电阻 51Ω', '1/4W 1% 100只/份', 1, 100, 1.68, 'RSOURCE 测试源终端（50Ω 改 51Ω，−2.0%）', ''),
             ('电阻', '金属膜电阻 150Ω', '1/4W 1% 100只/份', 1, 100, 1.68, 'RDE 末级发射极', ''),
             ('电阻', '金属膜电阻 200Ω', '1/4W 1% 100只/份', 1, 100, 1.68, 'REF 射随负载', ''),
             ('电阻', '金属膜电阻 1.2kΩ', '1/4W 1% 100只/份', 1, 100, 1.68, 'RDC（1.25k 改 1.2k，−4.0%）', ''),
             ('电阻', '金属膜电阻 30kΩ', '1/4W 1% 100只/份', 1, 100, 1.68, 'RHT 迟滞', ''),
             ('电阻', '金属膜电阻 3.3kΩ', '1/4W 1% 100只/份', 1, 100, 1.68, 'RMB', ''),
             ('电阻', '金属膜电阻 39kΩ', '1/4W 1% 100只/份', 1, 100, 1.68, 'RDB1（40k 改 39k，−2.5%）', ''),
             ('电阻', '金属膜电阻 430kΩ', '1/4W 1% 100只/份', 1, 100, 1.68, 'RFB G=44', ''),
             ('电阻', '金属膜电阻 390kΩ', '1/4W 1% 100只/份', 1, 100, 1.68, 'RFB G=40 对照档（不达标档）', ''),
             ('电阻', '金属膜电阻 36kΩ', '1/4W 1% 100只/份', 1, 100, 1.72, 'RMINJ（37k 改 36k，−2.7%）', ''),
             ('电阻', '金属膜电阻 2.2kΩ', '1/4W 1% 100只/份', 1, 100, 1.68, 'RPU1/RPU2 上拉', ''),
             ('电阻', '金属膜电阻 10Ω', '1/4W 1% 100只/份', 1, 100, 1.68, 'RSENSE（替代 0.1% 件）；须实测阻值代入计算', '用户 2026-11-25 裁定：以普通 10Ω 取代 0.1% 精密件'),
             ('电阻', '金属膜电阻 910Ω', '1/4W 1% 100只/份', 1, 100, 1.68, 'RMEAS 串联上段（910Ω ＋ 43Ω ＝ 953Ω）', '与 43Ω 串联拼 953Ω 取样电阻'),
             ('电阻', '金属膜电阻 43Ω', '1/4W 1% 100只/份', 1, 100, 1.72, 'RMEAS 串联下段（910Ω ＋ 43Ω ＝ 953Ω）', '与 910Ω 串联拼 953Ω 取样电阻'),
             ('连接器与结构', 'SOP8/10/16 贴片转直插转接板', 'SOP8 转接板（10个/份）', 1, 10, 1.61,
              'OPA197IDR（SOIC-8）上万能板', '替代原计划老虎鱼 LHY-A 5 片；数量 10 个 > 需 5，余量充足'),
         ]),
    dict(no='A2', platform='天猫', shop='宝锋欣奥维专卖店', paid=54.71, freight=0.0,
         ship='已发货 · 中通快递',
         note='购物车单价 23.96 → 实付 27.35（涨 14%）；买 2 只，1 用 1 备',
         items=[
             ('天线与机械', 'CB 短波手持对讲机天线', 'SMA 母头 27MHz，成品鞭', 2, 1, 27.35,
              '辐射体（成品鞭路线）', '与计划一致：用户 11-19 裁定放弃自制 1m 单极子'),
         ]),
    dict(no='A3', platform='淘宝', shop='南京新飞凡阻容感二极管', paid=72.40, freight=3.00,
         ship='已发货 · 韵达快递',
         note='含运费 ¥3.00；商品合计 ¥69.40',
         items=[
             ('电容', 'NP0/C0G 独石电容 68pF', 'CC4 火烛 C0G/NP0 68pF（10只/份）', 1, 10, 7.66, '天线匹配（332 档配套）', ''),
             ('电容', 'NP0/C0G 独石电容 47pF', 'CC4 火烛 C0G/NP0 47pF（10只/份）', 1, 10, 7.66, 'CENV 包络滤波', ''),
             ('电容', 'NP0/C0G 独石电容 27pF', 'CC4 火烛 C0G/NP0 27pF（10只/份）', 1, 10, 7.66,
              'CT1 固定段（470nH 起点：27p ∥ 微调 11.09p）',
              '精度 ±5%（台账要求 ±2%，无货源，降级须记录）；原计划 2 份，实买 1 份'),
             ('电容', 'NP0/C0G 独石电容 22pF', 'CC4 火烛 C0G/NP0 22pF（10只/份）', 2, 10, 7.66,
              'CT1 固定段（电感偏高角点）+ 天线匹配', '×2 份＝20 只'),
             ('电容', 'NP0/C0G 独石电容 10pF', 'CC4 火烛 C0G/NP0 10pF（10只/份）', 1, 10, 7.66, '天线匹配', ''),
             ('电容', 'NP0/C0G 独石电容 8.2pF', '阶梯价 0.5p 档 8.2pF（10只/份）', 1, 10, 8.44,
              '天线匹配 C_ant（392 档配套固定段）', '比购物车 8.33 贵 0.11'),
             ('微调 / 电位器', '陶瓷微调电容 5~20pF', 'Φ5 陶瓷 100V 5~20pF【黄】全铜', 1, 1, 15.00,
              'CTUNE1/2（替代 BFC280905217）',
              '替代原购物车 CCW12 3.5–20pF（¥18.80）省 3.80；只买 1 只，CTUNE1/2 需 2 只'),
         ]),
    dict(no='A4', platform='天猫', shop='zave旗舰店', paid=17.68, freight=0.0,
         ship='已揽件 · 预计 11-26 送达',
         note='明细合计 17.67，实付 17.68（页面四舍五入）',
         items=[
             ('电容', '铝电解电容 100µF 16V 直插', '直插 16V 5×11mm（20只/份）', 1, 20, 2.30,
              'CVREF / 去耦', '直插件，终于是能装的封装，覆盖原先 SMD 装不上的缺口'),
             ('微调 / 电位器', '3296W 多圈微调 20kΩ', '3296W 203（20kΩ）5个/份', 2, 5, 3.99,
              'RVRF；RVAT/RVAB 幅度调节', '×2 份＝10 只'),
             ('微调 / 电位器', '3296W 多圈微调 10kΩ', '3296W 103（10kΩ）5个/份', 1, 5, 3.70,
              'RVDT/RVDB 占空比分压', ''),
             ('半导体 / IC', '2N3904 直插 NPN', 'TO-92（50只/份）', 1, 50, 3.69,
              'Q1/QB/QG/QM/QCE/QEF + 接收 3 只', '标题写 S8550/SS8050，SKU 才是 2N3904；非 onsemi 原厂'),
         ]),
    dict(no='A5', platform='天猫', shop='特加特数码专营店', paid=17.35, freight=0.0,
         ship='已揽件 · 预计 11-27 送达',
         note='明细合计 17.34，实付 17.35（页面四舍五入）',
         items=[
             ('连接器与结构', 'SMA 公转母射频转接线 RG316', '0.5m，SMA 内螺内针转 SMA 内螺内针', 2, 1, 8.67,
              '同轴跳线；外皮参与共模，长度须记录', ''),
         ]),
    dict(no='B1', platform='天猫', shop='risym旗舰店', paid=6.72, freight=0.0,
         ship='待发货 · 预计 11-27 送达',
         note='补齐 AD835 小板缺的四个阻值，均为 1/4W 1% 100 只/份',
         items=[
             ('电阻', '金属膜电阻 22Ω', '1/4W 1% 100只/份', 1, 100, 1.68,
              'AD835 板驱动接入点对地；接收板 Q1 基极防振（2×43Ω 并联亦可达 21.5Ω）', ''),
             ('电阻', '金属膜电阻 47Ω', '1/4W 1% 100只/份', 1, 100, 1.68,
              'AD835 基带跟随器 B 输出串到 X1', ''),
             ('电阻', '金属膜电阻 560Ω', '1/4W 1% 100只/份', 1, 100, 1.68,
              'AD835 板 C4 载波接口串联（TP2 → RF 节点）', ''),
             ('电阻', '金属膜电阻 680Ω', '1/4W 1% 100只/份', 1, 100, 1.68,
              'AD835 板 RF 节点对地，提供偏置电流回路', ''),
         ]),
    dict(no='B2', platform='天猫', shop='CAICOS旗舰店', paid=4.00, freight=0.0,
         ship='待发货 · 预计 11-28 送达',
         note='0204 色环 1 µH，50 只/份；无 Q 指标',
         items=[
             ('电感与磁性', '1 µH 直插电感（0204 色环）', 'AL0204 1µH 50只/份', 1, 50, 4.00,
              '接收首板 L1（Q1 集电极单调谐回路）',
              '**无 Q 规格书**；2026-11-26 复核显示 Q 应落在 25–35，Q≥40 会使 Q1 削顶、v2 反降，到货须实测'),
         ]),
    dict(no='B3', platform='淘宝', shop='星展电子科技', paid=25.90, freight=0.0,
         ship='待发货',
         note='4 路可调稳压模块，输入 DC 14–36 V',
         items=[
             ('电源附件', '4路可调稳压模块（降压型）', '4 路可调，单路 3A，输入 DC 14–36V', 1, 1, 25.90,
              '台架 ±5V 替代源（正可调 1.25–25V、负可调 −1～−10V）',
              '**不作为验收电源**：输入下限 14 V 与 9V/4×AA 电池不兼容；模块内芯片无法证明在立创/得捷目录内'),
         ]),
    dict(no='B4', platform='淘宝', shop='深圳市义胜电子店', paid=50.00, freight=0.0,
         ship='已发货 · 中通快递',
         note='发射调制关键件落地；同批次含新料年份',
         items=[
             ('半导体 / IC', 'AD835ANZ 模拟乘法器', 'PDIP-8，四象限乘法器，±5 V', 1, 1, 50.00,
              '发射调制小板（W = 载波 × 基带，产生 AM 包络）',
              '到货先断开后级、限流 ±5 V 单测：X1=0 时 W 应有连续载波，再接 20 kHz 基带看两档平台'),
         ]),
]

# 需（台帐要求）覆盖：这些件不在 04 台账的「电阻/电容」值表里
NEED_OVERRIDE = {'2N3904': 9, '陶瓷微调电容': 2, 'CB 短波': 1, 'SOP8/10/16': 5,
                 'SMA 公转母': 2, '金属膜电阻 10Ω': 5, '金属膜电阻 910Ω': 1,
                 '金属膜电阻 43Ω': 1, '金属膜电阻 22Ω': 1, '金属膜电阻 47Ω': 1,
                 '金属膜电阻 560Ω': 1, '金属膜电阻 680Ω': 1, '1 µH 直插电感': 1}

order_rows = []
for od in ORDERS:
    for cat, name, spec, packs, per, unit, use, note in od['items']:
        kind, val = parse_val(name, spec)
        if cat.startswith('微调'):
            kind = None
        nd = need_of(kind, val) if kind else dict(need=None, use='', tag='')
        need = nd['need']
        for k, v in NEED_OVERRIDE.items():
            if k in name:
                need = v
        order_rows.append(dict(
            cat=cat, name=name, mpn='', brand='', params=spec, pkg='',
            use=use or nd['use'], need=need, have=0, transit=packs * per,
            status='在途·已付款', platform=od['platform'], shop=od['shop'],
            price=unit, amount=round(unit * packs, 2),
            order=f"{od['no']} {od['platform']}/{od['shop']}（{od['ship']}）",
            note=note, packs=packs, per=per, ono=od['no'], kind=kind, val=val))
ORDERS_BY_NO = {od['no']: od for od in ORDERS}


# ---------- 4. 缺口：按值聚合（在手 ＋ 在途） ----------
# 2026-11-19 用户裁定：这两个值的直插缺口由库存/已购件覆盖，缺口按 0 计。
# 不把 0805 贴片计入「可覆盖数量」（它确实装不进直插位），而是明确标注为裁定覆盖。
# 注意单位：本脚本内部统一折算到 pF。100nF = 100×1e3 = 100000 pF；100µF = 100×1e6 = 1e8 pF。
RULED = {('C', 100e3): '2026-11-19 用户裁定：直插 100nF 由库存直插 104 覆盖，缺口按 0 计',
         ('C', 100e6): '2026-11-25 更新：直插 100µF 已下单 zave 16V 5×11mm 20 只（在途），缺口按 0 计'}
pool, tpool = {}, {}
for r in rows:
    if r['kind'] and isinstance(r['have'], (int, float)) and '封装不符' not in r['status']:
        pool[(r['kind'], r['val'])] = pool.get((r['kind'], r['val']), 0) + r['have']
for r in order_rows:
    if r['kind'] and isinstance(r['transit'], (int, float)):
        tpool[(r['kind'], r['val'])] = tpool.get((r['kind'], r['val']), 0) + r['transit']
for r in rows + order_rows + cart_rows:
    if r['need'] is None or not r['kind']:
        r['gap'] = None
        continue
    r['gap'] = max(0, r['need']
                   - pool.get((r['kind'], r['val']), 0)
                   - tpool.get((r['kind'], r['val']), 0))
    ruled = RULED.get((r['kind'], r['val']))
    if ruled:
        r['gap'] = 0
        r['note'] = (r['note'] + '；' if r['note'] else '') + ruled
for r in cart_rows:
    if r['need'] is None:
        continue
    if r['kind'] is None:
        r['gap'] = r['need']
for r in order_rows:
    # 无数值型需求的件（转接板、天线、微调电容、三极管）按「需 − 在途」直接判断
    if r['gap'] is None and r['need'] is not None:
        r['gap'] = max(0, r['need'] - (r.get('transit') or 0))

# ---------- 5. xlsx ----------
wb = openpyxl.Workbook()
wb.remove(wb.active)
COLS = ['序号', '类别', '元件名称', '型号 / 料号', '品牌', '关键参数', '封装 / 尺寸',
        '位号 / 用途', '需', '在手', '在途', '缺口', '状态', '平台', '店铺 / 供应商',
        '单价(元)', '金额(元)', '单据 / 日期', '备注 / 核对提示']
WIDTHS = [5, 13, 24, 26, 11, 30, 20, 24, 6, 6, 6, 6, 20, 11, 20, 8, 8, 22, 36]


def sheet_title(ws, text, sub, ncol):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
    c = ws.cell(row=1, column=1, value=text)
    c.font = Font(name=FONT, size=15, bold=True, color='1F4E79')
    c.alignment = Alignment(vertical='center')
    ws.row_dimensions[1].height = 30
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncol)
    c = ws.cell(row=2, column=1, value=sub)
    c.font = Font(name=FONT, size=9, color='595959')
    c.alignment = Alignment(vertical='center', wrap_text=True)
    ws.row_dimensions[2].height = 28


def sheet_head(ws, row, cols, widths):
    for i, (t, w) in enumerate(zip(cols, widths), start=1):
        c = ws.cell(row=row, column=i, value=t)
        c.font, c.fill, c.border, c.alignment = HDR_FONT, HDR_FILL, BOX, CENTER
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[row].height = 30
    return row + 1


def paint(cell, st):
    if '封装不符' in st:
        cell.fill = F_WARN
    elif st.startswith('已到手·自购'):
        cell.fill = F_DONE
    elif st.startswith('已到手·老师'):
        cell.fill = F_TEACH
    elif st.startswith('在途'):
        cell.fill = F_SHIP
    elif st.startswith('购物车'):
        cell.fill = F_CART
    elif '无货源' in st or '不买' in st:
        cell.fill = F_NO
    else:
        cell.fill = F_GAP


ws = wb.create_sheet('00_说明')
sheet_title(ws, '元器件总表 · 重建版',
            f'库存日期 {TODAY}　｜　当前施工缺料见 04 页及接收板独立 BOM', 6)
TXT = [
    ('B', '一、为什么重建'),
    ('', '04 台账的「电容」「电阻」是需求驱动的表：只有网表用到的值才会出现一行。它因此漏掉了 2.2pF、30pF、39pF、4.7nF 四个已在手件，也漏掉 100µF 整行——凭 04 表判断库存必然出错（2026-11-19 已实际误判两次）。本表改为库存驱动：一件实物一行，无论有无需求。'),
    ('B', '二、数据源与优先级'),
    ('', '① 在手、型号、价格、订单：AM31MHz_采购台账_基准_20261110_2008.xlsx →「已有与未购买」「采购明细」'),
    ('', '② 库存表「需」列沿用 11 月 17 日台账用于追溯。收发首板使用 04 页现行条目、1 µH 接收板 BOM 和 AD835 小板接线表。'),
    ('', '③ 购物车：2026-11-19 09:31 淘宝长截图（1256×18402，切 14 段逐项核对），原 37 项、合计 ¥212.59，'
          '其中 26 项已于 11-20 前后下单，见 02 表；余 11 项未付款，见 03 表'),
    ('', '④ 在途：2026-11-25 18:33 淘宝订单截图（616×6879，切 8 段逐项核对），5 单 29 行、实付 ¥189.03，'
          '已付款已发货未收货。全部计入「在途」列，不计入「在手」'),
    ('B', '三、状态定义（互斥）'),
    ('', '已到手·自购　　钱已付、货已到（2026-11-10 两批，实付 ¥62.11 + ¥214.43）→ 计入在手'),
    ('', '已到手·自购（封装不符）　件在手但装不上（100nF 0805 贴片、100µF SMD）→ 计入数量，不计可用'),
    ('', '已到手·老师发放　老师发的件，不计采购成本 → 计入在手'),
    ('', '在途·已付款　　钱已付、货在路上（2026-11-25 核对 5 单）→ 不计入在手，但抵扣缺口，见 02 表'),
    ('', '库存覆盖　　缺口已由在手件或已裁定方案覆盖，不再下单（100nF 直插 104）'),
    ('', '购物车未付款　　已在购物车、尚未结算 → 不计入在手，见 03 表'),
    ('', '须购·未下单 / 无货源·暂缓 / 不买·已裁定　见 04 表'),
    ('B', '四、缺口算法'),
    ('', '缺口 = MAX(0, 需 − 同值在手合计 − 同值在途合计)。同值在手合计 = 该值所有「已到手·自购 / 老师发放」行之和，'
          '不含封装不符行、不含购物车行。2026-11-25 起把在途并入抵扣，否则已下单件会被误报成缺口。'),
    ('B', '五、2026-11-19 已裁定的旧不一致（原文保留，结论已更新）'),
    ('', '1) 1nF 同一料号 K102J15C0GF5TH5，采购明细记 VISHAY，已有与未购买记 YAGEO —— 仍待实物核对'),
    ('', '2) 100nF 原按直插下单、实收 0805 贴片；100µF 同样买到 SMD —— '
          '**已裁定**：直插 100nF 由库存 104 覆盖；100µF 于 2026-11-25 补下 zave 直插 20 只（在途），'
          '两项缺口均按 0 计'),
    ('', '3) 旧 953Ω 精密件已从购物车移除，旧夹具可用 A1 在途的 910Ω 和 43Ω 实测配对。'),
    ('', '4) 2.2kΩ / 3.3kΩ / 15kΩ / 30kΩ 四项 —— **2026-11-25 已下单到货（在途）**，各 100 只，原缺口关闭'),
    ('', '5) 10Ω 0.1% 原记「仅 1 只」有误 —— 芃赞 SKU 为 10 只包邮，×1 份＝10 只，满足「≥5 只」；'
          '**但截至 2026-11-25 仍未下单**'),
    ('', '6) CTUNE 固定段原写 30/39 pF（132-17L 460nH 时代）—— '
          '**470nH 起点应为 27/33 pF**（∥ 微调 11.09/12.38 pF）；30/39 pF 转为电感角点备档'),
    ('', '7) ① 批（序号 1–10）只有合计 ¥62.11，无逐项单价，本表不完全分摊'),
    ('B', '六、2026-11-25 新增核对结论'),
    ('', '1) 5 单 29 行已在途，实付 ¥189.03；购物车由 37 项降至 11 项，其余 26 项已下单'),
    ('', '2) 11-21 报销清单曾把 7 单并作一批，其中硕骑士 ¥8.22、南京新飞凡 ¥21.97 两单的明细与 11-19 版表内'
          '已有行完全吻合，属 11-19 之前订单，**不得重复计入**'),
    ('B', '七、2026-11-26 收发首板备料'),
    ('', '接收机采用单调谐，1 µH 电感订单待查，3.3 pF 和 80 kΩ 待补。唯一一只已付款在途的 5–20 pF 微调用于 CT1。'),
    ('', 'AD835ANZ 与台架 ±5 V 供电待确认。1 µH 接收板逐位号的在手和在途使用独立 BOM。'),
]
r = 4
for kind, text in TXT:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
    c = ws.cell(row=r, column=1, value=text)
    c.font = Font(name=FONT, size=11 if kind == 'B' else 9, bold=(kind == 'B'),
                  color='1F4E79' if kind == 'B' else '000000')
    c.alignment = Alignment(wrap_text=True, vertical='top')
    if kind != 'B':
        ws.row_dimensions[r].height = max(18, 14 * (len(text) // 62 + 1))
    r += 1
for i, w in enumerate([8, 18, 18, 18, 16, 34], start=1):
    ws.column_dimensions[get_column_letter(i)].width = w

ws = wb.create_sheet('01_元器件总表')
sheet_title(ws, '01 元器件总表（库存驱动，一件一行）',
            '绿＝已到手自购｜黄＝老师发放｜橙黄＝封装不符｜蓝灰＝在途已付款（不计入在手，但抵缺口）'
            '｜蓝＝购物车未付款｜橙色＝须购缺口', len(COLS))
r = sheet_head(ws, 3, COLS, WIDTHS)
order_key = {'半导体 / IC': 1, '电阻': 2, '电容': 3, '微调 / 电位器': 4, '电感与磁性': 5,
             '连接器与结构': 6, '天线与机械': 7, '电源附件': 8}
STAT_RANK = {'已到手': 0, '在途': 1, '购物车': 2}
allrows = rows + order_rows + cart_rows
allrows.sort(key=lambda x: (order_key.get(x['cat'], 99),
                            STAT_RANK.get(x['status'][:3], 9),
                            x.get('val') or 0, str(x['name'])))
for i, d in enumerate(allrows, start=1):
    vals = [i, d['cat'], d['name'], d['mpn'], d['brand'], d['params'], d['pkg'], d['use'],
            d['need'] if d['need'] is not None else '',
            d['have'] if d['have'] is not None else '',
            d.get('transit') or '',
            d['gap'] if d['gap'] is not None else '',
            d['status'], d['platform'], d['shop'], d['price'], d['amount'],
            d['order'], d['note']]
    for j, v in enumerate(vals, start=1):
        c = ws.cell(row=r, column=j, value=v)
        c.font, c.border = BODY, BOX
        c.alignment = CENTER if j in (1, 9, 10, 11, 12, 16, 17) else WRAP
    paint(ws.cell(row=r, column=13), d['status'])
    if isinstance(d['gap'], (int, float)) and d['gap'] > 0:
        cell = ws.cell(row=r, column=12)
        cell.fill = F_GAP
        cell.font = Font(name=FONT, size=9, bold=True, color='C00000')
    r += 1
ws.freeze_panes = 'D4'
ws.auto_filter.ref = f'A3:{get_column_letter(len(COLS))}{r-1}'

ws = wb.create_sheet('02_在途订单')
_paid = sum(od['paid'] for od in ORDERS)
sheet_title(ws, '02 在途订单（2026-11-25 核对，已付款、已发货、未收货）',
            f'{len(ORDERS)} 单、{len(order_rows)} 行、实付合计 ¥{_paid:.2f}。'
            '在途件不进「在手」，但已计入 01 表「在途」列并抵扣缺口。'
            '单价为「每份」价，小计＝单价×份数；实付合计比明细多 ¥3.03 ＝ 运费 ¥3.00 ＋ 平台逐项取整 ¥0.03。', 11)
cols1 = ['序号', '订单', '平台 / 店铺', '商品', '规格 / 选项', '份数', '数量(只)',
         '单价(元)', '小计(元)', '对应位号 / 用途', '物流 / 备注']
r = sheet_head(ws, 3, cols1, [5, 6, 22, 26, 32, 6, 8, 8, 8, 30, 40])
n = 0
for od in ORDERS:
    for d in [x for x in order_rows if x['ono'] == od['no']]:
        n += 1
        vals = [n, od['no'], od['platform'] + ' / ' + od['shop'], d['name'], d['params'] or '',
                d['packs'], d['transit'], d['price'], d['amount'], d['use'],
                (od['ship'] + ('；' + d['note'] if d['note'] else ''))]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=j, value=v)
            c.font, c.border = BODY, BOX
            c.alignment = CENTER if j in (1, 2, 6, 7, 8, 9) else WRAP
        r += 1
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
    c = ws.cell(row=r, column=1,
                value=f"{od['no']} {od['shop']}　实付款 ¥{od['paid']:.2f}"
                      + (f"（含运费 ¥{od['freight']:.2f}）" if od['freight'] else '')
                      + (f"　｜　{od['note']}" if od['note'] else ''))
    c.font, c.alignment = BOLD, WRAP
    ws.cell(row=r, column=9, value=round(sum(x['amount'] for x in order_rows
                                             if x['ono'] == od['no']), 2)).font = BOLD
    for j in range(1, 12):
        ws.cell(row=r, column=j).fill = F_SHIP
    r += 1
ws.cell(row=r, column=1, value='合计').font = BOLD
ws.cell(row=r, column=9, value=round(sum(x['amount'] for x in order_rows), 2)).font = BOLD
ws.cell(row=r, column=11, value=f'实付合计 ¥{_paid:.2f}').font = BOLD
ws.freeze_panes = 'A4'

ws = wb.create_sheet('03_购物车未付款')
sheet_title(ws, '03 购物车未付款清单（2026-11-25 余量）',
            f'共 {len(cart_rows)} 项，合计 ¥{sum(x["amount"] for x in cart_rows):.2f}（页面券后单价 × 份数，未含运费）。'
            '本页任何一件都不算在手。原 37 项中已有 26 项下单，移入 02 表；'
            'CCW12 微调电容与老虎鱼 LHY-A 转接板已由下单件替代，自购物车删除。', 10)
cols2 = ['序号', '类别', '商品', '规格 / 选项', '店铺', '份数', '单价(元)', '小计(元)',
         '对应位号 / 用途', '判定 / 备注']
r = sheet_head(ws, 3, cols2, [5, 13, 26, 36, 20, 7, 9, 9, 26, 40])
for i, d in enumerate(cart_rows, start=1):
    vals = [i, d['cat'], d['name'], d['params'], d['shop'], d['qty'], d['price'],
            d['amount'], d['use'], d['note'] or '保留']
    for j, v in enumerate(vals, start=1):
        c = ws.cell(row=r, column=j, value=v)
        c.font, c.border = BODY, BOX
        c.alignment = CENTER if j in (1, 6, 7, 8) else WRAP
    if d['note'].startswith('冗余'):
        for j in range(1, 11):
            ws.cell(row=r, column=j).fill = F_GAP
    r += 1
ws.cell(row=r, column=1, value='合计').font = BOLD
ws.cell(row=r, column=8, value=round(sum(x['amount'] for x in cart_rows), 2)).font = BOLD
ws.freeze_panes = 'A4'

GAPS = [
    ('电感', '1 µH 射频电感', '直插，1 只，Q₃₁ 目标 25–35', '接收首板 L1',
     '**已下单 B2（0204 色环 50 只，在途）**。0204 无 Q 规格书；2026-11-26 复核：Q≈30 时 v2 最好，'
     'Q≥40 会使 Q1 集电极摆幅超 9 V 轨而削顶、v2 反降 1.4 V。到货先测谐振带宽反算 Q，落在 25–35 再用'),
    ('电容', '3.3 pF C0G/NP0', '直插，1 只，±0.25 pF', '接收首板 CIN2',
     '**不再采购，用 2×2.2 pF 并联（4.4 pF）替代**（在手 10 只）。复核：CT1 落在 8.3 pF 仍可把峰值'
     '调到 31.00 MHz，v2 与 3.3 pF 相差 ≤0.2 V；等效串联 4.21 pF，容差 ±0.35 pF 由 CT1 吸收'),
    ('电阻', '80 kΩ', '1%，直插，1 只', '接收首板 RFB1',
     '**不再采购，用 2×39 kΩ 串联（78 kΩ）**（A1 在途 100 只），增益 8.8；'
     '若在 RFB1 串 20 kΩ 多圈微调，则增益 8.8–10.8 可调'),
    ('电容', '5–20 pF 微调', '1 只', '接收首板 CT1',
     'A3 已付款在途，到货核脚距。用 4.4 pF 替代 CIN2 时 CT1 起点约 8.3 pF（行程中部）'),
    ('IC', 'AD835ANZ', 'PDIP-8，1 只', '发射调制小板',
     '**已下单 B4（2026-11-26，¥50，已发货）**。到货先断开后级、限流 ±5 V 单测：X1=0 时 W 应有连续载波，'
     '再接 20 kHz 基带看两档平台（仿真预期 1.53/0.91 Vpp）。供电方案仍未定：4×AA＋LP2950＋LM2776 或 9 V＋TPS62163'),
    ('电源', '±5 V 电池方案', '4×AA＋LP2950＋LM2776，或 9 V＋TPS62163', '发射整机供电',
     '两套方案均未下单。B3 的 4 路可调模块（¥25.90）**只作台架 ±5 V 源**：输入下限 14 V，'
     '与 9 V／4×AA 不兼容；模块内芯片无法证明在立创/得捷目录内，不进验收件'),
    ('电容', '27pF C0G', '±2%、50V、直插，3 只', '旧双调谐 CT1 固定段',
     '**已下单 A3（10 只，在途）**；实际收到 ±5% 件，±2% 无货源，降级须在报告里写明'),
    ('电容', '2.7pF（CK 第二档）', 'C0G ±0.25pF', '旧双调谐 CK 腔间耦合',
     '仍未购。2.2pF 在手 10 只可作第一档（网表 2.485pF，−11%）；'
     'CCW12（3.5–20pF）与 CYM1（3–18pF）都到不了 2.4pF，不能当 CK 微调用'),
    ('电容', '直插 100nF', '—', 'CCOUP1 等直插位',
     '**2026-11-19 用户裁定：由库存直插 104 覆盖，不另购**（缺口按 0 计）'),
    ('电容', '直插 100µF', '16V、5×11mm、直插', 'CVREF 等',
     '**已下单 A4（20 只，在途）**，直插封装，替代原先装不上的 SMD 件'),
    ('电容', 'CTUNE 微调电容第 2 只', '5–20pF，≥100V', '旧双调谐 CTUNE1/CTUNE2',
     '旧双调谐需求。现行接收首板只用一只'),
    ('电阻', '10Ω 0.1% 非绕线', '≥0.25W，5 只以上', 'RSENSE',
     '**缺口关闭（替代方案）**：2026-11-25 用户裁定用 A1 的普通 10Ω/1%/100 只。'
     '代价与要求：① 须用万用表实测每只阻值代入 RSENSE 计算，别用标称值；'
     '② 金属膜非绕线满足要求，但温漂约 ±50ppm/℃，比 0.1% 精密件差一档，'
     '长时间大电流测量应在报告里注明漂移'),
    ('电阻', '953Ω 0.1%', '1/4W 级', 'RMEAS（S05 独立 LC 板）',
     '**缺口关闭（串联拼）**：910Ω ＋ 43Ω ＝ 953Ω，两只都在 A1 在途件里（各 100 只）。'
     '串联后精度为两只 1% 的合成误差（最坏 1.4%，典型 1%），须实测合成值后再标定；'
     'RMEAS 属独立 LC 板直流取样，串接带来的引线电感不影响 31MHz 主通路'),
    ('电感', '78FR47K-RC', 'Bourns 470nH 轴向，2 只', '旧双调谐 L1/L2',
     '**不买，换方案（2026-11-25 用户裁定）**。原方案代价 −1.75dB(Q31=40)／−4.89dB(Q31=25)，'
     '本轮备料按 1 µH 单调谐首板执行'),
    ('连接器', 'SOIC-8→DIP-8 转接板', '1.27mm 逐脚直通，5 块', 'OPA197IDR 上板',
     '**已下单 A1（risym SOP8 转接板 10 个，在途）**，替代原老虎鱼 LHY-A 5 片方案'),
    ('天线', '加载电感 392 + 8.2pF', '1812CS-392X 3.9µH ＋ 8.2pF C0G', 'LTUNE（发射天线）',
     '8.2pF **已下单 A3（在途）**；392X 贴片电感仍在购物车未付款'),
    ('天线', 'NanoVNA-H4', '含开路/短路/负载校准件', '第三批仪器',
     '暂不买：改用扫频+检波法，或借实验室 VNA'),
    ('天线', 'Ø30mm 尼龙垫高柱', '8 个，高度一致', '径向线末端离桌 0.83m',
     '可用瓶盖/PVC 管段替代；M2×30 隔离柱不适用'),
]
ws = wb.create_sheet('04_须购缺口')
sheet_title(ws, '04 须购缺口（合并 04 台账要求、下单核对与购物车余量）',
            '标「已下单」＝在 02 表在途，不要重复买；标「仍未下单」＝钱还没花，是真缺口', 5)
r = sheet_head(ws, 3, ['类别', '缺什么', '规格要求', '用在哪儿', '现状 / 处理'],
               [9, 26, 30, 24, 56])
for row_ in GAPS:
    for j, v in enumerate(row_, start=1):
        cell = ws.cell(row=r, column=j, value=v)
        cell.font, cell.border, cell.alignment = BODY, BOX, WRAP
    r += 1
ws.freeze_panes = 'A4'

ws = wb.create_sheet('05_状态汇总')
sheet_title(ws, '05 状态汇总', '件数＝在手＋在途；金额按「金额」列合计（老师件计 0）', 4)
r = sheet_head(ws, 3, ['状态', '行数', '件数', '金额(元)'], [26, 8, 10, 12])
agg = {}
for d in allrows:
    a = agg.setdefault(d['status'], [0, 0, 0.0])
    a[0] += 1
    a[1] += (d['have'] or 0) + (d.get('transit') or 0)
    a[2] += d['amount'] if isinstance(d['amount'], (int, float)) else 0
for st, (n, q, m) in agg.items():
    for j, v in enumerate([st, n, q, round(m, 2)], start=1):
        c = ws.cell(row=r, column=j, value=v)
        c.font, c.border = BODY, BOX
        c.alignment = CENTER if j > 1 else WRAP
    paint(ws.cell(row=r, column=1), st)
    r += 1
for label, val in [('① 批（序号1–10）实付合计（无逐项单价，未分摊）', 62.11),
                   ('①B 批（序号49–84）实付合计（商品 ¥211.43 ＋ 运费 ¥3.00）', 214.43),
                   ('在手现金口径合计', 276.54),
                   (f'在途实付合计（{len(ORDERS)} 单 {len(order_rows)} 行，含运费 ¥3.00）',
                    round(sum(od['paid'] for od in ORDERS), 2)),
                   ('已花现金合计（在手 ＋ 在途）',
                    round(276.54 + sum(od['paid'] for od in ORDERS), 2)),
                   ('购物车待付合计（未下单，未含运费）',
                    round(sum(x['amount'] for x in cart_rows), 2))]:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)
    c = ws.cell(row=r, column=1, value=label)
    c.font, c.alignment = BOLD, WRAP
    c2 = ws.cell(row=r, column=4, value=val)
    c2.font, c2.alignment = BOLD, CENTER
    r += 1

ws = wb.create_sheet('06_变更日志')
sheet_title(ws, '06 本次变更日志（2026-11-25 增补）', '对照 05_元器件总表_20261119；11-19 版的历史变更见该版 §5', 3)
r = sheet_head(ws, 3, ['#', '变更', '依据 / 说明'], [5, 46, 70])
LOG = [
    ('新增「在途」状态与列',
     '2026-11-25 18:33 订单截图（616×6879，切 8 段逐项核对）：5 单 29 行，实付 ¥189.03。'
     '在途件不计入「在手」，但参与缺口抵扣'),
    ('购物车 37 项 → 26 项已下单，余 11 项',
     '下单件移入 02 表；剩余 11 项见 03 表。CCW12 微调与老虎鱼 LHY-A 转接板被下单件替代，删出购物车'),
    ('12 个电阻值全部到货（在途）',
     '15k/2.2k/36k/390k/430k/39k/30k/3.3k/1.2k/200Ω/150Ω/51Ω，各 100 只；'
     'risym ¥1.68/份（36K、43Ω 为 1.72），比原购物车 zave ¥2.13/份 省 0.45'),
    ('新增 3 个阻值：10Ω、910Ω、43Ω',
     '原购物车没有，当时记为备用。2026-11-25 用户裁定后三项全部派上用场：'
     '10Ω 作 RSENSE 替代件、910Ω＋43Ω 串联拼出 953Ω 作 RMEAS'),
    ('100µF 直插缺口关闭',
     'zave 直插 16V 5×11mm 20 只 ¥2.30（在途）；此前买到的 SMD 件装不上万能板'),
    ('转接板换供应商',
     '老虎鱼 LHY-A 5 片 ×¥2.00＝¥10.00 → risym SOP8/10/16 转接板 10 个 ¥1.61；片数 5→10'),
    ('CTUNE 微调电容换型，数量下降',
     'CCW12 3.5–20pF（10 只/份 ¥18.80）→ Φ5 陶瓷 5–20pF 1 只 ¥15.00。'
     '11 月 26 日对照首板只需 CT1 一只。'),
    ('天线单价上涨 14%',
     '购物车 ¥23.96 → 实付 ¥27.35（×2＝¥54.71）。用户改买 2 只，1 用 1 备'),
    ('27pF 由 2 份减为 1 份',
     '实买 10 只，仍满足台账「需 2 只」；但 ±5% 与 ±2% 要求的差异仍须在报告里写明'),
    ('缺口算法由两源改为三源',
     '缺口 = MAX(0, 需 − 在手 − 在途)。原式只扣在手，会把已下单件误报成缺口'),
    ('11-21 报销清单里的另两单已核实为旧单',
     '硕骑士 ¥8.22、南京新飞凡 ¥21.97 —— 二者明细与 11-19 版表内已有行（磁芯微调电感、4.7kΩ、'
     '30pF、39pF、2.2pF）完全吻合，属 11-19 前订单，**不重复计入**'),
    ('RSENSE 改普通 10Ω（用户裁定 2026-11-25）',
     '芃赞 10Ω 0.1% ×10（¥4.76）自购物车删除；改用 A1 的 1% 普通件。'
     '强制要求：实测阻值代入计算，温漂 ±50ppm/℃ 须在报告注明'),
    ('RMEAS 改 910Ω＋43Ω 串联（用户裁定 2026-11-25）',
     '芃赞 953Ω 0.1% ×10（¥2.50）自购物车删除；910Ω ＋ 43Ω ＝ 953Ω，两只均为 A1 在途件。'
     '合成精度最坏 1.4%，须实测后标定'),
    ('L1/L2 放弃 78FR47K，改方案（用户裁定 2026-11-25）',
     '承湘 78FR47K ×5（¥12.90）自购物车删除。原方案 −1.75dB(Q31=40)／−4.89dB(Q31=25)，'
     '现行 1 µH 单调谐首板另列备料。'),
    ('RJ15 10Ω 冗余件一并删除',
     'RSENSE 既已改用普通 10Ω，南京新飞凡 RJ15（¥2.68）彻底冗余，自购物车删除'),
    ('2026-11-26 新增 B1–B4 四单，实付 ¥86.62',
     'B1 risym ¥6.72（22/47/560/680Ω 各 100 只，补齐 AD835 小板缺的四个阻值）；'
     'B2 CAICOS ¥4.00（0204 1 µH 50 只，接收首板 L1）；B3 星展 ¥25.90（4 路可调稳压模块，台架用）；'
     'B4 义胜 ¥50.00（AD835ANZ 模拟乘法器，已发货）'),
    ('接收首板两项缺料改由库存替代', '3.3 pF → 2×2.2 pF 并联（4.4 pF）；80 kΩ → 2×39 kΩ 串联（78 kΩ）。'
     '依据 2026-11-26 ngspice 复核：4.4 pF 调谐落在 CT1 8.3 pF，v2 与 3.3 pF 差 ≤0.2 V'),
    ('AD835ANZ 已下单（B4，¥50，已发货）', '发射调制路线关键件落地。AD835 小板其余阻容（22/47/560/680 Ω、10 nF、100 nF、10 µF）'
     '均已由 B1 与在手库存覆盖，只剩 ±5 V 供电方案与磁珠待定'),
    ('购物车降至 7 项 ¥28.79',
     '37 → 26 项下单 → 再删 4 项（芃赞 10Ω、芃赞 953Ω、78FR47K、RJ15）。'
     '剩余为鱼线、尼龙柱、云母 11pF、CYM1、332X、392X、易津散热板'),
]
for i, (a, b) in enumerate(LOG, start=1):
    for j, v in enumerate([i, a, b], start=1):
        c = ws.cell(row=r, column=j, value=v)
        c.font, c.border = BODY, BOX
        c.alignment = CENTER if j == 1 else WRAP
    r += 1
ws.freeze_panes = 'A4'

wb.save(OUTX)

# ---------- 6. md ----------
L = [f'# 元器件总表（重建版）\n',
     f'> 生成日期 {TODAY}　｜　本表是「在手库存」的唯一权威视图\n']
L.append('> 2026-11-26 施工口径。接收首板已采用 1 µH 单调谐，'
         f'现行需求和缺料查 [接收板 BOM]({RX_BOM})。下文的旧双调谐条目供追溯。'
         f'AD835 首板元件与供电按 [小板接线表]({TX_GUIDE}) 逐件确认。\n')
L.append('## 0. 为什么重建\n')
L.append('04 台账的「电容」「电阻」是需求驱动的表：只有网表用到的值才会出现一行。它因此漏掉了 2.2pF、30pF、39pF、4.7nF 四个已在手件，也漏掉 100µF 整行。本表改为库存驱动：一件实物一行，无论有无需求。\n')
L.append('## 1. 状态定义\n')
L.append('| 状态 | 含义 | 计入在手 | 抵扣缺口 |\n|---|---|---|---|')
L.append('| 已到手·自购 | 2026-11-10 两批已付款到货 | 是 | 是 |')
L.append('| 已到手·自购（封装不符） | 件在手但装不上（100nF 0805、100µF SMD） | 数量计，可用性不计 | 否 |')
L.append('| 已到手·老师发放 | 老师发放，不计成本 | 是 | 是 |')
L.append('| 在途·已付款 | 2026-11-25 核对的 5 单，已发货未收货 | 否 | 是 |')
L.append('| 购物车未付款 | 已在购物车、尚未结算（余 11 项） | 否 | 否 |')
L.append('| 须购·未下单 / 无货源·暂缓 / 不买 | 见 §5 | 否 | 否 |\n')
L.append('## 2. 已到手清单\n')
L.append('| # | 类别 | 元件 | 型号 / 料号 | 关键参数 | 位号 / 用途 | 需 | 在手 | 缺口 | 状态 | 平台 / 店铺 | 金额 |\n|---|---|---|---|---|---|---|---|---|---|---|---|')
for i, d in enumerate([x for x in allrows if x['status'].startswith('已到手')], start=1):
    L.append(f"| {i} | {d['cat']} | {d['name']} | {d['mpn']} | {d['params']} | {d['use'] or '—'} | "
             f"{d['need'] if d['need'] is not None else '—'} | "
             f"{d['have'] if d['have'] is not None else '—'} | "
             f"{d['gap'] if d['gap'] else '—'} | {d['status']} | "
             f"{(d['platform'] + ' / ' if d['platform'] else '') + d['shop']} | {d['amount'] or '—'} |")
L.append('')
L.append(f'## 3. 在途订单（2026-11-25 18:33 核对，{len(ORDERS)} 单 {len(order_rows)} 行）\n')
L.append('> 截图 616×6879，切 8 段逐项核对。单价为「每份」价，小计＝单价 × 份数；'
         '实付合计比明细多 ¥3.03 ＝ 运费 ¥3.00 ＋ 平台逐项取整 ¥0.03。在途件**不计入「在手」**，但抵扣缺口。\n')
L.append('| 订单 | 平台 / 店铺 | 商品 | 规格 / 选项 | 份数 | 数量 | 单价 | 小计 | 用途 |\n|---|---|---|---|---|---|---|---|---|')
for od in ORDERS:
    for d in [x for x in order_rows if x['ono'] == od['no']]:
        L.append(f"| {od['no']} | {od['platform']} / {od['shop']} | {d['name']} | {d['params']} | "
                 f"{d['packs']} | {d['transit']} | {d['price']} | {d['amount']} | {d['use']} |")
L.append('')
L.append('| 订单 | 店铺 | 物流 | 实付 | 备注 |\n|---|---|---|---|---|')
for od in ORDERS:
    L.append(f"| {od['no']} | {od['shop']} | {od['ship']} | ¥{od['paid']:.2f} | {od['note'] or '—'} |")
L.append(f"\n在途实付合计 **¥{sum(od['paid'] for od in ORDERS):.2f}**"
         f"（明细合计 ¥{sum(x['amount'] for x in order_rows):.2f}）。\n")
L.append(f'## 4. 购物车未付款（2026-11-25 余量，{len(cart_rows)} 项）\n')
L.append('> 本页任何一件都不算在手。原 37 项中 26 项已下单（移入 §3）；'
         'CCW12 微调电容与老虎鱼 LHY-A 转接板已被下单件替代；'
         '芃赞 10Ω 0.1%、芃赞 953Ω、78FR47K、RJ15 四项按 2026-11-25 用户裁定删除。\n')
L.append('| # | 商品 | 规格 | 店铺 | 份数 | 单价 | 小计 | 用途 | 判定 |\n|---|---|---|---|---|---|---|---|---|')
for i, d in enumerate(cart_rows, start=1):
    L.append(f"| {i} | {d['name']} | {d['params']} | {d['shop']} | {d['qty']} | {d['price']} | "
             f"{d['amount']} | {d['use']} | {d['note'] or '保留'} |")
L.append(f"\n合计约 **¥{sum(x['amount'] for x in cart_rows):.2f}**。\n")
L.append('## 5. 须购缺口\n')
L.append('| 类别 | 缺什么 | 规格要求 | 用在哪儿 | 现状 |\n|---|---|---|---|---|')
for row_ in GAPS:
    L.append('| ' + ' | '.join(str(x) for x in row_) + ' |')
L.append('')
L.append('## 6. 2026-11-25 核对结论与旧不一致\n')
L.append('> 11-19 版的结论保留，**已按下单事实更新**。\n')
L.append('1. 5 单 29 行已在途，实付 ¥189.03；购物车 37 → 26 项下单 → 再删 4 项，现余 7 项')
L.append('2. **11-21 报销清单曾把 7 单并作一批**，其中硕骑士 ¥8.22、南京新飞凡 ¥21.97 两单的明细'
         '（磁芯微调电感、4.7kΩ、30pF、39pF、2.2pF）与 11-19 版表内已有行完全吻合，'
         '属 11-19 之前订单，**不得重复计入**')
L.append('3. **RSENSE 与 RMEAS 已改替代方案（用户 2026-11-25 裁定）**：RSENSE 用 A1 的普通 10Ω/1% 件；'
         'RMEAS 用 910Ω ＋ 43Ω 串联拼出 953Ω（两只同在 A1 在途件里）。'
         '两处都必须以**实测阻值**代入计算与标定，不得用标称值；'
         'RSENSE 温漂 ±50ppm/℃ 比 0.1% 精密件差一档，须在报告里注明')
L.append('4. **470 nH 旧候选（11 月 25 日采购变更）**：78FR47K 撤单。'
         '现行接收首板仅用一只 1 µH 电感，订单及到货待确认。')
L.append('5. **现行 CT1** 用 5–20 pF 一只，按 11 月 25 日记录在途。旧双调谐第二只微调与 2.4 pF 腔间耦合属于历史需求。')
L.append('6. 100µF 直插缺口关闭：zave 直插 16V 5×11mm 20 只（在途），此前买的 SMD 件装不上万能板')
L.append('7. 1nF 同一料号 `K102J15C0GF5TH5`，采购明细记 VISHAY，已有与未购买记 YAGEO —— 仍待实物核对')
L.append('8. ① 批（序号 1–10）只有合计 ¥62.11，无逐项单价，本表不完全分摊')
L.append('9. **2026-11-26 新增 B1–B4 四单，实付 ¥86.62**：22/47/560/680Ω 各 100 只（补齐 AD835 小板）、'
         '0204 1 µH 50 只（接收首板 L1）、4 路可调稳压模块（台架用）、AD620BN ¥50')
L.append('10. **AD835ANZ 已下单（B4，¥50，已发货）**，发射调制关键件落地；小板其余阻容已由 B1 与在手库存覆盖，'
         '只剩 ±5 V 供电方案待定。同时 3.3 pF 与 80 kΩ 已改由库存替代（2×2.2 pF、2×39 kΩ），不再采购')
L.append('')
L.append('## 7. 金额汇总\n')
L.append('| 口径 | 金额 |\n|---|---|')
L.append('| 在手·自购（① 批 ¥62.11 ＋ ①B 批 ¥214.43） | ¥276.54 |')
L.append(f"| 在途·已付款（{len(ORDERS)} 单，含运费 ¥3.00） | ¥{sum(od['paid'] for od in ORDERS):.2f} |")
L.append(f"| **已花现金合计** | **¥{276.54 + sum(od['paid'] for od in ORDERS):.2f}** |")
L.append(f"| 购物车待付（{len(cart_rows)} 项，未含运费） | ¥{sum(x['amount'] for x in cart_rows):.2f} |")
L.append('')
OUTM.write_text('\n'.join(L) + '\n', encoding='utf-8')

print('rows', len(allrows), 'cart', len(cart_rows), 'sum', round(sum(x['amount'] for x in cart_rows), 2))
print('gaps', [(d['name'], d['gap']) for d in allrows if isinstance(d['gap'], (int, float)) and d['gap'] > 0])
