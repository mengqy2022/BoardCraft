"""例子 D 原始只读快照的统一读取入口。

2026-12-27 合规核查 C2：5 个原始只读快照/截图已移出公开仓，仅提交人本地持有。
默认从工作区 runs/private/D_0_20mA_readonly 读取，可用 D_READONLY_DIR 覆盖；
缺失时明确报错，不回退到已移出的仓内路径。
"""
import os
from pathlib import Path

NAME_MAP = {
    "raw_schematic.json": "01_raw_schematic.json",
    "raw_pcb.json": "02_raw_pcb.json",
    "raw_source_sch_primitives.json": "03_raw_source_sch_primitives.json",
    "原理图_P1_当前会话.png": "04_sch_current.png",
    "PCB_2D预览_当前会话.png": "05_pcb_preview.png",
}


def readonly_dir():
    override = os.environ.get("D_READONLY_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return Path(__file__).resolve().parents[3] / "runs/private/D_0_20mA_readonly"


def require(name):
    """按历史文件名返回私有目录中的实际路径；缺失时给出可执行提示。"""
    if name not in NAME_MAP:
        raise KeyError("unknown D readonly source: " + name)
    path = readonly_dir() / NAME_MAP[name]
    if not path.is_file():
        raise FileNotFoundError(
            "D 原始只读快照缺失: %s；请设置环境变量 D_READONLY_DIR 指向私有留存目录" % path
        )
    return path
