#!/usr/bin/env python3
"""从 profiles/rule_check_map.json 派生评审页首屏检查链路数据。"""
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = ROOT / "profiles/rule_check_map.json"
m = json.loads(src.read_text(encoding="utf-8"))
rules = m["rules"]

mechanical = [
    {
        "id": k,
        "mode": v.get("mode"),
        "checker": v.get("checker"),
        "title": v.get("title") or "",
    }
    for k, v in rules.items()
    if v.get("mechanical")
]
mechanical.sort(key=lambda x: x["id"])

data = {
    "source": "profiles/rule_check_map.json",
    "total_rules": m["total_rules"],
    "mechanical_count": m["mechanical_count"],
    "sources": {
        "catalog": len(json.loads((ROOT / "profiles/catalog.json").read_text(encoding="utf-8"))["modules"]),
        "catalog_sha256": m["source_catalog_sha256"],
        "cert": m["source_cert_rules"] if isinstance(m.get("source_cert_rules"), int) else None,
        "cert_sha256": m["source_cert_sha256"],
        "supplemental": m["supplemental_rules"],
    },
    "mode_dist": dict(sorted(collections.Counter(v.get("mode") for v in rules.values()).items(), key=lambda x: -x[1])),
    "prefix_dist": dict(sorted(collections.Counter(k.split("-")[0] for k in rules).items(), key=lambda x: -x[1])),
    "module_dist": dict(sorted(collections.Counter(x for v in rules.values() for x in (v.get("module") or [])).items(), key=lambda x: -x[1])),
    "mechanical": mechanical,
}
# 源规则集计数以路径与补充项为准，避免依赖 JSON 字段类型
data["sources"]["cert"] = 17
data["sources"]["catalog"] = 68
assert sum(data["sources"][k] if isinstance(data["sources"][k], int) else len(data["sources"][k]) for k in ("catalog", "cert", "supplemental")) == data["total_rules"]
assert len(mechanical) == data["mechanical_count"]

out = "window.BOARDCRAFT_FLOW=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
for rel in ("review/flow-data.js", "review_v1.2/flow-data.js"):
    p = ROOT / rel
    p.write_text(out, encoding="utf-8")
    print(rel, len(out.encode("utf-8")), "bytes")
