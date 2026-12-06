from pathlib import Path
import io
import json
import sys

import fitz
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor


OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
SIM = ROOT / 'simulation/v4_hardware/stage_am_ad835_20261125'
PREVIEW = ROOT / 'tmp/pdfs/ad835_20261125'
OLD = OUT.parent / 'modulator_20261119/载波_基带_调制_完整展开原理图_R2.pdf'
pdfmetrics.registerFont(TTFont('CN', 'C:/Windows/Fonts/msyh.ttc', subfontIndex=0))

INK = '#172d41'
RF = '#146fa5'
BB = '#8240a5'
PWR = '#b92f35'
NEG = '#216950'
PANEL = '#eaf1f5'
MUTE = '#4b657b'


class Drawing:
    def __init__(self, width, height):
        self.stream = io.BytesIO()
        self.c = canvas.Canvas(self.stream, pagesize=(width, height))
        self.h = height

    def text(self, x, y, value, size=25, color=INK):
        self.c.setFont('CN', size)
        self.c.setFillColor(HexColor(color))
        self.c.drawString(x, self.h-y, value)

    def line(self, *points, color=INK, width=3):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(width)
        path = self.c.beginPath()
        path.moveTo(points[0][0], self.h-points[0][1])
        for x, y in points[1:]:
            path.lineTo(x, self.h-y)
        self.c.drawPath(path)

    def dot(self, x, y, color=INK):
        self.c.setFillColor(HexColor(color))
        self.c.circle(x, self.h-y, 5.5, fill=1, stroke=0)

    def box(self, x, y, w, h, fill=None):
        self.c.setStrokeColor(HexColor(INK))
        self.c.setLineWidth(2.5)
        if fill:
            self.c.setFillColor(HexColor(fill))
        self.c.rect(x, self.h-y-h, w, h, fill=bool(fill), stroke=not bool(fill))

    def ground(self, x, y):
        self.line((x, y), (x, y+15))
        for k, half in enumerate((15, 10, 5)):
            self.line((x-half, y+15+7*k), (x+half, y+15+7*k), width=2.5)

    def hr(self, x, y, label):
        self.line((x, y), (x+32, y))
        self.box(x+32, y-11, 70, 22)
        self.line((x+102, y), (x+135, y))
        self.text(x+12, y-20, label, 22)

    def vr(self, x, y, label, label_offset=17, label_height=51):
        self.line((x, y), (x, y+19))
        self.box(x-10, y+19, 20, 48)
        self.line((x, y+67), (x, y+90))
        self.text(x+label_offset, y+label_height, label, 22)

    def vc(self, x, y, label):
        self.line((x, y), (x, y+24))
        self.line((x-19, y+24), (x+19, y+24))
        self.line((x-19, y+36), (x+19, y+36))
        self.line((x, y+36), (x, y+63))
        self.text(x+27, y+37, label, 21)

    def hc(self, x, y, label):
        self.line((x, y), (x+47, y))
        self.line((x+47, y-18), (x+47, y+18))
        self.line((x+59, y-18), (x+59, y+18))
        self.line((x+59, y), (x+110, y))
        self.text(x+3, y-28, label, 21)

    def coil(self, x, y, label):
        self.text(x-5, y-28, label, 21)
        self.c.setStrokeColor(HexColor(INK))
        self.c.setLineWidth(3)
        path = self.c.beginPath()
        path.moveTo(x, self.h-y)
        for start in range(x, x+120, 30):
            path.curveTo(start, self.h-y+23, start+30, self.h-y+23, start+30, self.h-y)
        self.c.drawPath(path)

    def follower(self, x, y, label):
        self.line((x, y-28), (x, y+78), (x+148, y+25), (x, y-28))
        self.line((x+148, y+25), (x+180, y+25), (x+180, y+110), (x-26, y+110), (x-26, y+50), (x, y+50), color=BB)
        self.dot(x+180, y+25, BB)
        self.text(x+7, y+8, '+', 22)
        self.text(x+8, y+57, '−', 22)
        self.text(x+24, y+32, label, 21)
        self.text(x-22, y-9, '3', 18)
        self.text(x-48, y+54, '2', 18)
        self.text(x+149, y+12, '6', 18)
        self.line((x+55, y-8), (x+55, y-56), color=PWR)
        self.text(x+65, y-37, '7  +5A', 20, PWR)
        self.line((x+55, y+58), (x+55, y+88), color=NEG)
        self.text(x+65, y+82, '4  −5A', 20, NEG)

    def transistor(self, x, y, label):
        self.line((x-70, y), (x-30, y))
        self.line((x-30, y-35), (x-30, y+35))
        self.line((x-30, y-19), (x+42, y-76), (x+42, y-100))
        self.line((x-30, y+19), (x+42, y+76), (x+42, y+100))
        self.line((x+17, y+68), (x+42, y+76), (x+29, y+55))
        self.text(x+57, y-36, label, 23)
        self.text(x-63, y-10, 'B', 19)
        self.text(x+51, y-75, 'C', 19)
        self.text(x+51, y+84, 'E', 19)

    def pdf(self):
        self.c.showPage()
        self.c.save()
        return fitz.open(stream=self.stream.getvalue(), filetype='pdf')


def modulator(d, x, y, pad, series, inline_driver=False):
    d.c.saveState()
    d.c.translate(x, -y)
    d.box(0, 0, 1640, 58, PANEL)
    d.text(24, 39, 'AD835 调幅级与驱动接口', 32)
    d.box(800, 170, 390, 480)
    d.text(912, 257, 'U2  AD835ANZ', 28)
    d.text(940, 296, 'DIP-8', 21)
    for yy, label, color in [(310,'1   Y1',RF), (380,'4   Z',RF), (470,'8   X1',BB), (530,'2   Y2',INK), (580,'7   X2',INK)]:
        d.text(824, yy+7, label, 24, color)
    d.text(1102, 389, 'W   5', 25, RF)
    d.line((995, 170), (995, 119), color=PWR)
    d.text(1010, 145, '6  VP / +5A', 22, PWR)
    d.line((995, 650), (995, 699), color=NEG)
    d.text(1010, 692, '3  VN / −5A', 22, NEG)

    d.text(5, 282, 'TP2 / 31 MHz', 25, RF)
    d.line((0, 310), (285, 310), color=RF)
    d.hr(285, 310, f'RRF  {series} Ω')
    d.line((420, 310), (800, 310), color=RF)
    d.line((695, 310), (695, 380), (800, 380), color=RF)
    d.dot(695, 310, RF)
    d.dot(510, 310, RF)
    d.text(495, 273, 'TP_YZ', 24, RF)
    d.vr(510, 310, 'RRET  680 Ω')
    d.ground(510, 400)
    d.line((800, 530), (772, 530), (772, 605))
    d.line((800, 580), (772, 580))
    d.dot(772, 580)
    d.ground(772, 605)

    d.line((1190, 380), (1275, 380), color=RF)
    d.text(1199, 425, 'TP_W', 22, RF)
    d.dot(1236, 380, RF)
    d.hr(1275, 380, 'RISO  1 kΩ')
    d.line((1410, 380), (1640, 380), color=RF)
    d.dot(1475, 380, RF)
    d.vr(1475, 380, f'RPAD  {pad} Ω')
    d.ground(1475, 470)
    d.text(1445, 335, 'TP_DRV', 22, RF)
    if not inline_driver:
        d.text(1461, 550, '到 CDRV', 23, RF)
    d.text(1280, 618, 'RPAD 留可更换焊位', 22, MUTE)
    d.text(1280, 655, '22 Ω 首测，33 Ω 对照', 22, MUTE)

    by = 875
    d.text(0, by-24, 'V1 / 20 kHz', 23, BB)
    d.line((0, by), (175, by), color=BB)
    d.follower(175, by, 'U3')
    d.line((355, by+25), (381, by+25), color=BB)
    d.hr(381, by+25, 'RBBM  100 kΩ')
    d.line((516, by+25), (755, by+25), (755, by), (799, by), color=BB)
    d.dot(545, by+25, BB)
    d.dot(690, by+25, BB)
    d.vr(545, by+25, 'RBBN  125 kΩ', -170, 67)
    d.text(495, by+155, '−5A', 22, NEG)
    d.vr(690, by+25, 'RBBG  13 kΩ', 16, 130)
    d.ground(690, by+115)
    d.follower(799, by, 'U4')
    d.line((979, by+25), (1050, by+25), color=BB)
    d.hr(1050, by+25, 'RXISO  47 Ω')
    d.line((1185, by+25), (1240, by+25), (1240, 747), (726, 747), (726, 470), (800, 470), color=BB)
    d.text(625, 467, 'TP_X', 23, BB)
    d.dot(726, 470, BB)
    d.text(1260, 886, 'U3 / U4  OPA197IDR', 23)
    d.text(1260, 925, '各一只，单位增益跟随', 22)

    d.box(0, 1090, 1640, 542, PANEL)
    d.text(22, 1140, '独立双电源与就地去耦', 28)
    for yy, label, pin, color, bead in [(1220, '+5 V', '+5A', PWR, 'FB1'), (1405, '−5 V', '−5A', NEG, 'FB2')]:
        d.text(25, yy-16, label, 24, color)
        d.line((27, yy), (126, yy), color=color)
        d.line((126, yy), (141, yy))
        d.box(141, yy-11, 49, 22)
        d.line((150, yy+14), (178, yy-14))
        d.line((190, yy), (230, yy))
        d.text(134, yy-22, bead, 22)
        d.line((230, yy), (1365, yy), color=color)
        d.text(1373, yy+7, pin, 23, color)
        suffix = 'P' if bead == 'FB1' else 'N'
        for xx, cap in [(287, f'C2{suffix} 10 nF'), (548, f'C3{suffix} 4.7 µF'),
                        (825, f'C4{suffix} 100 nF'), (1100, f'C5{suffix} 100 nF')]:
            d.dot(xx, yy, color)
            d.vc(xx, yy, cap)
            d.ground(xx, yy+63)
    d.text(287, 1365, 'U2 去耦，紧贴 6 / 3 脚', 21, MUTE)
    d.text(825, 1365, 'U3 去耦', 21, MUTE)
    d.text(1100, 1365, 'U4 去耦', 21, MUTE)
    d.text(25, 1565, '台式 ±5 V 先调试。FB1 / FB2 可先用短接位。GND 与载波、基带及驱动共地。', 23)
    d.text(25, 1604, '两条 4.7 µF 优先用无极性陶瓷。若负轨使用有极性电容，正端接地。', 23)
    d.c.restoreState()


def driver_stage(d, x=0, y=0):
    d.c.saveState()
    d.c.translate(x, -y)
    d.line((250, 182), (1270, 182), color=PWR)
    d.text(180, 191, '+5 V', 24, PWR)
    d.line((50, 470), (180, 470), color=RF)
    d.hc(180, 470, 'CDRV  10 nF')
    d.line((290, 470), (530, 470), color=RF)
    d.transistor(600, 470, 'QCE  2N3904')
    d.transistor(1110, 370, 'QEF  2N3904')
    for rail_x, label in [(420, 'RDB1  40 kΩ'), (642, 'RDC  1.25 kΩ')]:
        d.dot(rail_x, 182, PWR)
        d.line((rail_x, 182), (rail_x, 228), color=PWR)
        d.vr(rail_x, 228, label)
    d.line((420, 318), (420, 470))
    d.dot(420, 470, RF)
    d.vr(420, 470, 'RDB2  10 kΩ')
    d.ground(420, 560)
    d.line((642, 318), (642, 370), (1040, 370), color=RF)
    d.dot(642, 370, RF)
    d.dot(1152, 182, PWR)
    d.line((1152, 182), (1152, 270), color=PWR)
    d.line((642, 570), (642, 630), (822, 630))
    d.dot(642, 630)
    d.vr(642, 630, 'RDE  150 Ω')
    d.ground(642, 720)
    d.vc(822, 630, 'CDE  100 nF')
    d.ground(822, 693)
    d.line((1152, 470), (1152, 555), (1280, 555), color=RF)
    d.dot(1152, 555, RF)
    d.vr(1152, 555, 'REF  200 Ω')
    d.ground(1152, 645)
    d.hr(1280, 555, 'RSENSE  10 Ω')
    d.c.restoreState()


def draw_modulator_and_driver(record):
    width, height = 3470, 1845
    d = Drawing(width, height)
    d.text(55, 76, '31 MHz 发射机 AD835 调幅与两级驱动', 56)
    d.text(57, 128, '台架接线图  |  LM393 基带与 C4 载波从左侧接入  |  右侧接 90 cm 天线匹配', 29, MUTE)
    modulator(d, 55, 155, record['pad'], record['rf_series_ohm'], inline_driver=True)

    d.box(1750, 155, 1665, 58, PANEL)
    d.text(1774, 194, '驱动级  |  共射放大与射极跟随', 32)
    driver_stage(d, 1730, 65)
    d.line((1695, 535), (1780, 535), color=RF)
    d.line((3145, 620), (3345, 620), (3345, 866), (1780, 866), (1780, 1170), (1900, 1170), color=RF)

    d.box(1810, 965, 1605, 58, PANEL)
    d.text(1834, 1004, '90 cm 天线匹配  |  1812CS-392', 32)
    d.coil(1900, 1170, 'LTUNE  3.9 µH（标称）')
    d.line((2020, 1170), (2240, 1170), (2240, 1280), (2410, 1280), color=RF)
    d.line((2240, 1170), (2410, 1170), color=RF)
    d.dot(2240, 1170, RF)
    d.hc(2410, 1170, 'CT 可调（仿真 18.00 pF）')
    d.line((2451, 1195), (2486, 1153), (2473, 1158))
    d.line((2486, 1153), (2483, 1167))
    d.hc(2410, 1280, 'CCOG（仿真 8.82 pF）')
    d.line((2520, 1280), (2740, 1280), (2740, 1170), (3190, 1170), color=RF)
    d.line((2520, 1170), (2740, 1170), color=RF)
    d.dot(2740, 1170, RF)
    d.dot(3070, 1170, RF)
    d.text(2970, 1212, 'ANT_FEED', 25, RF)
    d.line((3190, 1170), (3190, 1080), color=RF)
    d.line((3154, 1080), (3190, 1110), (3226, 1080), color=RF)
    d.text(3075, 1059, '90 cm 拉杆', 24, RF)
    d.ground(3235, 1230)
    d.text(2940, 1270, '径向地网接 RF GND', 24, MUTE)

    d.text(1780, 1400, 'CT 与 CCOG 并联，整组串入馈电路径。装好天线后以 31 MHz 调峰。', 27)
    d.text(1780, 1450, 'RDC 图示 1.25 kΩ 对应仿真。板上若已用 1.2 kΩ，首测可沿用并记录。', 26, MUTE)
    d.text(1780, 1500, '旧调制板的 TP3 与其 1 kΩ 对地支路在切换 AD835 时断开。', 27)
    d.text(1780, 1550, '先测 TP_W，再接 CDRV。TP_DRV 的 22 Ω 留换阻位，首轮保持原驱动偏置。', 27)
    d.text(1780, 1600, f"仿真参考  |  v1 为 4 Vpp / 50%，馈点调制度 {record['ant_m_pct']:.2f}%。", 25, MUTE)
    d.text(1780, 1650, '驱动使用 +5 V。与 AD835、基带、载波和天线地网共用本机 GND。', 26, MUTE)
    d.text(1780, 1700, '2N3904 的 B / C / E 按实际封装核对。', 26, MUTE)
    d.text(57, 1820, '2026-11-26  |  台架接线  |  最终电池电源与无线性能待板测', 25, MUTE)

    stem = OUT / 'AD835_调幅与两级驱动_接线原理图'
    with d.pdf() as drawing, fitz.open() as result:
        paper = fitz.paper_rect('a3-l')
        page = result.new_page(width=paper.width, height=paper.height)
        origo_y = (paper.height - (paper.width-32) * height/width) / 2
        page.show_pdf_page(fitz.Rect(16, origo_y, paper.width-16, paper.height-origo_y), drawing, 0)
        result.set_metadata({'title': '31 MHz 发射机 AD835 调幅与两级驱动'})
        result.save(stem.with_suffix('.pdf'), deflate=True, garbage=4)
        page.get_pixmap(matrix=fitz.Matrix(3, 3),
                        clip=fitz.Rect(16, origo_y, paper.width-16, paper.height-origo_y),
                        alpha=False).save(stem.with_suffix('.png'))


def main():
    record = json.loads((SIM / 'a4d50_392_metrics.json').read_text())
    if sys.argv[1:] == ['--driver-sheet']:
        draw_modulator_and_driver(record)
        return
    series, pad = record['rf_series_ohm'], record['pad']
    previous = fitz.open(OLD)
    previous[0].add_redact_annot(fitz.Rect(2255, 450, 2405, 490), fill=(1, 1, 1))
    previous[0].apply_redactions(images=0, graphics=0)
    result = fitz.open()
    page = result.new_page(width=4200, height=3060)
    for box, shift_down in [((50,175,2340,1280), 0), ((50,1410,1550,2210), 425), ((1700,1410,3200,2210), 425)]:
        clip = fitz.Rect(box)
        page.show_pdf_page(clip + (0, shift_down, 0, shift_down), previous, 0, clip=clip)

    d = Drawing(4200, 3060)
    d.text(55, 69, '完整展开原理图  |  三级载波 + LM393 基带 + AD835 调幅', 49)
    d.text(56, 119, '31 MHz 载波与 20 kHz 方波。实点为电气连接，同名 GND 共地。驱动级详见第 3 页。', 27, MUTE)
    mx, my = 2490, 220
    modulator(d, mx, my, pad, series)
    d.line((2340, 430), (2370, 430), (2370, my+310), (mx, my+310), color=RF, width=4)
    d.text(2260, 390, 'OUT = TP2', 22, RF)
    # The reused PWM drawing's potentiometer wiper is carried out of its crop.
    d.line((3160, 2320), (3245, 2320), (3245, 2650), (1650, 2650), (1650, 1325), (2430, 1325), (2430, my+875), (mx, my+875), color=BB, width=4)
    d.dot(3160, 2320, BB)
    d.text(1730, 1304, 'V1 / TP_V1 接 U3 第 3 脚', 25, BB)
    d.text(55, 1800, 'LM393 振荡器（U1A）', 32)
    d.text(1710, 1800, 'LM393 占空比与幅度调节（U1B）', 32)
    d.text(55, 2705, 'RAMP 接 U1 的 2 / 6 脚，OSC 接 U1 的 1 脚。U1A、U1B 为同一颗 LM393P。', 27, RF)
    d.text(55, 2770, f'调试档  |  RF {series} Ω / 680 Ω，驱动衰减 1 kΩ / {pad} Ω。台架探头用短地弹簧。', 28)
    d.text(55, 2830, 'AD835 的 W 测点在 RISO 前。原分立调制级的输出和 TP3 对地 1 kΩ 留在原支路。', 27)
    d.text(55, 2980, '2026-11-26  |  AD835 台架首板  |  1812CS-392 标称负载已仿真  |  待实物与电池/无线验收', 26, MUTE)
    overlay = d.pdf()
    page.show_pdf_page(page.rect, overlay, 0)

    p2 = result.new_page(width=1760, height=1850)
    d = Drawing(1760, 1850)
    d.text(58, 67, 'AD835 小板  |  接线详图', 43)
    modulator(d, 58, 111, pad, series)
    d.text(58, 1800, '第 2 页  |  +5A / −5A 为小板模拟电源，和其他模块统一 GND。', 25, MUTE)
    p2.show_pdf_page(p2.rect, d.pdf(), 0)

    p3 = result.new_page(width=1760, height=1110)
    d = Drawing(1760, 1110)
    d.text(55, 67, '后级驱动  |  共射放大 + 射极跟随', 43)
    d.text(55, 117, '复用 90 cm 仿真候选的两级驱动。TP_DRV 从第 2 页接入。', 27, MUTE)
    d.text(48, 439, 'TP_DRV', 26, RF)
    driver_stage(d)
    d.line((1415, 555), (1480, 555), color=RF)
    d.box(1480, 505, 220, 108)
    d.text(1500, 552, '匹配网络', 26, RF)
    d.text(1500, 585, '90 cm / 1812CS-392', 17, RF)
    d.text(55, 812, 'RSENSE 为取样件。参照 h90_392 的匹配支路装配，并在实际安装条件下调至 31 MHz。', 27)
    d.text(55, 866, '记录 TP_DRV 与馈点高低平台。增大输入后如出现压缩或过冲，回退衰减挡。', 27)
    d.text(55, 918, f"负载仿真（4 Vpp / 50%）馈点调制度 {record['ant_m_pct']:.2f}%，台式供电。", 25, MUTE)
    d.text(55, 971, '2N3904 封装脚序随实物料号核对，图中 B / C / E 按电极名接线。', 25, MUTE)
    p3.show_pdf_page(p3.rect, d.pdf(), 0)

    source_pages = [
        ((2410, 1390), (50, 175, 2340, 1280), 'C4 载波链  |  晶体振荡、射随、共射',
         'COUTG 后的 OUT 即 TP2，接 AD835 小板 RRF。原 OUT 临时 2 kΩ 负载不装。'),
        ((1630, 1110), (50, 1410, 1550, 2210), 'LM393 U1A  |  20 kHz 振荡',
         'RAMP 接 U1 的 2 / 6 脚。OSC 为 U1 的 1 脚。U1 的 8 脚 +5 V，4 脚 GND。'),
        ((1630, 1110), (1700, 1410, 3200, 2210), 'LM393 U1B  |  占空比、幅度调节',
         'V1 为 RVA 电位器滑端，接 AD835 小板 U3 的 3 脚。U1A 和 U1B 共用同一颗 LM393P。'),
    ]
    for index, ((width, height), clip, heading, note) in enumerate(source_pages, start=4):
        source = fitz.Rect(clip)
        page = result.new_page(width=width, height=height)
        page.show_pdf_page(fitz.Rect(55, 145, 55+source.width, 145+source.height), previous, 0, clip=source)
        d = Drawing(width, height)
        d.text(56, 73, heading, 43)
        d.text(56, height-82, note, 27)
        d.text(56, height-30, f'第 {index} 页  |  前级接线详图', 23, MUTE)
        page.show_pdf_page(page.rect, d.pdf(), 0)

    result.set_metadata({'title':'三级载波、LM393 基带与 AD835 调幅完整展开原理图', 'subject':'31 MHz 发射机 AD835 备选'})
    dest = OUT / '载波_基带_AD835调制_完整展开原理图.pdf'
    result.save(dest, deflate=True, garbage=4)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    for index, page in enumerate(result):
        scale = min(2400/page.rect.width, 1700/page.rect.height)
        page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False).save(PREVIEW / f'page_{index+1}.png')
    print(dest)


if __name__ == '__main__':
    main()
