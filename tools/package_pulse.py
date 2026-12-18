"""Build a portable review archive of Pulse R1 and R2. A to E are excluded."""
from pathlib import Path
import argparse
import hashlib
from zipfile import ZipFile, ZIP_DEFLATED

from build_review import build
import pulse_lab
from project_gate import ROOT, run
from contest_pins import require

FILES = """
LICENSE.txt provenance.json docs/封装图纸核对.md profiles/contest-examples.json profiles/catalog.json
tests/check_pcb_stage.py tests/route_rules.py tests/test_project_gate.py
tools/build_review.py tools/contest_audit.py tools/contest_evidence.py
tools/contest_pins.py tools/project_gate.py tools/pulse_geometry.py
tools/live_pulse.py tools/pulse_preflight.py tools/pulse_revision.py tools/land_patterns.py
profiles/pulse-land-patterns.json tests/test_pulse_r2.py
docs/故障实验室.md tools/pulse_lab.py tests/test_pulse_lab.py assets/pulse-lab.mp4
review/lab.html review/lab.css review/lab.js review/lab-data.js
review/index.html review/style.css review/app.js review/pulse.js assets/pulse-review.mp4 assets/pulse-r2.mp4
""".split()

README = """# BoardCraft · Pulse R1 ↔ R2

解压整个包，打开 [离线评审页](review/index.html)。本包只含原创 F，历史对照工程保留在完整仓库。
[交互故障实验室](review/lab.html) · [六种错误的核查方法](docs/故障实验室.md) · [42 秒实际操作](assets/pulse-lab.mp4)

[56 秒演示](assets/pulse-r2.mp4) 在完整版评审页录制。本包只显示 F，左侧不含历史导航。
[封装图纸核对](docs/封装图纸核对.md) · [R2 修订与复核](examples/F_Pulse_R2/README.md) · [R1 案例介绍及编译方法](examples/F_Pulse/README.md) · [设计输入](examples/F_Pulse/DESIGN.md) · [工程评审](examples/F_Pulse/REVIEW.md)

从解压目录执行以下命令。

~~~sh
python -m pip install Pillow "shapely>=2,<3"
python tools/project_gate.py --recompute
python tools/pulse_preflight.py --check
python tools/project_gate.py examples/F_Pulse_R2 --recompute
python tools/pulse_preflight.py --r2 --check
python tools/build_review.py --check
python tools/pulse_lab.py --check
python -m unittest discover -s tests -p "test_*.py"
~~~

可选安装嘉立创 EDA 专业版并将 lceda-pro 加入 PATH，运行 `python tools/live_pulse.py --r2` 在临时副本重查 R2。去掉 `--r2` 可查 R1。
请先看 [R2 投板前检查](examples/F_Pulse_R2/PREFLIGHT.md)与 [R1 基线](examples/F_Pulse/PREFLIGHT.md)。四组事项待复核，未放行生产。固件已编译，未烧录实测。
自有文档与辅助代码按 CC BY-SA 4.0 提供，见 LICENSE.txt 和 provenance.json。
嘉立创 EDA 器件库、厂商数据及工具适用各自条款。
"""


def package(dest):
    require(run(ROOT/"examples/F_Pulse",True)["status"]=="ok","Blocked review")
    require(run(ROOT/"examples/F_Pulse_R2",True)["status"]=="ok","Blocked R2 review")
    pulse_lab.verify(pulse_lab.replay())
    payload = build(True)
    files = [ROOT/p for p in FILES]
    for directory in ("examples/F_Pulse","examples/F_Pulse_R2","references"):
        files.extend(f for f in sorted((ROOT/directory).rglob("*")) if f.is_file()
                     and "__pycache__" not in f.parts and f.suffix not in {".pyc",".miora"})
    with ZipFile(dest,"x",ZIP_DEFLATED,compresslevel=6) as z:
        for f in files:
            z.write(f,f.relative_to(ROOT).as_posix())
        z.writestr("review/data.js",payload)
        z.writestr("PULSE_ONLY","F_Pulse\n")
        z.writestr("README.md",README)
    with ZipFile(dest) as z:
        require(z.testzip() is None, "Archive CRC")
    print(dest, dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest())


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path,help="New ZIP destination")
    package(parser.parse_args().output)
