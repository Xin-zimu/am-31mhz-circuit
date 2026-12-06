"""MODFIX-1 schematic: R3 style, three changes highlighted. Independent mod route."""
from pathlib import Path
import math
import fitz
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor

O = Path(__file__).resolve().parent
pdfmetrics.registerFont(TTFont('CN', r'C:\Windows\Fonts\msyh.ttc', subfontIndex=0))
INK = '#172d41'; RED = '#c43c36'; BLUE = '#146fa5'; PURPLE = '#8240a5'; GRAY = '#8a97a3'


class Draw:
    def __init__(self, name, w, h):
        self.w = w; self.h = h; self.path = O / name
        self.c = canvas.Canvas(str(self.path), pagesize=(w, h))

    def line(self, x, y, X, Y, col=INK, width=2.5):
        self.c.setStrokeColor(HexColor(col)); self.c.setLineWidth(width)
        self.c.line(x, self.h - y, X, self.h - Y)

    def wire(self, pts, col=INK, width=2.5):
        for (x, y), (X, Y) in zip(pts, pts[1:]):
            self.line(x, y, X, Y, col, width)

    def text(self, x, y, s, size=23, col=INK):
        self.c.setFont('CN', size); self.c.setFillColor(HexColor(col))
        self.c.drawString(x, self.h - y, s)

    def box(self, x, y, w, h, fill='#ffffff', stroke=INK):
        self.c.setFillColor(HexColor(fill)); self.c.setStrokeColor(HexColor(stroke))
        self.c.setLineWidth(2); self.c.rect(x, self.h - y - h, w, h, fill=1, stroke=1)

    def dash_box(self, x, y, w, h, col=RED):
        self.c.setStrokeColor(HexColor(col)); self.c.setLineWidth(2.5)
        self.c.setDash(8, 5); self.c.rect(x, self.h - y - h, w, h, fill=0, stroke=1)
        self.c.setDash([])

    def badge(self, x, y, s):
        self.c.setFillColor(HexColor(RED)); self.c.circle(x, self.h - y, 21, fill=1, stroke=0)
        self.c.setFont('CN', 26); self.c.setFillColor(HexColor('#ffffff'))
        self.c.drawCentredString(x, self.h - y - 9, s)

    def dot(self, x, y):
        self.c.setFillColor(HexColor(INK)); self.c.circle(x, self.h - y, 4, fill=1, stroke=0)

    def ground(self, x, y):
        self.line(x, y, x, y + 10)
        for a, b in [(14, 0), (9, 7), (3, 14)]:
            self.line(x - a, y + 10 + b, x + a, y + 10 + b)

    def rv(self, x, y, Y, s='', left=False):
        m = (y + Y) / 2
        self.line(x, y, x, m - 27); self.box(x - 11, m - 27, 22, 54); self.line(x, m + 27, x, Y)
        if s:
            self.text(x - 190 if left else x + 24, m + 7, s, 22)

    def rh(self, x, X, y, s):
        m = (x + X) / 2
        self.line(x, y, m - 30, y); self.box(m - 30, y - 11, 60, 22); self.line(m + 30, y, X, y)
        if s:
            self.text(m - pdfmetrics.stringWidth(s, 'CN', 22) / 2, y - 30, s, 22)

    def cv(self, x, y, Y, s='', polar=False):
        m = (y + Y) / 2
        self.line(x, y, x, m - 8); self.line(x - 21, m - 8, x + 21, m - 8)
        self.line(x - 21, m + 8, x + 21, m + 8); self.line(x, m + 8, x, Y)
        if s:
            self.text(x + 28, m + 7, s, 22)
        if polar:
            self.text(x + 25, m - 18, '+', 22, RED)

    def ch(self, x, X, y, s):
        m = (x + X) / 2
        self.line(x, y, m - 8, y); self.line(m - 8, y - 21, m - 8, y + 21)
        self.line(m + 8, y - 21, m + 8, y + 21); self.line(m + 8, y, X, y)
        if s:
            self.text(m - pdfmetrics.stringWidth(s, 'CN', 22) / 2, y - 35, s, 22)

    def arrow(self, x, y, X, Y):
        self.line(x, y, X, Y); a = math.atan2(Y - y, X - x)
        for d in [-.45, .45]:
            self.line(X, Y, X - 15 * math.cos(a + d), Y - 15 * math.sin(a + d))

    def npn(self, x, y, s):
        self.line(x, y - 45, x, y + 45); self.line(x, y - 25, x + 75, y - 90)
        self.line(x, y + 25, x + 75, y + 90); self.arrow(x + 30, y + 51, x + 61, y + 78)
        self.text(x + 100, y + 3, s, 27); self.text(x + 100, y + 36, '2N3904BU', 22)
        self.text(x + 85, y - 99, '3 C', 19); self.text(x - 50, y + 28, '2 B', 19)
        self.text(x + 85, y + 91, '1 E', 19)

    def header(self, title, sub):
        self.box(0, 0, self.w, 135, '#112e43', '#112e43')
        self.text(45, 60, title, 35, '#ffffff'); self.text(45, 108, sub, 22, '#dbe8ee')

    def done(self):
        self.c.save(); return fitz.open(self.path)


d = Draw('魔改_调制级_原理图_MODFIX1.pdf', 3200, 1800)
d.header('魔改原理图 MODFIX-1b：基极调制级 + 驱动输入分压（深调制档）',
         '独立魔改路线 · 2026-11-26 · ①~⑤五处与 R3 不同，其余沿用 R3/冻结网表。驱动级尚未焊接，按本图施工。')
d.line(720, 260, 3120, 260, RED); d.text(720, 228, '+5 V（与载波、基带同名网络相连）', 25, RED)
for x in [720, 995, 2150, 2375, 2675]:
    d.dot(x, 260)

# RF input attenuation, change 1
d.text(60, 545, 'RF_IN ← 载波板 OUT', 24, BLUE)
d.line(60, 500, 120, 500, BLUE)
d.rh(120, 420, 500, 'RMRF 2.2 kΩ')
d.dot(420, 500); d.text(430, 535, 'RF_TAP', 23)
d.rv(420, 500, 860, '')
d.text(452, 660, 'RMRG 51 Ω', 24, RED); d.text(452, 695, '改① 原 10 Ω', 22, RED)
d.text(452, 728, '47 Ω 亦可', 22, RED)
d.dash_box(386, 610, 300, 140); d.badge(398, 586, '①')
d.ground(420, 860)
d.ch(420, 720, 500, 'CMRF 100 pF')
d.dot(720, 500); d.text(730, 468, 'MB', 23)
d.rv(720, 260, 500, 'RMT 15 kΩ'); d.rv(720, 500, 860, 'RMB 3.3 kΩ'); d.ground(720, 860)

# baseband injection
d.text(60, 1105, 'BB_IN ← 基带板 V1', 24, PURPLE)
d.line(60, 1060, 120, 1060, PURPLE)
d.rh(120, 420, 1060, 'RPRE 10 kΩ')
d.dot(420, 1060); d.text(430, 1095, 'mod_env', 23)
d.cv(420, 1060, 1180, ''); d.text(448, 1127, 'CENV 100 pF 改⑤', 22, RED)
d.dash_box(386, 1100, 310, 80); d.badge(672, 1150, '⑤'); d.ground(420, 1180)
d.rh(420, 720, 1060, ''); d.text(455, 1025, 'RMINJ 15 kΩ 改④', 22, RED)
d.dash_box(440, 995, 260, 100); d.badge(745, 1025, '④')
d.wire([(720, 1060), (720, 500)], PURPLE)

# modulator transistor
d.npn(920, 500, 'QM'); d.wire([(720, 500), (920, 500)])
d.dot(995, 410); d.text(940, 378, 'MC', 23)
d.rv(995, 260, 410, 'RMC 1 kΩ')
d.ch(995, 1320, 410, ''); d.text(1080, 455, 'CMOUT 100 pF', 22)
d.dot(1320, 410); d.text(1230, 372, 'TP3 / AM_OUT', 24, BLUE)
d.rv(1320, 410, 860, 'RTP3DC 1 kΩ', left=True); d.ground(1320, 860)
d.wire([(995, 590), (995, 680)]); d.dot(995, 680); d.text(1005, 660, 'ME', 23)
d.rv(995, 680, 960, 'RME 470 Ω', left=True); d.ground(995, 960)
d.wire([(995, 680), (1140, 680)]); d.cv(1140, 680, 960, 'CME 1 nF'); d.ground(1140, 960)

# new interface divider, changes 2 and 3
d.dash_box(1400, 300, 620, 620)
d.text(1420, 335, '新增接口分压（焊驱动板时一起装）', 24, RED)
d.wire([(1320, 410), (1420, 410)])
d.rh(1420, 1700, 410, '')
d.text(1452, 455, 'RIF_S 1 kΩ 新增', 24, RED); d.badge(1425, 448, '②')
d.dot(1700, 410); d.text(1608, 378, 'DRV_X', 23)
d.rv(1700, 410, 860, '')
d.text(1732, 640, 'RIF_P 220 Ω 新增', 24, RED); d.badge(1655, 635, '③')
d.ground(1700, 860)
d.ch(1700, 2000, 410, 'CDRV 10 nF')
d.wire([(2000, 410), (2150, 410)])

# driver, not yet soldered
d.dash_box(2060, 190, 1080, 980, GRAY)
d.text(2080, 1140, '射频驱动 QCE + QEF —— 尚未焊接，按本图施工（元件值不变）', 24, '#5b6a77')
d.rv(2150, 260, 410, 'RDB1 40 kΩ'); d.rv(2150, 410, 860, 'RDB2 10 kΩ')
d.dot(2150, 410); d.ground(2150, 860)
d.npn(2300, 410, 'QCE'); d.wire([(2150, 410), (2300, 410)])
d.rv(2375, 260, 320, 'RDC 1.25 kΩ', left=True); d.dot(2375, 320)
d.wire([(2375, 320), (2600, 320)], BLUE); d.text(2430, 352, 'DRV_C', 22, BLUE)
d.npn(2600, 320, 'QEF')
d.wire([(2675, 230), (2675, 260)])
d.dot(2675, 410); d.rv(2675, 410, 860, 'REF 200 Ω'); d.ground(2675, 860)
d.wire([(2675, 410), (2760, 410)]); d.rh(2760, 3010, 410, '')
d.text(2790, 452, 'RSENSE 10 Ω', 22); d.text(2760, 492, 'SENSE_OUT → 匹配（不变）', 22, PURPLE)
d.wire([(2375, 500), (2375, 560)]); d.dot(2375, 560)
d.rv(2375, 560, 860, 'RDE 150 Ω', left=True); d.ground(2375, 860)
d.wire([(2375, 560), (2500, 560)]); d.cv(2500, 560, 860, 'CDE 100 nF'); d.ground(2500, 860)

# change list
d.box(60, 1250, 1480, 470, '#fdf3f2', RED)
d.text(85, 1295, '改动清单（①~⑤五处，其余与 R3 完全相同）', 28, RED)
d.text(85, 1345, '① RMRG：10 Ω → 51 Ω（在途；47 Ω 亦可）。RF_TAP 对地那颗。', 24)
d.text(85, 1385, '② RIF_S：新增 1 kΩ，串在 TP3 与 CDRV 之间（挑起 CDRV 一脚插入）。', 24)
d.text(85, 1425, '③ RIF_P：新增 220 Ω，DRV_X（CDRV 靠驱动侧）对地。', 24)
d.text(85, 1465, '   ②③作用：驱动级输入回到 ~42/17 mVpp，防止限幅削平包络。', 22)
d.text(85, 1505, '④ RMINJ：37 kΩ → 15 kΩ（在途）。加深调制，m 0.26 → 0.40。', 24)
d.text(85, 1545, '⑤ CENV：47 pF → 100 pF（在手）。放慢基带边沿，压边沿尖峰。', 24)
d.text(85, 1585, 'TP3 的 1 kΩ 保留，探头仍测 TP3。驱动未焊：②③随驱动板一起焊。', 24)
d.text(85, 1625, '载波 OUT→RF_IN 与 GND 回线拧在一起走短，远离探头。', 22)
d.text(85, 1665, '退路 MODFIX-1：只改①②③（RIF_P 用 330 Ω），m≈0.26，已台架验证。', 22)

# simulation evidence
d.box(1600, 1250, 1540, 470, '#f1f6f9', '#dce5ec')
d.text(1625, 1295, '仿真验证（h100_392 全链，V1 = 4 Vpp / 20 kHz / 50%）', 28)
d.text(1625, 1345, '原 10 Ω：TP3 33.5 / 19.0 mVpp；天线调制度 0.267', 24)
d.text(1625, 1390, '只换 47 Ω：天线 0.018 —— 驱动限幅，不可用', 24, RED)
d.text(1625, 1435, 'MODFIX-1（51+1k/330）：TP3 481/282，m 0.26；天线 0.242（已台架）', 24)
d.text(1625, 1475, 'MODFIX-1b（51+1k/220+15k+100p）：TP3 580/249，m 0.40；', 24)
d.text(1625, 1520, '天线 0.371；驱动 42/17 mVpp；尖峰≈300 mV；MC 最低 3.59 V', 24)
d.text(1625, 1560, '台架预期：厚/薄 ≈580/250 mVpp，对比 2.3:1，×10 探头 100 mV/div', 24)
d.text(1625, 1625, '证据：本目录 仿真/（7 组网表 + raw + 日志，其余电路逐字节未动）', 22)
d.text(1625, 1675, 'MODFIX 为独立路线：不修改 R3、冻结网表与 AD835 路线任何文件。', 22)
pdf = d.done()
pix = pdf[0].get_pixmap(matrix=fitz.Matrix(0.5, 0.5))
pix.save(O / 'preview_modfix1.png')
print('saved', pdf.page_count, 'page')