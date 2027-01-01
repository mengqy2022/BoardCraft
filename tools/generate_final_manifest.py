"""生成最终文件清单与 SHA256 清单（排除 .git 与清单自身）。"""

import collections
import datetime
import hashlib
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs/audit"
EXCLUDE = {".git", "final-file-list.txt", "sha256-manifest-final.txt"}


def head_ref() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "UNKNOWN"


def main() -> None:
    files = sorted(
        p for p in ROOT.rglob("*")
        if p.is_file() and not EXCLUDE.intersection(p.relative_to(ROOT).parts)
    )
    total = sum(p.stat().st_size for p in files)
    sizes = collections.Counter()
    counts = collections.Counter()
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        top = rel.split("/")[0] if "/" in rel else "(root)"
        sizes[top] += p.stat().st_size
        counts[top] += 1

    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + " +0800"
    meta = [
        "# BoardCraft final file list",
        f"# local_head={head_ref()} generated={stamp}",
        "# scope=working tree excluding .git/ and the two manifest files themselves",
        f"# files={len(files)} bytes={total} MB={total / 1048576:.2f}",
        "# top-level distribution (files / MB):",
    ]
    for name, size in sorted(sizes.items(), key=lambda x: -x[1]):
        meta.append(f"#   {name:28s} {counts[name]:5d} files {size / 1048576:8.2f} MB")
    meta.append("# path")
    (OUT_DIR / "final-file-list.txt").write_text(
        "\n".join(meta) + "\n" + "\n".join(p.relative_to(ROOT).as_posix() for p in files) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    lines = [
        "# BoardCraft final SHA256 manifest",
        f"# local_head={head_ref()} generated={stamp}",
        "# scope=working tree excluding .git/ and the two manifest files themselves",
    ]
    for p in files:
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        lines.append(f"{digest}  {p.relative_to(ROOT).as_posix()}")
    (OUT_DIR / "sha256-manifest-final.txt").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"files={len(files)} bytes={total} MB={total / 1048576:.2f}")


if __name__ == "__main__":
    main()
