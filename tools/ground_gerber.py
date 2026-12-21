"""Read only the single bottom pour produced by JLCEDA Pro 4.1.128 one-click export."""
import base64
from io import BytesIO
from math import atan2, ceil, cos, hypot, pi, sin
import re
from zipfile import ZipFile

from shapely import LineString, Polygon, union_all
from contest_pins import require
from pulse_geometry import MM

EXPORT="""const f=await eda.pcb_ManufactureData.getGerberFile("review_only");
if(!f)throw Error("No Gerber");
const b=new Uint8Array(await f.arrayBuffer());
let str="";for(let i=0;i<b.length;i+=4096)str+=String.fromCharCode(...b.slice(i,i+4096));
return btoa(str)"""


def export_bottom(invoke):
    with ZipFile(BytesIO(base64.b64decode(invoke(EXPORT),validate=True))) as z:
        return z.read("Gerber_BottomLayer.GBL")


def bottom(raw):
    """Separate the region from the circular aperture swept on its perimeter."""
    text=raw.decode("ascii").replace("\r","")
    require(text.startswith("G04 Layer: BottomLayer*") and "%FSLAX45Y45*%" in text
            and "%MOMM*%" in text and text.count("G04 Copper Start*")==1
            and text.count("G04 Copper End*")==1 and "G75*" in text,"Unsupported Gerber format")
    head,rest=text.split("G04 Copper Start*")
    lines=rest.split("G04 Copper End*")[0].strip().splitlines()
    require(all(l.startswith(("%ADD","%FS","%MO")) for l in head.splitlines() if l.startswith("%"))
            and lines.count("G36*")==lines.count("G37*")==1 and lines[0]=="G36*","Unsupported polarity or region")
    diameters={d:float(mm)/MM for d,mm in re.findall(r"%ADD(\d+)C,([\d.]+)\*%",head)}
    region=True
    radius=None
    outline=None
    points=[]
    strokes=[]
    def finish():
        if len(points)>1:
            require(radius and radius>0,"No circular aperture")
            strokes.append(LineString(points).buffer(radius,quad_segs=32))
        points.clear()
    for line in lines[1:]:
        if line=="G37*":
            require(len(points)>3 and points[0]==points[-1],"Unclosed pour")
            # The native exporter connects holes to the outer ring by retraced cuts.
            outline=Polygon(points).buffer(0)
            require(not outline.is_empty,"No dark area")
            points.clear()
            region=False
            continue
        aperture=re.fullmatch(r"G54D(\d+)\*",line)
        if aperture:
            require(not region and aperture[1] in diameters,"Unsupported aperture")
            finish()
            radius=diameters[aperture[1]]/2
            continue
        m=re.fullmatch(r"G(01|03)X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D(01|02)\*",line)
        require(m is not None,"Unsupported pour command")
        x,y,i,j=(int(v or 0)/2540 for v in m.groups()[1:5])
        if m[6]=="02":
            require(m[1]=="01" and not (points and region),"Unexpected region break")
            finish()
        else:
            require(points,"Missing start")
        if m[1]=="03":
            require(not region and points and (i or j),"Unsupported arc")
            cx,cy=points[-1][0]+i,points[-1][1]+j
            r=hypot(i,j)
            require(abs(hypot(x-cx,y-cy)-r)<0.01,"Bad radius")
            start=atan2(-j,-i)
            sweep=(atan2(y-cy,x-cx)-start)%(2*pi) or 2*pi
            count=ceil(sweep*48)
            for k in range(1,count):
                a=start+sweep*k/count
                points.append((cx+r*cos(a),cy+r*sin(a)))
        points.append((x,y))
    finish()
    require(outline is not None and strokes,"Missing copper outlines")
    return union_all([outline,*strokes])
