"""Build in a separate directory. Never flashes a device."""
from pathlib import Path
from math import exp
import hashlib
import struct
import subprocess
import sys

src = Path(__file__).resolve().parent
out = Path(sys.argv[1] if len(sys.argv)>1 else "build-pulse").resolve()
out.mkdir(exist_ok=True,parents=True)

def adc(t):
    ratio = exp(3380*(1/(273.15+t)-1/298.15))
    return 4095*ratio/(1+ratio)

cuts = [round(adc(i+0.5)) for i in range(50)]
assert all(a>b for a,b in zip(cuts,cuts[1:]))
(out/"curve.h").write_text("static const unsigned short threshold[] = {"+
                           ",".join(map(str,cuts))+"};\n", encoding="ascii")

def run(*args):
    subprocess.run(args,cwd=out,check=True)

if "--host" in sys.argv[2:]:
    run("gcc","-std=gnu11","-Wall","-Werror","-DHOST_CHECK","-I.",src/"pulse.c","-o","test.exe")
    run(out/"test.exe")
    print("Host check: 100 boundaries, nominal 25 C, short and open passed")
else:
    run("arm-none-eabi-gcc","-std=gnu11","-mcpu=cortex-m3","-mthumb","-Os","-Wall","-Werror",
        "-ffreestanding","-nostdlib","-Wl,--build-id=none","-T",src/"flash.ld","-I.",src/"pulse.c",
        "-o","pulse.elf","-lgcc")
    run("arm-none-eabi-objcopy","-O","binary","pulse.elf","pulse.bin")
    run("arm-none-eabi-size","pulse.elf")
    image=(out/"pulse.bin").read_bytes()
    stack,reset=struct.unpack("<II",image[:8])
    assert stack == 0x20005000 and reset & 1 and 0x08000040 <= reset < 0x08000000+len(image)
    print("Stack %08x / reset %08x / bytes %d" % (stack, reset, len(image)))
    print("SHA-256",hashlib.sha256(image).hexdigest())
