"""修复例子 D 历史录制脚本对 5 个已移出只读快照的路径绑定。"""
from pathlib import Path

ROOT = Path("D:/workplace/workplace_Embedded/contest/BoardCraft")
EVID = ROOT / "examples/D_0_20mA/evidence"

# (相对路径, 导入锚点, 相对 tools 的层级, [(旧串, 新串), ...])
PATCHES = [
    ("examples/D_0_20mA/evidence/analyze_pcb.py",
     "BASE = os.path.dirname(os.path.abspath(__file__))\n",
     "../../../tools",
     [("os.path.join(BASE, 'raw_pcb.json')", "str(require('raw_pcb.json'))")]),
    ("examples/D_0_20mA/evidence/analyze_raw.py",
     "BASE = os.path.dirname(os.path.abspath(__file__))\n",
     "../../../tools",
     [("os.path.join(BASE, 'raw_source_sch_primitives.json')", "str(require('raw_source_sch_primitives.json'))")]),
    ("examples/D_0_20mA/evidence/build_flag_fix.py",
     "BASE = os.path.dirname(os.path.abspath(__file__))\n",
     "../../../tools",
     [("os.path.join(BASE, 'raw_source_sch_primitives.json')", "str(require('raw_source_sch_primitives.json'))")]),
    ("examples/D_0_20mA/evidence/build_redraw_stages.py",
     "BASE = os.path.dirname(os.path.abspath(__file__))\n",
     "../../../tools",
     [("os.path.join(BASE, 'raw_source_sch_primitives.json')", "str(require('raw_source_sch_primitives.json'))")]),
    ("examples/D_0_20mA/evidence/stage3/conn_comp.py",
     "sys.stdout.reconfigure(encoding='utf-8')\n",
     "../../../../tools",
     [("'D:/workplace/workplace_Embedded/contest/BoardCraft/examples/D_0_20mA/evidence/raw_source_sch_primitives.json'", "str(require('raw_source_sch_primitives.json'))")]),
    ("examples/D_0_20mA/evidence/stage3/diff_parts.py",
     "sys.stdout.reconfigure(encoding='utf-8')\n",
     "../../../../tools",
     [("B+'raw_source_sch_primitives.json'", "str(require('raw_source_sch_primitives.json'))")]),
    ("examples/D_0_20mA/evidence/stage3/geo_reconstruct.py",
     "sys.stdout.reconfigure(encoding='utf-8')\n",
     "../../../../tools",
     [("B+'raw_source_sch_primitives.json'", "str(require('raw_source_sch_primitives.json'))")]),
    ("examples/D_0_20mA/evidence/stage3/orig_comps_probe.py",
     "sys.stdout.reconfigure(encoding='utf-8')\n",
     "../../../../tools",
     [("'D:/workplace/workplace_Embedded/contest/BoardCraft/examples/D_0_20mA/evidence/raw_source_sch_primitives.json'", "str(require('raw_source_sch_primitives.json'))")]),
    ("examples/D_0_20mA/evidence/stage3/orig_wires_probe.py",
     "sys.stdout.reconfigure(encoding='utf-8')\n",
     "../../../../tools",
     [("'D:/workplace/workplace_Embedded/contest/BoardCraft/examples/D_0_20mA/evidence/raw_source_sch_primitives.json'", "str(require('raw_source_sch_primitives.json'))")]),
]

for rel, anchor, updir, subs in PATCHES:
    p = ROOT / rel
    text = p.read_text(encoding="utf-8")
    assert anchor in text, (rel, "anchor")
    inject = (
        "import sys, os\n"
        "sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '%s')))\n"
        "from d_readonly_source import require\n" % updir
    )
    assert "d_readonly_source" not in text, rel
    text = text.replace(anchor, anchor + inject, 1)
    for old, new in subs:
        assert text.count(old) == 1, (rel, old, text.count(old))
        text = text.replace(old, new, 1)
    p.write_text(text, encoding="utf-8")
    print("PATCHED", rel)
