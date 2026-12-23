"""Turns a lot with buildings cut out of it into a simple building site. Feet, EPSG:3735.
1. Small cutouts (up to SMALL sf and SMALL_SHARE of the lot) are filled back in, as if the shed or booth were removed.
2. For bigger cutouts, straight cuts parallel to the lot's longest side drop the part with the building and keep the largest clear part."""
import math
from shapely import affinity
from shapely.geometry import box,Polygon,MultiPolygon
from shapely.ops import unary_union
SMALL,SMALL_SHARE,TOL=1000,.10,60
def polys(g): return [a for a in getattr(g,'geoms',[g]) if a.geom_type=='Polygon' and a.area>1]
def angle(g):
    p=max(polys(g),key=lambda a:a.area).simplify(2); c=list(p.exterior.coords)
    a,b=max(zip(c,c[1:]),key=lambda e:math.dist(*e)); return math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
def clean(g,near):
    """g: open land. near: footprints touching it. Returns (shape, filled sf, dropped sf, big cutouts)."""
    hull=unary_union([p.convex_hull for p in polys(g)]) if len(polys(g))==1 else g.convex_hull
    inside=[q for b in near for q in polys(b.intersection(hull)) if q.area>5]
    groups=polys(unary_union([q.buffer(1,join_style=2) for q in inside])) if inside else []
    # courtyard-type gaps that no footprint explains
    holes=[Polygon(h) for p in polys(g) for h in p.interiors]
    small,big=[],[]
    for q in groups+[h for h in holes if not any(h.intersects(x) for x in groups)]:
        a=q.intersection(hull).area; (small if a<=SMALL and a<=SMALL_SHARE*g.area else big).append(q)
    f=g
    if small:
        f=unary_union([g]+[q.intersection(hull) for q in small]).buffer(.6,join_style=2).buffer(-.6,join_style=2)
        for b in big: f=f.difference(b.buffer(-1,join_style=2))
    if not big: return f,f.area-g.area,0,0
    t=angle(g); o=g.centroid; R=lambda x,a:affinity.rotate(x,a,origin=o)
    r=R(f,-t); bs=[R(b,-t).buffer(-1,join_style=2) for b in big]; best=[0,None]
    def go(w,left,depth):
        k=r.intersection(box(*w)); a=k.area
        if a<=best[0]: return
        hit=[b for b in left if b.intersection(box(*w)).area>TOL]
        if not hit or depth>8: best[:]=[a,k] if not hit else best; return
        b=max(hit,key=lambda x:x.intersection(box(*w)).area).intersection(box(*w)).bounds
        x0,y0,x1,y1=w
        for n in sorted([(x0,y0,b[0],y1),(b[2],y0,x1,y1),(x0,y0,x1,b[1]),(x0,b[3],x1,y1)],key=lambda n:-(max(0,n[2]-n[0])*max(0,n[3]-n[1]))):
            if n[2]-n[0]>5 and n[3]-n[1]>5: go(n,hit,depth+1)
    go(r.bounds,bs,0)
    k=R(best[1],t) if best[1] is not None else Polygon()
    return k,f.area-g.area,f.area-k.area,len(big)
