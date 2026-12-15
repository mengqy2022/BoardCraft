"""标定 PCB 画布的 像素→mil 映射，并用探针线测出板框真实 mil 范围。

原理：临时在 Board Outline 层画一条已知尺寸的探针矩形（x∈[0,100]），与板框同色，
      通过两者在渲染图中的像素位置差反推比例尺与原点。
"""
import json, os, subprocess, base64, time, sys
from PIL import Image

EV = os.path.dirname(os.path.abspath(__file__))
EVD = os.path.dirname(EV)
CLI = 'E:/Software/lceda-pro/lceda-pro.exe'
SESSION = 'f7d8d097-a01f-4663-b613-efae0fe00149'
FRAMES = os.path.join(EVD, 'gif_frames')
TMP = os.path.join(EV, '_cal')
os.makedirs(TMP, exist_ok=True)


def invoke(code=None, code_file=None, args=None, timeout=300000):
    cmd = [CLI, 'invoke', '--session', SESSION, '--timeout', str(timeout)]
    cmd += ['--code-file', code_file] if code_file else ['--code', code]
    if args is not None:
        cmd += ['--args', json.dumps(args)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    ls = [l for l in p.stdout.splitlines() if l.startswith('{"ok"')]
    if not ls:
        raise RuntimeError((p.stdout + p.stderr)[:600])
    return json.loads(ls[-1])['value']


def grab(tab, tag):
    invoke(code="await eda.dmt_EditorControl.activateDocument('%s');"
                "await eda.dmt_EditorControl.zoomToAllPrimitives('%s');"
                "await new Promise(r=>setTimeout(r,900));return true;" % (tab, tab), timeout=120000)
    time.sleep(1.3)
    r = invoke(code_file=os.path.join(EVD, 'capture_tab.js'), args={'tabId': tab}, timeout=180000)
    data = base64.b64decode(r['data'] if 'data' in r else r['value']['data'])
    p = os.path.join(TMP, tag + '.png')
    open(p, 'wb').write(data)
    return p


def magenta_boxes(path):
    """返回所有品红连通块的包围盒（按 x 排序）。"""
    im = Image.open(path).convert('RGB')
    w, h = im.size
    px = im.load()
    mask = bytearray(w * h)
    for y in range(h):
        base = y * w
        for x in range(w):
            r, g, b = px[x, y]
            if r > 110 and g < 90 and b > 110:
                mask[base + x] = 1
    # 简易连通域（4 邻接，栈展开）
    seen = bytearray(w * h)
    boxes = []
    for y in range(h):
        base = y * w
        for x in range(w):
            if mask[base + x] and not seen[base + x]:
                st = [(x, y)]
                seen[base + x] = 1
                x0 = x1 = x; y0 = y1 = y; cnt = 0
                while st:
                    cx, cy = st.pop()
                    cnt += 1
                    if cx < x0: x0 = cx
                    if cx > x1: x1 = cx
                    if cy < y0: y0 = cy
                    if cy > y1: y1 = cy
                    for nx, ny in ((cx+1,cy),(cx-1,cy),(cx,cy+1),(cx,cy-1)):
                        if 0 <= nx < w and 0 <= ny < h:
                            nb = ny*w+nx
                            if mask[nb] and not seen[nb]:
                                seen[nb] = 1
                                st.append((nx, ny))
                if cnt > 40:
                    boxes.append((x0, y0, x1, y1, cnt))
    boxes.sort(key=lambda b: b[0])
    return boxes


def main():
    TAB = invoke(code_file=os.path.join(EV, 'probe_pcb_tabs.js'))['TAB']
    print('TAB =', TAB)

    p0 = grab(TAB, 'base')
    boxes = magenta_boxes(p0)
    print('base 品红块数 =', len(boxes))
    for b in boxes:
        print('   ', b)

    # 临时探针：layer 11, x∈[0,100], y∈[2023.5039,2123.5039]
    probe = {'net': '', 'layer': 11, 'poly': ['R', 0, 2123.5039, 100, 100, 0, 0]}
    r = invoke(code="""
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const poly=eda.pcb_MathPolygon.createPolygon(%s);
const o=await eda.pcb_PrimitivePolyline.create('',11,poly,10,false);
if(o){ if(o.done) await o.done(); }
await new Promise(r=>setTimeout(r,900));
return {n:(await eda.pcb_PrimitivePolyline.getAll()||[]).length, id:o&&o.primitiveId};
""" % json.dumps(probe['poly']), timeout=120000)
    print('probe created ->', r)

    p1 = grab(TAB, 'probe')
    boxes1 = magenta_boxes(p1)
    print('probe 品红块数 =', len(boxes1))
    for b in boxes1:
        print('   ', b)

    # 清理探针
    invoke(code="""
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
let n=0;
for(const p of (await eda.pcb_PrimitivePolyline.getAll())||[]){
  if(p.layer===11){ const poly=p.polygon.polygon; if(poly[1]===0 && poly[2]===2123.5039){ try{await eda.pcb_PrimitivePolyline.delete(p.primitiveId); n++;}catch(e){} } }
}
await new Promise(r=>setTimeout(r,600));
return {deleted:n, left:(await eda.pcb_PrimitivePolyline.getAll()||[]).length};
""", timeout=120000)
    print('probe cleanup done')

    # 标定
    if len(boxes1) >= 2:
        probe_box = boxes1[0] if boxes1[0][0] < boxes1[1][0] else boxes1[1]
        board_box = boxes1[-1]
        scale = (probe_box[2]-probe_box[0]) / 100.0      # px per mil
        # 探针左边缘 = x 0 mil
        board_x1 = (board_box[0]-probe_box[0]) / scale
        board_x2 = (board_box[2]-probe_box[0]) / scale
        board_y1 = (board_box[3]-probe_box[3]) / scale + 2023.5039   # 探针下边缘 = y 2023.5039
        board_y2 = (board_box[1]-probe_box[3]) / scale + 2023.5039
        print('\n=== 标定结果 ===')
        print('scale = %.4f px/mil' % scale)
        print('板框 x: %.1f .. %.1f mil  (宽 %.1f)' % (board_x1, board_x2, board_x2-board_x1))
        print('板框 y: %.1f .. %.1f mil  (高 %.1f)' % (board_y1, board_y2, board_y2-board_y1))
        json.dump({'scale': scale, 'boardX1': board_x1, 'boardX2': board_x2,
                   'boardY1': board_y1, 'boardY2': board_y2},
                  open(os.path.join(EV, 'canvas_calibration.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
