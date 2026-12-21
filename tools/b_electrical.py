"""Read-only B R2 HSE, AMS1117 and single-load positive-rail screening."""
import argparse
import json

from electrical_math import (gain, crystal, thermal, stack, trace_mohm, via_mohm,
                             supply_drop, rail_tree as solve_tree)

import b_revision as br
from contest_pins import attrs, load, native, records, require, sha
from live_transfer import validate
from pulse_geometry import physical_pads

EV = br.FOLDER/"evidence"
PCB = br.FOLDER/"BoardCraft_B_R2/pcb/PCB1.epcb2"
PROFILE = br.ROOT/"profiles/b-electrical.json"
REPORT = EV/"electrical.json"
WEB = br.ROOT/"review/b-electrical-data.js"
PINS = {"5V": ("J1.1", ["U2.3"]),
        "3V3": ("U2.4", ["U1.1", "U1.9", "U1.24", "U1.36", "U1.48", "U3.16", "U3.4"])}
HOLD = ["HSE_LOAD", "HSE_START_DRIVE", "LDO_STABILITY", "LOAD_RETURN_THERMAL", "ASSEMBLY_STAGE"]


def devices(board, library, profile):
    ids = attrs(board,"Device")
    parts = {ref:library[ids[k]]["META","META"]["attributes"]
             for k,ref in attrs(board,"Designator").items()}
    result = {}
    for ref, spec in profile["parts"].items():
        actual = parts[ref]
        require(all(actual.get(key)==v for key,v in spec.items()), "Part mismatch "+ref)
        result[ref] = {k:actual[k] for k in spec}
    return result


def validate_nets(nets):
    for rail, (start, ends) in PINS.items():
        require(all(nets.get(pin)==rail for pin in [start,*ends]), "Supply endpoints "+rail)
    for name, pins in [("OSC_IN",["Y1.1","C5.1","U1.5"]),("OSC_OUT",["Y1.2","C6.1","U1.6"])]:
        require({p for p,n in nets.items() if n==name} == set(pins), "Crystal endpoints "+name)
    for cap, rail in [("C5","OSC_IN"),("C6","OSC_OUT"),("C8","5V"),("C9","3V3")]:
        require(nets[cap+".1"]==rail and nets[cap+".2"]=="GND","Capacitor return "+cap)
    require(nets["U2.2"]=="3V3" and nets["U2.1"]=="GND", "Regulator return")


def rail_tree(board, pads, rail, model):
    return solve_tree(board, pads, rail, model, *PINS[rail], "GND")


def evaluate():
    revision=br.verify()
    live=validate(br.FOLDER,load(EV/"electrical-cli.json")["B_R2"])
    gate=load(EV/"electrical-gate.json")
    require(gate["exit_code"]==0 and gate["pcb_sha256"]==sha(PCB),"Rule entry gate stale")
    profile=load(PROFILE)
    _,board,footprints=native(PCB,"PCB","FOOTPRINT")
    parts=devices(board,native(PCB,"PCB","DEVICE")[2],profile)
    require(len(parts)==7 and profile["parts"]["U2"]["Supplier Part"]=="C2891839", "Regulator model")
    pads=physical_pads(board,footprints)
    validate_nets({p:n for p,(n,_,_) in pads.items()})
    h=profile["hse"]
    cap=float(parts["C5"]["Value"].removesuffix("pF"))
    require(parts["C5"]==parts["C6"] and parts["C8"]==parts["C9"]
            and parts["C5"]["Tolerance"]==f'±{h["tolerance_percent"]}%'
            and parts["Y1"]["Value"]==f'{h["mhz"]}MHz',"Review component model")
    ratio=gain(h["gm_min_ms"],h["esr_max_ohm"],h["mhz"],h["c0_max_pf"],h["cl_pf"])
    routes={}
    for net in PINS:
        routes.update(rail_tree(board,pads,net,profile["assumptions"]))
    shared={"U1.9":10,"U3.16":20}
    thermal_cases=[thermal(profile["ldo"],v,i,t) for v in (4.75,5,5.25)
                   for i in (100,500,1000) for t in (25,50,70)]
    return dict(schema=1,pcb=revision["sources"]["pcb/PCB1.epcb2"],profile_sha256=sha(PROFILE),
                evidence={n:sha(EV/n) for n in ("electrical-gate.json","electrical-cli.json")},
                cli=live, stack=stack(board), inputs=profile, nominal_gain=ratio,
                crystal_cases=[crystal(h,c,s) for c in (18,20,22,24,27,cap) for s in (3,5,8,10)],
                thermal_cases=thermal_cases, routes=routes,
                shared_example_ma=shared, shared_example_mv=supply_drop(routes,shared),
                unresolved=HOLD, production_release=False)


def web_payload(data):
    return "window.bElectrical="+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n"


def check(data=None):
    data=data if data is not None else evaluate()
    require(data==load(REPORT),"Electrical evidence stale")
    require(WEB.read_text("utf8")==web_payload(data),"Electrical page stale")
    return data


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check",action="store_true")
    group.add_argument("--write",action="store_true",help="Regenerate derived report and browser data only")
    group.add_argument("--require-ready",action="store_true",help="Exit 2 while unresolved checks remain")
    parser.add_argument("--loads",type=json.loads,help='Single-rail currents in mA, e.g. {"U1.9":10,"U3.16":20}')
    args=parser.parse_args()
    data=evaluate()
    if args.write:
        REPORT.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
        WEB.write_text(web_payload(data),encoding="utf8",newline="\n")
    check(data)
    if args.loads is not None:
        require(isinstance(args.loads,dict) and all(type(v) in (float,int) for v in args.loads.values()),
                "Expected pin to mA mapping")
        print("Positive rail only (mV)",supply_drop(data["routes"],args.loads))
    print("B R2 | matched-load gain",data["nominal_gain"]["ratio"],"|",
          len(data["routes"]),"positive paths | HOLD",", ".join(data["unresolved"]))
    if args.require_ready and not data["production_release"]:
        raise SystemExit(2)


if __name__=="__main__":
    main()
