"""Splits building footprints into sections at their real roof heights, using USGS 3DEP LiDAR tiles (EPSG:6549-type Ohio South feet, same grid as the county data).
Usage: python3 scripts/lidar_buildings.py <folder of .laz tiles> <output geojson>
Only buildings fully inside the tiles are changed. Output is in feet; heights are above the ground beside each building."""
import sys,glob,json,numpy as np,laspy,shapely
from shapely.geometry import shape,mapping,box
from shapely.ops import unary_union
from scipy import ndimage as nd
from rasterio import features,transform as rt
CELL,STEP,MINSEC=2,8,400   # grid ft, height jump that starts a new section ft, smallest section sf
def sections(g,x,y,z,ground):
    b=g.buffer(4).bounds; w,h=int((b[2]-b[0])/CELL)+1,int((b[3]-b[1])/CELL)+1; T=rt.from_origin(b[0],b[1]+h*CELL,CELL,CELL)
    c=((x-b[0])/CELL).astype(int); r=((b[1]+h*CELL-y)/CELL).astype(int); ok=(c>=0)&(c<w)&(r>=0)&(r<h)
    top=np.full((h,w),-1e9); np.maximum.at(top,(r[ok],c[ok]),z[ok]); mask=features.rasterize([g],(h,w),transform=T).astype(bool)
    have=top>-1e8
    if (have&mask).sum()<.4*mask.sum(): return None
    top=top[tuple(nd.distance_transform_edt(~(have&mask),return_distances=False,return_indices=True))]
    top=nd.median_filter(top,size=7)
    lab=np.zeros((h,w),int); n=0
    # flood regions whose neighbouring cells differ by less than STEP/2, starting from flat areas
    flat=mask&(nd.maximum_filter(top,3)-nd.minimum_filter(top,3)<STEP/2); lab,n=nd.label(flat)
    if n==0: lab,n=nd.label(mask)
    size=nd.sum(mask,lab,range(n+1))*CELL*CELL; lab[np.isin(lab,np.where(size<MINSEC)[0])]=0
    # tapering tops (like LeVeque Tower) have no flat roof: cut what's left into 40 ft height bands, ignoring thin walls
    m=n+1
    for lo in range(int(top[mask].min()),int(top[mask].max())+1,40):
        band=nd.binary_opening(mask&(lab==0)&(top>=lo)&(top<lo+40),np.ones((4,4))); L,k=nd.label(band)
        for q in range(1,k+1):
            if (L==q).sum()*CELL*CELL>=MINSEC/2: lab[L==q]=m; m+=1
    if not lab.any(): lab=mask.astype(int)
    i=nd.distance_transform_edt(lab==0,return_distances=False,return_indices=True); lab=np.where(mask,lab[tuple(i)],0)
    ids=[k for k in np.unique(lab) if k]; hh={k:float(np.median(top[lab==k]))-ground for k in ids}
    # merge touching sections of nearly the same height
    ch=True
    while ch and len(ids)>1:
        ch=False
        for k in sorted(ids,key=lambda k:(lab==k).sum()):
            ring=nd.binary_dilation(lab==k)&(lab!=k)&(lab>0); near=[q for q in np.unique(lab[ring])]
            if not near: continue
            q=min(near,key=lambda q:abs(hh[q]-hh[k]))
            if abs(hh[q]-hh[k])<STEP or (lab==k).sum()*CELL*CELL<MINSEC/2:
                lab[lab==k]=q; ids.remove(k); hh[q]=float(np.median(top[lab==q]))-ground; ch=True; break
    ps=[(shape(s),int(v)) for s,v in features.shapes(lab.astype('int32'),mask=lab>0,transform=T)]
    geo=shapely.coverage_simplify([p for p,_ in ps],5) if len(ps)>1 else [ps[0][0]]
    if len(ps)==1: return [(g,hh[ps[0][1]])]
    out=[]; rest=g
    for p,v in sorted(zip(geo,[v for _,v in ps]),key=lambda t:-t[0].area):
        q=p.intersection(g)
        if q.area>40: out.append((q,hh[v])); rest=rest.difference(q)
    for q in getattr(rest,'geoms',[rest]):   # slim leftovers along the outline join the section they touch most
        if q.area<1: continue
        i=max(range(len(out)),key=lambda i:out[i][0].buffer(.5).intersection(q).area); out[i]=(unary_union([out[i][0].buffer(.05),q]).intersection(g),out[i][1])
    return out
if __name__=='__main__':
    X,Y,Z,GX=[],[],[],[]; tiles=[]
    for f in glob.glob(sys.argv[1]+'/*.laz'):
        l=laspy.read(f); c=np.asarray(l.classification); k=c==1
        X.append(np.asarray(l.x)[k]);Y.append(np.asarray(l.y)[k]);Z.append(np.asarray(l.z)[k]); g=c==2; GX.append(np.c_[l.x[g],l.y[g],l.z[g]])
        a=l.header.mins; e=l.header.maxs; tiles.append(box(a[0]-1,a[1]-1,e[0]+1,e[1]+1))
    X,Y,Z=map(np.concatenate,(X,Y,Z)); G=np.concatenate(GX); area=unary_union(tiles); out=[]
    for f in json.load(open('raw/building_footprints_v1.geojson'))['features']:
        g=shape(f['geometry']).buffer(0); p=f['properties']
        if not g.within(area): continue
        a=g.buffer(30).bounds; n=(G[:,0]>a[0])&(G[:,0]<a[2])&(G[:,1]>a[1])&(G[:,1]<a[3]); ground=float(np.median(G[n,2])) if n.sum()>50 else p['Base_Elev']
        b=g.bounds; k=(X>b[0])&(X<b[2])&(Y>b[1])&(Y<b[3])
        k[np.where(k)[0]]=shapely.contains_xy(g,X[k],Y[k])
        if k.sum()<100: continue
        hi=np.percentile(Z[k],99.9)-ground
        if abs((p['Roof_Height'] or 0)-hi)>30:   # flight and county disagree: probably built or changed since 2022
            print('left on county height:',p['OBJECTID'],g.centroid.wkt[:40],'county',round(p['Roof_Height'] or 0),'lidar',round(hi)); continue
        s=sections(g,X[k],Y[k],Z[k],ground)
        if not s: continue
        s=[(q,max(h,8)) for q,h in s if h>4]
        for q,h in s: out.append({'type':'Feature','properties':{'id':p['OBJECTID'],'h':round(h,1),'county':round(p['Roof_Height'] or 0,1),'n':len(s)},'geometry':mapping(q)})
    json.dump({'type':'FeatureCollection','features':out},open(sys.argv[2],'w'))
    print('buildings',len({f['properties']['id'] for f in out}),'sections',len(out))
