# Pulse R2 投板前检查

**设计资料可复查，生产暂缓。** [图纸尺寸](evidence/preflight.json)和[逐焊盘数据](evidence/patterns.json)来自当前原生 PCB。[R1 的核对记录](../F_Pulse/PREFLIGHT.md)保留历史差异和图纸出处。

| 项目 | 已核实 | 关闭条件 |
| --- | --- | --- |
| USB1 | 六个端子和四个屏蔽焊脚的位置、铜垫及槽孔与 [C283540 第 1 页](https://datasheet.lcsc.com/datasheet/pdf/26d9c5bff410f020782d77a1fd4062b2.pdf)推荐值对齐。Gerber 中 4 个竖向槽的钻刀直径 0.50 mm、刀程 0.70 mm。 | 下排槽心到现板下边 1.862 mm，图示基线 2.60 mm 尚未确认是否指定板边。联系供应商或取得样件核对，确认插合深度、成品槽宽和焊脚覆盖。锁定的 USB1 未移位。 |
| LED1 | [C2843868 第 9 页](https://datasheet.lcsc.com/datasheet/pdf/c7b4bb8841da5973ba31f9cd1a1b23d8.pdf#page=9)给出 1.30 × 1.20 mm 单垫和 5.70 × 4.60 mm 外包络。行距由等间隔推导。 | 复核极性、贴片方向及钢网。在 3.3 V、560 Ω 条件下测三路电流及可辨识性。第 4 页的 20 mA 工况不能证明低电流亮度。 |
| SW1、SW2 | 由 [C318884 第 1 页](https://datasheet.lcsc.com/datasheet/pdf/56c8799ae5193945a16a1ffbe378246a.pdf)推算的 3.75 mm 行距已落实。 | 以 1∶1 贴装图和样件复核焊端重叠、按压空间及实际触点方向。 |
| C1、C3 | 保留 4.7 µF 和 10 µF 的 25 V X5R。根据 [AP2112 第 1、2 页](https://www.diodes.com/assets/Datasheets/AP2112.pdf)分别按有效 1 µF 预算。扣除 10% 负公差后需再保留约 23.64% 和 11.11%。 | 补齐准确料号的偏压、温度和老化降容，验证最差工况容量、启动与负载阶跃。 |

核对了 [C1779](https://www.lcsc.com/product-detail/C1779.html) 和 [C15850](https://www.lcsc.com/product-detail/C15850.html) 的原厂型号。两页均指向同一份 [Samsung 2015 系列目录](https://datasheet.lcsc.com/datasheet/pdf/02336ea48ea44ca18c72517dd3cb7b47.pdf)，SHA-256 为 `96baebe4bd0ce363e87be28b5b003f511f1502e084a6fc4f02333ded56c808f6`。未取得 CL21A475KAQNNNE、CL21A106KAYNNNE 对应的实际偏压曲线，报告中的有效容量保留为空。

`python tools/pulse_preflight.py --r2 --require-ready` 预期返回 2 并列出四组待核项。离线判据不提供自动投产授权。完整 DFM、热、EMC、样机运行和标定均未验证。
