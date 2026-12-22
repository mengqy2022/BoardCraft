"""Optional DC sheet approximation between GND via lands on the bottom layer."""
from math import isfinite

from shapely import Point
from shapely.ops import nearest_points

from contest_pins import records, require
from electrical_math import stack
from pulse_geometry import add_ground_pours


def solve(region, contacts, pairs, pitch, sheet_mohm, offset=(0.5,0.5)):
    """Uniform square mesh, one sheet resistance per link, equal current at each contact node."""
    import numpy as np
    import shapely
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    from scipy.sparse.linalg import splu

    require(isfinite(pitch) and pitch>0 and isfinite(sheet_mohm) and sheet_mohm>0, "Bad mesh")
    x0,y0,x1,y1=region.bounds
    from math import ceil
    require(ceil((x1-x0)/pitch)*ceil((y1-y0)/pitch)<=260000,"Mesh too large")
    require(len(offset)==2 and all(0<=v<1 for v in offset),"Bad mesh offset")
    x=np.arange(x0+pitch*offset[0],x1,pitch)
    y=np.arange(y0+pitch*offset[1],y1,pitch)
    xx,yy=np.meshgrid(x,y)
    shapely.prepare(region)
    inside=shapely.contains_xy(region,xx,yy)
    pts=np.column_stack([xx[inside],yy[inside]])
    require(len(pts)>1,"Empty plane")
    ids=np.full(xx.shape,-1,dtype=int)
    ids[inside]=np.arange(len(pts))
    start=np.r_[ids[1:,:].ravel(),ids[:,1:].ravel()]
    end=np.r_[ids[:-1,:].ravel(),ids[:,:-1].ravel()]
    ok=(start>=0)&(end>=0)
    start,end=start[ok],end[ok]
    # Two endpoints on copper are insufficient when a slot is narrower than a cell.
    spans=shapely.linestrings(np.stack((pts[start],pts[end]),axis=1))
    keep=shapely.covers(region,spans)
    start,end=start[keep],end[keep]
    matrix=sparse.coo_matrix((np.ones(len(start)),(start,end)),shape=(len(pts),)*2).tocsr()
    matrix=matrix+matrix.T
    _,groups=connected_components(matrix,directed=False)
    indices={}
    for name,(cx,cy,r) in contacts.items():
        indices[name]=np.flatnonzero((pts[:,0]-cx)**2+(pts[:,1]-cy)**2<=r**2)
    # Ground one node per connected island. Never drive current between islands.
    active=np.ones(len(pts),dtype=bool)
    active[np.unique(groups,return_index=True)[1]]=False
    if not active.any():
        return {pair:None for pair in pairs}
    lap=sparse.diags(np.asarray(matrix.sum(axis=1)).ravel())-matrix
    system=lap[active,:][:,active].tocsc()
    lu=splu(system,permc_spec="MMD_AT_PLUS_A")
    values={}
    for left,right in sorted(set(pairs)):
        a,b=indices[left],indices[right]
        if not a.size or not b.size or np.intersect1d(a,b).size or np.unique(groups[np.r_[a,b]]).size!=1:
            values[left,right]=None
            continue
        drive=np.zeros(len(pts))
        for contact,sign in ((left,1),(right,-1)):
            drive[indices[contact]]=sign/len(indices[contact])
        rhs=drive[active]
        v=lu.solve(rhs)
        require(np.max(np.abs(system@v-rhs))<1e-7,"Unresolved residual")
        values[left,right]=round(float(np.sum(rhs*v))*sheet_mohm,4)
    return values


def neck(region,left,right,high=2.0):
    """Screen for a localized constriction in the supplied geometry.

    Estimate the largest disk that can pass between contact centers. Avoid
    inferring a location if an endpoint, a long gap or several cuts dominate.
    """
    ends=[Point(*c[:2]) for c in (left,right)]
    if not all(region.contains(p) for p in ends):
        return None
    def islands(radius):
        shape=region.buffer(-radius,quad_segs=16)
        pieces=list(getattr(shape,"geoms",[shape]))
        return [next((i for i,g in enumerate(pieces) if g.covers(p)),None) for p in ends],pieces

    low=0
    ids,_=islands(high)
    if None in ids or ids[0]==ids[1]:
        return None
    for _ in range(13):
        r=(low+high)/2
        ids,_=islands(r)
        if None in ids:
            return None
        if ids[0]==ids[1]:
            low=r
        else:
            high=r
    ids,parts=islands(high+0.005)
    if None in ids or ids[0]==ids[1]:
        return None
    a,b=nearest_points(parts[ids[0]],parts[ids[1]])
    mid=Point((a.x+b.x)/2,(a.y+b.y)/2)
    if (not region.contains(mid) or a.distance(b)>8
            or abs(region.boundary.distance(mid)-low)>0.05):
        return None
    return dict(width_mil=round(low+high,2),xy_mil=[round(mid.x,1),round(mid.y,1)])


def estimate(board, report, assumptions, pads, raw, pitches=(6,4), shifted=False):
    from ground_gerber import bottom
    contacts,pairs={},{}
    vias=records(board,"VIA")
    planes={}
    for pin,path in report["paths"].items():
        if not path["ground_pair"]:
            continue
        left,right=path["ground_pair"][0]
        require(left[1]==right[1] and left[1].startswith("fill:2."),"Wrong reference layer")
        for key in (left[0],right[0]):
            via=vias[key.removeprefix("via:")]
            require(via["netName"]==report["ground"] and via["viaType"]=="NORMAL","Wrong via")
            contacts[key]=(via["centerX"],via["centerY"],via["viaDiameter"]/2)
        planes[pin]=left[1]
        pairs[pin]=(left[0],right[0])
    if not pairs:
        return {}
    require(len(set(planes.values()))==1,"Separate return domains")
    fills={}
    add_ground_pours(board,fills,report["ground"])
    core=fills[next(iter(planes.values()))][2]
    region=bottom(raw)
    require(region.geom_type=="Polygon" and core.difference(region).area/core.area<0.001
            and region.area/core.area<1.15,"Gerber and saved pour differ")
    sheet=assumptions["rho_ohm_m"]*1e9/stack(board)["copper_um"][1]
    values=[solve(region,contacts,pairs.values(),pitch,sheet) for pitch in pitches]
    extra=solve(region,contacts,pairs.values(),pitches[-1],sheet,(0,0)) if shifted else {}
    rows={}
    for pin,pair in pairs.items():
        a,b=[v[pair] for v in values]
        delta=round(abs(a-b)/b*100,2) if a and b else None
        rows[pin]=dict(mohm=[a,b],difference_pct=delta,
                       stable=delta is not None and delta<=10)
        if shifted:
            c=extra[pair]
            spread=round((max(a,b,c)-min(a,b,c))/b*100,2) if a and b and c else None
            rows[pin].update(shifted_mohm=c,spread_pct=spread,
                             stable=spread is not None and spread<=10)
        if mark:=neck(core,contacts[pair[0]],contacts[pair[1]]):
            printed=neck(region,contacts[pair[0]],contacts[pair[1]],high=6)
            if printed and Point(*printed["xy_mil"]).distance(Point(*mark["xy_mil"]))<4:
                mark["gerber_width_mil"]=printed["width_mil"]
            point=Point(*mark["xy_mil"])
            nearby=sorted((g.distance(point),p) for p,(n,l,g) in pads.items()
                          if l in (2,12) and n!=report["ground"] and g.distance(point)<100)
            mark["nearby_pads"]=sorted(p for _,p in nearby[:2])
            rows[pin]["neck"]=mark
    return dict(pitches_mil=list(pitches),sheet_mohm=round(sheet,6),paths=rows)
