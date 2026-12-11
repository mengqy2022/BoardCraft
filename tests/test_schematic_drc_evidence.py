"""案例3：核对 STM32 工程真实留下的 DRC 证据（无需 EDA 在线）。

本测试读取 SCHEMATIC_REVIEW.md 中第二轮 DRC 结果，验证：
  - 0 error / 0 fatal / 0 短路；
  - 11 个 warn 已按 ONENETNAME / CHECKFLOATPIN 分类；
  - 15 个关键网名在审查记录中齐全。

如需在线重跑 DRC（需嘉立创EDA 已打开且 CLI 可用）：
  lceda-pro invoke --session <用户会话ID> --code-file <导出DRC的脚本.js>
  其中代码核心：await eda.sch_Drc.check(true, false, true)
  注意：在线重跑会改变编辑器活动文档焦点，且本项目为 origin:user 会话，
        提交演示时以本离线证据核对为准，不干扰用户窗口。
"""

import re
import sys
import unittest
from pathlib import Path

# 优先读仓库内证据副本（GitHub clone 后可复现），回退到原工作区路径（本地兼容）。
_REPO_ROOT = Path(__file__).resolve().parents[1]
_LOCAL_COPY = _REPO_ROOT / "evidence" / "SCHEMATIC_REVIEW.md"
_WORKSPACE_COPY = (
    Path(__file__).resolve().parents[3]
    / "projects"
    / "STM32F103C8T6_MinSys_R1"
    / "SCHEMATIC_REVIEW.md"
)
REVIEW = _LOCAL_COPY if _LOCAL_COPY.exists() else _WORKSPACE_COPY

KEY_NETS = [
    "3V3", "GND", "5V", "NRST", "BOOT0", "OSC_IN", "OSC_OUT",
    "SWDIO", "SWCLK", "UART1_TX", "UART1_RX",
    "USB_DP", "USB_DM", "USBFS_DP", "USBFS_DM",
]


class TestSchematicDrcEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not REVIEW.exists():
            raise FileNotFoundError(f"证据文件不存在：{REVIEW}")
        cls.text = REVIEW.read_text(encoding="utf-8", errors="replace")

    def test_01_drc_zero_error(self):
        self.assertIn("error / fatal", self.text)
        self.assertRegex(self.text, r"error\s*/\s*fatal\s*\|\s*\*\*0\*\*")

    def test_02_drc_zero_short(self):
        self.assertIn("GLOBALNETSHORTED", self.text)
        self.assertRegex(self.text, r"GLOBALNETSHORTED[^\n]*\|\s*\*\*0\*\*")

    def test_03_warn_classified(self):
        self.assertIn("ONENETNAME×8", self.text)
        self.assertIn("CHECKFLOATPIN×3", self.text)

    def test_04_fifteen_key_nets_present(self):
        found = [n for n in KEY_NETS if re.search(rf"\b{re.escape(n)}\b", self.text)]
        missing = [n for n in KEY_NETS if n not in found]
        self.assertEqual(missing, [], f"审查记录中缺失的关键网名：{missing}")
        self.assertGreaterEqual(len(found), 15)


if __name__ == "__main__":
    unittest.main(verbosity=2)
