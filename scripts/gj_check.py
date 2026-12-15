import json, sys, collections
d = json.load(open(sys.argv[1]))
print("type:", d.get("type"), "| crs:", d.get("crs"), "| keys:", list(d.keys()))
fs = d["features"]; print("features:", len(fs))
gt = collections.Counter(f["geometry"]["type"] if f["geometry"] else None for f in fs); print("geom types:", dict(gt))
props = collections.Counter(); 
for f in fs: props.update(f["properties"].keys())
print("n fields:", len(props)); print(list(props.items())[:40])
empty=0
def first_coord(g):
    c = g["coordinates"]
    while c and isinstance(c[0], list): c = c[0]
    return c
xs=[];ys=[]
for f in fs:
    if f["geometry"]:
        c=first_coord(f["geometry"])
        if len(c)>=2: xs.append(c[0]); ys.append(c[1])
        else: empty+=1
print("empty geoms:", empty); print("lon range:", min(xs), max(xs), "| lat range:", min(ys), max(ys))
p0 = fs[0]["properties"]; print("\nsample props:", {k:p0[k] for k in list(p0)[:30]})
def num(v):
    try: return float(v)
    except: return None
for k in ("ACRES","LNDVALUEBASE","TOTVALUEBASE","SALEPRICE","HEIGHT","BLDGAREA"):
    vals=[num(f["properties"].get(k)) for f in fs if k in f["properties"]]
    v=[x for x in vals if x is not None]
    if v: print(k, "n=",len(v), "min",min(v),"max",max(v),"sum",round(sum(v),1), "zeros",sum(1 for x in v if x==0))
for k in ("CLASSDSCRP","PRPRTYDSCRP","PCLASSDSCRP"):
    if k in props:
        print("\n",k, collections.Counter(f["properties"].get(k) for f in fs).most_common(10))
print("\nacres total:", round(sum(num(f["properties"].get("ACRES")) or 0 for f in fs),1))
print("dup PARCELID:", len(fs)-len({f["properties"].get("PARCELID") for f in fs}))
top = sorted(fs, key=lambda f: -(num(f["properties"].get("ACRES")) or 0))[:8]
for f in top: p=f["properties"]; print(p.get("PARCELID"), p.get("SITEADDRESS"), p.get("ACRES"), p.get("LNDVALUEBASE"), p.get("PRPRTYDSCRP"))
for f in fs:
    if "JOHN" in str(f["properties"].get("SITEADDRESS","")).upper() and "910" in str(f["properties"].get("SITEADDRESS","")):
        print("\n910 John:", {k:f["properties"].get(k) for k in ("PARCELID","SITEADDRESS","ACRES","SALEPRICE","SALEDATE","LNDVALUEBASE","TOTVALUEBASE")})
