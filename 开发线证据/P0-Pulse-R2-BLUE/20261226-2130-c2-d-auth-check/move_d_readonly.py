"""合规核查 C2 后续：移出例子 D 的 5 个原始只读快照并中性重命名。

只移动文件与 git 索引，不改任何字节；映射与 SHA-256 写入私有 MANIFEST.md。
"""
import hashlib
import shutil
import subprocess
from pathlib import Path

ROOT = Path("D:/workplace/workplace_Embedded/contest/BoardCraft")
DST = Path("D:/workplace/workplace_Embedded/runs/private/D_0_20mA_readonly")
MAPPING = {
    "examples/D_0_20mA/evidence/raw_schematic.json": "01_raw_schematic.json",
    "examples/D_0_20mA/evidence/raw_pcb.json": "02_raw_pcb.json",
    "examples/D_0_20mA/evidence/raw_source_sch_primitives.json": "03_raw_source_sch_primitives.json",
    "examples/D_0_20mA/frames/原理图_P1_当前会话.png": "04_sch_current.png",
    "examples/D_0_20mA/frames/PCB_2D预览_当前会话.png": "05_pcb_preview.png",
}

tracked = subprocess.check_output(
    ["git", "-C", str(ROOT), "ls-files", "-z", "--"] + list(MAPPING)
)
found = {b.decode("utf-8").replace("\\", "/") for b in tracked.split(b"\0") if b}

DST.mkdir(parents=True, exist_ok=True)
rows = []
for rel, newname in MAPPING.items():
    src = ROOT / rel
    q = DST / newname
    if src.is_file():
        raw = src.read_bytes()
        assert not q.exists(), q
        shutil.move(str(src), str(q))
        assert hashlib.sha256(q.read_bytes()).hexdigest() == hashlib.sha256(raw).hexdigest()
    assert q.is_file(), (rel, q)
    raw = q.read_bytes()
    rows.append((rel, newname, len(raw), hashlib.sha256(raw).hexdigest()))

if found:
    r = subprocess.run(
        ["git", "-C", str(ROOT), "rm", "--cached", "-q", "--"] + sorted(found),
        capture_output=True,
    )
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")

lines = [
    "# 例子 D 原始只读快照（私有本地留存，不随公开仓分发）",
    "",
    "移出日期：2026-12-27｜原因：公开仓合规核查 C2 保守口径（原题授权 NOT_FOUND，原始只读快照不随公开仓分发）。",
    "原跟踪位置：contest/BoardCraft/examples/D_0_20mA/（已从 git 索引移除并加入 .gitignore）。",
    "读取入口：contest/BoardCraft/tools/d_readonly_source.py（默认读取本目录，可用环境变量 D_READONLY_DIR 覆盖）。",
    "",
    "| 原相对路径 | 重命名后 | 字节 | SHA-256 |",
    "| --- | --- | ---: | --- |",
]
for rel, newname, size, sha in rows:
    lines.append(f"| `{rel}` | `{newname}` | {size} | `{sha}` |")
(DST / "MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

print("MOVED 5 FILES, SHA VERIFIED")
for rel, newname, size, sha in rows:
    print(f"{newname:34} {size:8d} {sha[:12]}  <- {rel}")
