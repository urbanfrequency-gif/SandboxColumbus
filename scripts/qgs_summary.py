import sys, xml.etree.ElementTree as ET
t = ET.parse(sys.argv[1]); r = t.getroot()
print("QGIS version:", r.get("version"), "| title:", (r.findtext("title") or ""))
crs = r.find("projectCrs/spatialrefsys")
if crs is not None: print("Project CRS:", crs.findtext("authid"), crs.findtext("description"))
ext = r.find("mapcanvas/extent")
if ext is not None: print("Canvas extent:", {c.tag: c.text for c in ext})
print("\nLAYER TREE:")
def walk(n, d=0):
    for c in n:
        if c.tag=="layer-tree-group":
            print("  "*d+"[group]", c.get("name"), "checked="+str(c.get("checked"))); walk(c,d+1)
        elif c.tag=="layer-tree-layer":
            print("  "*d+"-", c.get("name"), "| visible="+str(c.get("checked")), "| id="+c.get("id","")[:40])
walk(r.find("layer-tree-group"))
print("\nLAYER DETAILS:")
for ml in r.iter("maplayer"):
    nm = ml.findtext("layername"); ty = ml.get("type"); geom = ml.get("geometry")
    src = (ml.findtext("datasource") or "")
    print(f"\n* {nm} | type={ty} geom={geom}")
    print("  source:", src[:200])
    pr = ml.findtext("provider"); print("  provider:", pr)
    lc = ml.find("srs/spatialrefsys/authid"); print("  crs:", lc.text if lc is not None else None)
    rend = ml.find("renderer-v2")
    if rend is not None:
        print("  renderer:", rend.get("type"), "attr:", rend.get("attr"))
        for s in rend.iter("symbol"):
            props = {p.get("k"):p.get("v") for p in s.iter("Option") if p.get("name") in ("color","outline_color","outline_width","line_width")}
            print("   symbol:", s.get("name"), s.get("type"), props); break
    fields = [f.get("name") for f in ml.findall("fieldConfiguration/field")]
    if fields: print("  fields:", len(fields), fields[:60])
    flt = ml.find("subsetString")
    if flt is not None and flt.text: print("  filter:", flt.text[:150])
    ext3d = ml.find("elevation")
    if ext3d is not None: print("  elevation props:", {k:v for k,v in ext3d.attrib.items()})
    r3 = ml.find("renderer3D")
    if r3 is not None: print("  3D renderer:", r3.get("type"))
