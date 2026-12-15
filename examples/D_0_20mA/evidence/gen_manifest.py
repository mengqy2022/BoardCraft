"""按实际录制结果生成 gif_frames/manifest.json（原理图 14 帧 + PCB 布局/布线过程 18 帧）。"""
import json, os, hashlib

EV = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(EV, 'gif_frames')

SCH = [
    ('00_blank', '新建空白图页（含图框/标题栏）', '嘉立创EDA 专业版 · 原理图 Sheet P1'),
    ('01_texts', '绘制 14 个功能分区标题', 'TYPE-C / DC-DC / LDO / USB转串口 / OLED / 主控 / 电流输出 等'),
    ('02_parts_B', '放置 TYPE-C 接口电路', 'USB1 + CC 电阻 + ESD 阵列 + 滤波电容'),
    ('03_parts_C', '放置 DC-DC 升压 / LDO 降压电源电路', 'MT3608 升压 + XC6209 降压 + 电感/二极管/肖特基'),
    ('04_parts_D', '放置功能按键与晶振电路', 'KEY1 按键 + X1 8MHz 晶振 + 负载电容'),
    ('05_parts_E', '放置 USB 转串口 / OLED 显示电路', 'CH340N + 2.54-4P 接口 + 0.96寸 I2C OLED'),
    ('06_parts_G', '放置分立器件电流输出电路', '运放 + 双运放 + 精密电阻 + 采样电阻网络'),
    ('07_parts_F', '放置集成芯片电流输出电路', 'U6 主控 + U7 电流输出 + U5/U8 运放 + U2 LDO'),
    ('08_parts_A', '放置电压采集 / ADC / M3 螺丝孔', 'C15/C17 分压 + U3 运放 + M3 定位孔'),
    ('09_wires_1', '绘制导线（前半：电源与主控）', '175 条导线中的第 1 批'),
    ('10_wires_2', '绘制导线（后半：电流输出与采样）', '175 条导线中的第 2 批'),
    ('11_flags', '放置电源与地网络符号并修复网名', 'VCC / GND / VBUS / +3V3 / +12V 等网络标志'),
    ('12_final', '原理图连线完成（SCH-26 分框前）', '78 器件 / 175 导线 / 45 网络 / 37 NC 引脚'),
    ('13_sch_frames', 'SCH-26 功能分框（14 个模块框）', '按功能分框：主控 / 电源 / 接口 / 电流输出 / 采样 / 螺丝孔'),
]

PLACE_DESC = [
    '接口/安装孔/连接器（C7 C8 R2 U2 C5 C6 等 10 个）',
    'USB1 接口与 Q2 输出级（R18 C9 U3 R17 C23 Q2 CN2 USB1 C22 R14）',
    'DC-DC 升压与 LDO 输入级（C10 C12 R4 U4 C24 R3 R6 C21 U1 R1）',
    '电流采样与运放级（C2 C1 R19 D1 R15 U7 C4 C3 R20 R16）',
    '主控 U6 与电感 L1（R12 D2 U6 C25 R13 C20 L1 R5 C11 C14）',
    '模拟前端与精密电阻（C16 R7 C17 U5 R8 C13 Q1 R11 R9 D3）',
    '电压采集 / 晶振 / 运放 U8（C27 C15 R21 C26 CN1 CN3 C19 U8 X1 C18）',
    '按键与剩余无源件（R10 D4 SW3 SW4 SW1 SW2 SCREW3 SCREW4）',
]
ROUTE_DESC = [
    'VBUS 电源主干：59 段走线 / 6 过孔',
    '+3V3 电源主干：80 段走线 / 7 过孔',
    '+12V 电源主干：42 段走线 / 8 过孔',
    'GND 地网络：62 段走线 / 44 过孔（含底层换层过孔）',
    '电流输出与采样信号：60 段走线 / 6 过孔',
    '传感器与模拟前端：58 段走线 / 2 过孔',
    '主控 IO 信号：60 段走线',
    '剩余网络与 PA 口：71 段走线 / 2 过孔',
]

out = []
for name, action, detail in SCH:
    p = os.path.join(FR, name + '.png')
    if not os.path.exists(p):
        raise SystemExit('missing ' + p)
    out.append({'frame': name, 'action': action, 'detail': detail, 'file': p})

pcb = [('pcb_00_empty', 'PCB 板框完成（空板待布局）', '78 个器件待摆放；品红 = Board Outline 图层')]
for i in range(8):
    pcb.append(('pcb_%02d_place%d' % (i + 1, i + 1),
                 'PCB 布局 %d/8：摆放 %d 个器件' % (i + 1, 10 if i < 7 else 8),
                 PLACE_DESC[i]))
for i in range(8):
    pcb.append(('pcb_%02d_route%d' % (i + 1, i + 1),
                 'PCB 布线 %d/8：布 %s' % (i + 1, ROUTE_DESC[i].split('：')[0]),
                 ROUTE_DESC[i]))
pcb.append(('pcb_09_done', 'PCB 布线完成（铺铜 + 覆铜，DRC 0/0）',
            '484 走线 / 75 过孔 / 2 层铺铜 / 45 网络全连通 / 飞线 0'))

for name, action, detail in pcb:
    p = os.path.join(FR, name + '.png')
    if not os.path.exists(p):
        raise SystemExit('missing ' + p)
    out.append({'frame': name, 'action': action, 'detail': detail, 'file': p})

# 唯一性校验
md5s = []
for m in out:
    md5s.append(hashlib.md5(open(m['file'], 'rb').read()).hexdigest())
if len(set(md5s)) != len(md5s):
    dup = [m['frame'] for m in out if md5s.count(hashlib.md5(open(m['file'], 'rb').read()).hexdigest()) > 1]
    raise SystemExit('重复帧: ' + ', '.join(dup))

json.dump(out, open(os.path.join(FR, 'manifest.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print('manifest.json 已生成：%d 帧，全部唯一' % len(out))
for i, m in enumerate(out):
    print('  %2d. %-18s %s' % (i + 1, m['frame'], m['action']))
