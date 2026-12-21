"""Open each verified native ZIP member project in a disposable JLCEDA Pro CLI session."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from contest_pins import require, sha
import live_pulse
import live_transfer
from package_pulse import native_files


def unpack(z, tmp, legacy=False):
    expected = dict((key, source) for source, key in native_files(legacy))
    require(len(expected) == (16 if legacy else 20) and len(z.namelist()) == len(expected)+3 and
            set(z.namelist()) == set(expected) | {"LICENSE.txt", "打开工程.txt", "SHA256SUMS.txt"},
            "Expected the native-only archive")
    manifest = []
    for key, source in expected.items():
        data = z.read(key)
        require(data == source.read_bytes(), "Native source mismatch: "+key)
        manifest.append(hashlib.sha256(data).hexdigest()+"  "+key+"\n")
        file = tmp/key
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
    require("".join(manifest).encode() == z.read("SHA256SUMS.txt") and z.testzip() is None,
            "Invalid archive checksums")
    return {src.parent.name:src.parent.parent for src in expected.values() if src.suffix==".eprj3"}


def verify(archive, legacy=False):
    result = dict(archive=archive.name, sha256=sha(archive), production_release=False, projects={})
    with TemporaryDirectory(prefix="BoardCraft-native-") as directory, ZipFile(archive) as z:
        tmp = Path(directory)
        folders = unpack(z, tmp, legacy)
        tool = next(s.strip() for s in live_pulse.command("--help").splitlines()
                    if s.strip().startswith("JLCEDA Pro "))
        for name, folder in folders.items():
            target = tmp/name
            sources = live_pulse.hashes(target)
            sch, pcb = live_pulse.inspect_copy(target)
            record = dict(name=name, utc=datetime.now(timezone.utc).isoformat(), tool=tool,
                          sources=sources, pcb=pcb,
                          method="CLI copy / rebuildAllCopperRegions / check(true,false,true) / getRatlines")
            if folder in live_transfer.CASES.values() or name=="BoardCraft_B_R2":
                record["schematic"] = sch
                summary = live_transfer.validate(folder, record)
            else:
                record["sch"] = sch
                summary = live_pulse.validate(record, folder)
            result["projects"][name] = record
            print(name, summary, flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", type=Path, help="New evidence JSON")
    parser.add_argument("--legacy", action="store_true", help="Check the original four-project ZIP without B R2")
    args = parser.parse_args()
    require(not args.out or not args.out.exists(), "Use a new evidence file")
    result = verify(args.archive, args.legacy)
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
            f.write("\n")
