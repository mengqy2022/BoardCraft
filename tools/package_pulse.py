"""Build portable Pulse, A/B comparison or native JLCEDA Pro project archives."""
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
tests/check_pcb_stage.py tests/route_rules.py tests/test_project_gate.py tests/test_single_page_gate.py
tools/build_review.py tools/contest_audit.py tools/contest_evidence.py
tools/contest_pins.py tools/project_gate.py tools/single_page_gate.py tools/pulse_geometry.py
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
使用说明见 [R2 工程](examples/F_Pulse_R2/README.md)与 [R1 基线](examples/F_Pulse/README.md)。
自有文档与辅助代码按 CC BY-SA 4.0 提供，见 LICENSE.txt 和 provenance.json。
嘉立创 EDA 器件库、厂商数据及工具适用各自条款。
"""


TRANSFER_FILES = """
tools/quality.py tools/quality-view.html tests/test_quality.py docs/PCB质量评估.md
evidence/quality.json evidence/quality-cli.json evidence/quality-gate.json review/quality.html review/quality.gif
tools/electrical.py tools/electrical_math.py tools/ground_sheet.py tools/ground_gerber.py tools/electrical-view.html
tests/test_electrical.py profiles/electrical-parts.json profiles/b-demo-loads.json
review/electrical-suite.html review/electrical-suite.gif review/b-return-neck.png docs/跨工程电气评审.md
evidence/electrical-suite.json evidence/electrical-suite-cli.json evidence/electrical-suite-gate.json
tools/live_transfer.py tools/width_trial.py tools/transfer.py tests/test_transfer.py
tools/package_pulse.py tools/live_native.py tools/b_revision.py tools/handoff.py tests/test_b_revision.py
profiles/b-abls.json review/b-revision.html
profiles/b-electrical.json tools/b_electrical.py tests/test_b_electrical.py
review/b-electrical.html review/b-electrical.js review/b-electrical-data.js review/b-electrical.gif review/b-electrical.png
evidence/transfer-cli.json evidence/transfer-width.json docs/跨板验证.md
review/transfer.html review/transfer.css review/transfer.js review/transfer-data.js
review/transfer.png review/projects.html
""".split()

OPEN = """BoardCraft 参赛版 v1.0.0 · 嘉立创 EDA 专业版本地工程

1. 完整解压到可写目录。不要直接从 ZIP 打开，不要单独取出 .eprj3。
2. 在嘉立创 EDA 专业版中选择打开本地工程，选择任一目录中与目录同名的 .eprj3。
3. 在工程树中打开原理图 Main / P1 和 PCB1。编辑前先复制整个工程目录。
4. 每个工程包含 .eprj3、sch/Main/Main.ecfg、sch/Main/P1.esch2、pcb/PCB1.epcb2。
   SHA256SUMS.txt 可核对原始文件。专业版保存后文件会变化。

BoardCraft_F_Pulse_R2    推荐先看。温度交互板，36 个器件，22 条网络，USB-C 仅取电。
BoardCraft_F_Pulse       R1 对照版，电路相同，USB、LED、按键焊盘有差异。
BoardCraft_A_Codex       5 V 按键指示灯，6 个器件，4 条网络。原理图有 1 条警告。
BoardCraft_B_Codex       STM32F103 最小系统，19 个器件，15 条网络。原理图有 4 条警告。

BoardCraft_B_R2          B 的独立优化版。23 个器件，15 条网络，原理图有 4 条警告。

以上五份工程使用嘉立创 EDA 专业版 4.1.128 检查，原理图和 PCB 均为 0 错误，0 飞线。
仅供学习和评审。A/B 的独立布局与终检记录待补，B 的晶体脚名、USB 单脚网需核对。
F 的 USB 插合、LED 亮度、按键实物覆盖和电容有效容量待验证。未进行实板验证或生产放行。
工程用到的 EDA 库资源按各自条款使用，授权范围见 LICENSE.txt。
"""


def native_files(legacy=False):
    from live_pulse import files
    from live_transfer import CASES
    from contest_pins import load
    folders = [ROOT/"examples/F_Pulse_R2", ROOT/"examples/F_Pulse", *CASES.values()]
    if not legacy:
        from b_revision import FOLDER
        folders.append(FOLDER)
    for folder in folders:
        project = folder/load(folder/"evidence/inventory.json")["project"]
        require(project.parent == folder and project.is_dir(), "Unexpected project root")
        for name in files(project):
            yield project/name, project.name+"/"+name


def archive_native(z):
    manifest = []
    for f, name in native_files():
        data = f.read_bytes()
        z.writestr(name, data)
        manifest.append(hashlib.sha256(data).hexdigest()+"  "+name+"\n")
    z.writestr("SHA256SUMS.txt", "".join(manifest))
    z.writestr("打开工程.txt", OPEN.encode("utf-8-sig"))
    z.write(ROOT/"LICENSE.txt", "LICENSE.txt")


def archive_review(z, transfer):
    files = [ROOT/p for p in FILES]
    directories = [ROOT/p for p in ("examples/F_Pulse", "examples/F_Pulse_R2", "references")]
    readme = README
    if transfer:
        from live_transfer import CASES
        files.extend(ROOT/p for p in TRANSFER_FILES)
        directories.extend(CASES.values())
        directories.append(ROOT/"examples/B_STM32_R2")
        directories.append(ROOT/"evidence/electrical-planes")
        readme = README.replace("Pulse R1 ↔ R2", "A / B / Pulse R1 ↔ R2").replace(
            "本包只含原创 F，历史对照工程保留在完整仓库。",
            "[PCB 布局与布线质量评估](review/quality.html) · [计分依据与使用说明](docs/PCB质量评估.md)\n\n"
            "[五份工程的电气评审](review/electrical-suite.html) · [检查自己的工程](docs/跨工程电气评审.md)\n\n"
            "在 [工程导航](review/projects.html) 复制路径，使用嘉立创 EDA 专业版打开。\n"
            "[A / B 跨板实验](review/transfer.html) · [操作与复验](docs/跨板验证.md)\n").replace(
            "本包只显示 F，左侧不含历史导航。", "本包保留 A、原 B、B R2 和 F 两个版本。[查看 B R2 修订](review/b-revision.html) · [电气评审](review/b-electrical.html)").replace(
            "python tools/pulse_lab.py --check", "python tools/pulse_lab.py --check\npython tools/transfer.py --check\npython tools/b_revision.py --check\npython tools/b_electrical.py --check\npython tools/electrical.py --check\npython tools/quality.py --check"
        ).replace("pip install Pillow", "pip install Pillow scipy")
    for directory in directories:
        files.extend(f for f in sorted(directory.rglob("*")) if f.is_file()
                     and "__pycache__" not in f.parts and f.suffix not in {".pyc",".miora"}
                     and not (directory.name == "repro_codex" and f.suffix in {".zip",".log",".in",".txt"}))
    for f in files:
        z.write(f,f.relative_to(ROOT).as_posix())
    z.writestr("review/data.js", build(pulse_only=not transfer, transfer=transfer))
    z.writestr("TRANSFER_REVIEW" if transfer else "PULSE_ONLY", "A B F\n" if transfer else "F_Pulse\n")
    z.writestr("README.md",readme)


def package(dest, transfer=False, native=False):
    require(run(ROOT/"examples/F_Pulse",True)["status"]=="ok","Blocked review")
    require(run(ROOT/"examples/F_Pulse_R2",True)["status"]=="ok","Blocked R2 review")
    if not native:
        pulse_lab.verify(pulse_lab.replay())
    if native or transfer:
        import transfer as audit
        import b_electrical
        b_electrical.check()
        require(audit.payload(audit.build()) == audit.OUTPUT.read_text(encoding="utf8"), "Stale transfer index")
    if transfer:
        import electrical
        db=electrical.load(electrical.LIB)
        electrical.suite_check(electrical.build(electrical.suite(db),db,True))
        import quality
        quality.verify(quality.suite())
    with ZipFile(dest,"x",ZIP_DEFLATED,compresslevel=6) as z:
        if native:
            archive_native(z)
        else:
            archive_review(z,transfer)
    with ZipFile(dest) as z:
        require(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()), "Invalid archive")
    print(dest, dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest())


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path,help="New ZIP destination")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--transfer",action="store_true",help="Include A/B and the cross-board review")
    group.add_argument("--native",action="store_true",help="A, B, B R2 and both Pulse revisions with instructions")
    args = parser.parse_args()
    package(args.output,args.transfer,args.native)
