"""Bundle the five editable projects and verify that exact ZIP with JLCEDA Pro CLI."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from contest_pins import require, sha
from live_native import verify
from package_pulse import package


def handoff(destination):
    require(destination.suffix.lower()==".zip", "Use a ZIP destination")
    evidence=destination.with_suffix(".json")
    require(not destination.exists() and not evidence.exists(),"Choose a new output name")
    with TemporaryDirectory(prefix="BoardCraft-export-",dir=destination.parent) as tmp:
        candidate=Path(tmp)/destination.name
        package(candidate,native=True)
        record=verify(candidate)
        require(len(record["projects"])==5 and record["sha256"]==sha(candidate),"Incomplete handoff")
        # Exclusive creation also protects against a destination created during live checks.
        with destination.open("xb") as output:
            output.write(candidate.read_bytes())
        with evidence.open("x",encoding="utf-8",newline="\n") as output:
            json.dump(record,output,ensure_ascii=False,indent=2)
            output.write("\n")
    print(destination,evidence,"CLI re-opened five projects. Production HOLD.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    handoff(parser.parse_args().output)
