"""Pin down the exact byte-level differences between candidate26 and current-EDA recheck."""
import json
from pathlib import Path
from self_review_probe import parse_epcb2, SRC, REC  # reuse only the independent parser

A, B = parse_epcb2(SRC), parse_epcb2(REC)
print("total records A/B:", len(A), len(B))
print("types A:", sorted({r[0] for r in A}))
print("types B:", sorted({r[0] for r in B}))

sa = {r[3]: r for r in A}
sb = {r[3]: r for r in B}
only_a, only_b = set(sa) - set(sb), set(sb) - set(sa)
print("\ndiff line types A-only:", [sa[x][0] for x in only_a])
print("diff line types B-only:", [sb[x][0] for x in only_b])


def key(r):
    return (r[0], r[2].get("id", ""), r[2].get("ticket", ""))


for typ in sorted({sa[x][0] for x in only_a} | {sb[x][0] for x in only_b}):
    da = {r[2].get("id"): r for r in A if r[0] == typ}
    db = {r[2].get("id"): r for r in B if r[0] == typ}
    print("\n=== type", typ, "ids A/B", len(da), len(db), "===")
    for i in sorted(set(da) | set(db), key=str):
        a, b = da.get(i), db.get(i)
        if a is None or b is None:
            print("  id", i, "only in", "A" if b is None else "B")
            continue
        if a[1] == b[1] and a[2] == b[2] and a[3] != b[3]:
            print("  id", i, "raw differs but attrs identical? (whitespace/order)")
        if a[1] != b[1]:
            ka, kb = set(a[1]), set(b[1])
            print("  id", str(i)[:50], "attr keys diff", ka ^ kb)
            for k in sorted(ka & kb):
                if a[1][k] != b[1][k]:
                    va, vb = a[1][k], b[1][k]
                    if isinstance(va, (list, dict)) and isinstance(vb, (list, dict)):
                        ja, jb = json.dumps(va, sort_keys=True), json.dumps(vb, sort_keys=True)
                        print("    attr", k, "equal-as-json", ja == jb, "lenA/B", len(ja), len(jb))
                        if ja != jb and k == "pourFill":
                            # numeric comparison of pourFill paths
                            def nums(x):
                                out = []
                                for seg in x:
                                    for p in (seg.get("path", []) if isinstance(seg, dict) else []):
                                        if isinstance(p, (int, float)):
                                            out.append(float(p))
                                        elif isinstance(p, list):
                                            out += [float(q) for q in p if isinstance(q, (int, float))]
                                        elif isinstance(p, str):
                                            pass
                                return out
                            na, nb = nums(va), nums(vb)
                            print("      pourFill numeric count", len(na), len(nb),
                                  "max abs diff", max((abs(x - y) for x, y in zip(na, nb)), default=None),
                                  "suffix-only", na[:len(nb)] == nb if len(na) >= len(nb) else nb[:len(na)] == na)
                    else:
                        print("    attr", k, "A", repr(va)[:120], "B", repr(vb)[:120])
        if a[2] != b[2]:
            print("  id", str(i)[:50], "header diff", a[2], "->", b[2])
