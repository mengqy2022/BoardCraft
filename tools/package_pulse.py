"""Build a portable F-only archive. Originals and historical cases are not included."""
from pathlib import Path
import argparse
import hashlib
from zipfile import ZipFile, ZIP_DEFLATED

from build_review import build
from project_gate import ROOT, run
from contest_pins import require

FILES = """
LICENSE.txt provenance.json profiles/contest-examples.json profiles/catalog.json
tests/check_pcb_stage.py tests/route_rules.py tests/test_project_gate.py
tools/build_review.py tools/contest_audit.py tools/contest_evidence.py
tools/contest_pins.py tools/project_gate.py tools/pulse_geometry.py
review/index.html review/style.css review/app.js
""".split()

README = """# BoardCraft · Pulse R1

解压整个包，打开 [离线评审页](review/index.html)。本包只含原创 F，历史对照工程保留在完整仓库。
[案例介绍及编译方法](examples/F_Pulse/README.md) · [设计输入](examples/F_Pulse/DESIGN.md) · [工程评审](examples/F_Pulse/REVIEW.md)

从解压目录执行以下命令。

~~~sh
python -m pip install Pillow "shapely>=2,<3"
python tools/project_gate.py --recompute
python tools/build_review.py --check
~~~

评审为归档及设计验证。固件可重新编译，未烧录、未实测、不作生产放行。
自有文档与辅助代码按 CC BY-SA 4.0 提供，见 LICENSE.txt 和 provenance.json。
嘉立创 EDA 器件库、厂商数据及工具适用各自条款。
"""


def package(dest):
    require(run(ROOT/"examples/F_Pulse",True)["status"]=="ok","Blocked review")
    payload = build(True)
    files = [ROOT/p for p in FILES]
    for directory in ("examples/F_Pulse","references"):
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
