import io, os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', '赛事', '目标验收表.md')
new = ('| G-18 | 例子 D 0-20mA 电流输出板复现与重画 | 原工程只读复现；重画原理图/PCB 真实截图；'
       '原理图与 PCB DRC 门禁；分步 GIF | 原理图 0 error/0 fatal；PCB DRC 0；16 帧真实分步 GIF | '
       '**部分完成（2026-12-15 二次返工）**：阶段一只读复现原云端工程（78 器件/265 引脚/45 网、原理图 0 error+1 warn、PCB 2 层/401 线/73 孔/2 铺铜/DRC 0）。'
       '阶段二按用户要求重画，因重排版坐标造成引脚重叠、DRC 未过。阶段三在半离线本地工程 `BoardCraft_D_0_20mA_重制` 按原工程 DRC=0 的原始坐标/网名重画：'
       '原理图 14 功能标题 + 81 器件 + 116 导线 + 77 网络符号，严格 DRC **0 error / 0 fatal / 4 warn**（SHOWDANDLING 1 / CHECKFLOATPIN 2 / ATTRMATCHCODE 1），逐脚网表丢失网名 0，但连通分区与原图仍有少量差异；'
       'PCB 78 器件 + layer 11 板框 + 极速布线 181 线/22 孔，**DRC 仍 384 项未通过**（No Connection 185 / SMD Pad 170 / TH Pad 14 / Safe Spacing 7 / 其它 8），'
       '根因是原工程封装几何未随快照保留、系统库封装不一致。已合成 **16 帧真实分步 GIF** `evidence/D_分步绘制全过程.gif`（1982×1164），在独立演示工程逐阶段绘制截图，帧清单见 `evidence/gif_frames/manifest.json`。'
       '**未验证**：样机、SMT、Gerber/制造、带载/温升/纹波/EMC；原工程未修改、非原创。详见 `examples/D_0_20mA/README.md` | '
       '`examples/D_0_20mA/README.md`、`evidence/D_分步绘制全过程.gif`、`evidence/gif_frames/manifest.json`、`evidence/redraw_D_check8.json`、`evidence/pcb_check_final.json` |')
lines = open(p, encoding='utf-8').read().splitlines()
for i, line in enumerate(lines):
    if line.startswith('| G-18 |'):
        lines[i] = new
        break
else:
    raise SystemExit('G-18 not found')
open(p, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('updated G-18')
