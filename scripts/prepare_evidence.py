"""Reproducible evidence graphics from original student sources; Python stdlib only.
Resources are read only. No simulation is rerun and no native CAD is resaved.
"""
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree
import csv, hashlib, html, json, math, re, shutil
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "Resources" / "google drive export"
OUT = ROOT / "assets" / "evidence"
DL = OUT / "downloads"
AUDIT = ROOT / "review" / "evidence-audit.json"
COLORS = ["#176d87", "#b6482d", "#7253a0"]

def esc(x): return html.escape(str(x), quote=True)
def start(title, desc, height=740):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{esc(title)}</title><desc id="desc">{esc(desc)}</desc>',
        '<style>text{font-family:Arial,Helvetica,sans-serif;fill:#18332f}.title{font-size:30px;font-weight:700}.sub{font-size:18px;fill:#4d625f}.label{font-size:18px}.small{font-size:16px;fill:#4d625f}.axis{font-size:18px;fill:#4d625f}</style>',
        f'<rect width="1200" height="{height}" fill="#f7f8f5"/>']
def txt(parts,x,y,value,cls="label",extra=""):
    parts.append(f'<text x="{x}" y="{y}" class="{cls}" {extra}>{esc(value)}</text>')
def save(parts,name):
    value="\n".join(parts+["</svg>"])+"\n"
    ElementTree.fromstring(value)
    (OUT/name).write_text(value,encoding="utf-8")
def source(path):
    return {"path":path.relative_to(ROOT).as_posix(),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"bytes":path.stat().st_size}
def scope(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        rows=csv.reader(f); labels=next(rows); units=next(rows)
        channels=[[] for _ in labels[1:]]; invalid=[0]*len(channels); count=0; extra=None
        for row in rows:
            if row and row[0].strip()=="x-axis":
                extra={"headers":row,"units":next(rows),"use":"Excluded from time-domain plot; preserved in original CSV download."}
                break
            count+=1
            try:
                t=float(row[0])
                if not math.isfinite(t): raise ValueError()
            except (ValueError,IndexError):
                invalid=[n+1 for n in invalid]; continue
            for i,ch in enumerate(channels):
                try:
                    v=float(row[i+1])
                    if not math.isfinite(v): raise ValueError()
                    ch.append((t,v))
                except (ValueError,IndexError): invalid[i]+=1
    if units[0].lower()!="second" or any(u.lower()!="volt" for u in units[1:]): raise ValueError("Unexpected units")
    for ch in channels:
        if not ch or any(ch[i][0]<ch[i-1][0] for i in range(1,len(ch))): raise ValueError("Missing or unordered data")
    return labels,units,channels,invalid,count,extra
def envelope(points,limit=1800):
    if len(points)<=limit: return points
    step=math.ceil(len(points)/(limit//2)); result=[points[0]]
    for first in range(0,len(points),step):
        group=points[first:first+step]
        ids=sorted({min(range(len(group)),key=lambda i:group[i][1]),max(range(len(group)),key=lambda i:group[i][1])})
        result.extend(group[i] for i in ids)
    return result+[points[-1]]
def panel(parts,points,y,label,color):
    x,w,h=92,1018,100
    xmin,xmax=points[0][0],points[-1][0]; vlo,vhi=min(v for _,v in points),max(v for _,v in points)
    margin=max((vhi-vlo)*.09,.01); ymin,ymax=vlo-margin,vhi+margin
    xr=xmax-xmin or 1; yr=ymax-ymin or 1
    txt(parts,x,y-15,label)
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="#c9d6d0"/>')
    for i in range(5):
        yy=y+h*i/4; xx=x+w*i/4
        parts.append(f'<path d="M{x} {yy}H{x+w}" stroke="#dfe7e2"/>')
        txt(parts,x-13,yy+5,f"{ymax-yr*i/4:.3g}","axis",'text-anchor="end"')
        txt(parts,xx,y+h+23,f"{(xmin+xr*i/4)*1000:.4g}","axis",'text-anchor="middle"')
    shown=envelope(points)
    coords=" ".join(f"{x+(t-xmin)/xr*w:.2f},{y+h-(v-ymin)/yr*h:.2f}" for t,v in shown)
    parts.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="1.4" stroke-linejoin="round"/>')
    txt(parts,x+w+12,y+14,"V","axis"); txt(parts,x+w,y+h+43,"Time (ms)","axis",'text-anchor="end"')
    return {"validSamples":len(points),"timeRangeSeconds":[xmin,xmax],"voltageRangeVolts":[vlo,vhi],"displayPoints":len(shown)}
def scope_asset(key,title,files,name,downloads,multi=False):
    subtitle=("Receiver response to the laboratory test laser." if key=="m2" else "Raw voltage traces from the transmitter LED measurement circuit.")
    parts=start(title,subtitle,680); txt(parts,54,55,title,"title");txt(parts,54,88,subtitle,"sub")
    records=[]; datasets=[]
    for path,download in zip(files,downloads):
        labels,units,channels,missing,count,extra=scope(path)
        shutil.copyfile(path,DL/download)
        r={**source(path),"headers":labels,"units":units,"dataRows":count,"missingOrInvalidSamples":missing,"download":"assets/evidence/downloads/"+download,"channels":[]}
        r["additionalExportBlock"] = extra
        records.append(r)
        selected=enumerate(channels) if multi else [(0,channels[0])]
        for i,ch in selected:
            channel="CH"+labels[i+1] if labels[i+1].isdigit() else labels[i+1]
            datasets.append((r,i,ch,path.name+" / "+channel))
    for i,(r,j,ch,label) in enumerate(datasets):
        display=ch
        window_note="Full saved time range"
        if key=="m2":
            selected_window=[point for point in ch if 0 <= point[0] <= 0.005]
            if len(selected_window) < 2: raise ValueError("Receiver capture lacks expected 0-5 ms display window")
            display=selected_window
            window_note="0 to 5 ms on the original time axis; no smoothing"
        result=panel(parts,display,130+i*165,label,COLORS[i%3])
        result["label"]=r["headers"][j+1]
        result["sourceValidSamples"]=len(ch)
        result["displayWindow"]=window_note
        r["channels"].append(result)
    txt(parts,54,635,"0-5 ms window; independent voltage scales; no smoothing, calibration, or gain ratio." if key=="m2" else "Full saved time range; independent voltage scales; no calibration or fitted model.","small")
    txt(parts,54,660,"Display reduction retains ordered bucket minima/maxima. Downloadable original CSVs preserve every recorded sample.","small")
    save(parts,name)
    return {"artifact":key,"asset":"assets/evidence/"+name,"sources":records,
        "method":"Standard-library CSV parsing; original time/voltage units retained. Receiver plots show the labeled 0-5 ms window; LED plots show the full saved time range. SVG-only display reduction preserves original endpoints and ordered min/max sample pairs in each bucket. No smoothing or recalibration. Receiver exports also contain a second Hertz/Volt F1 block; it is excluded from the time-domain plot and retained in the original download.",
        "limitations":["Headers do not identify probe nodes, stimulus, coupling, calibration, or test setup.",
            "F1 is an exported instrument trace with no supplied formula. No current, LED I-V curve, or fitted diode parameters are inferred." if multi else "These are separate acquisitions. An input/output gain ratio is not established.",
            "Raw captures do not independently verify the complete laboratory result or individual authorship."]}
def model():
    path=SRC/"Lab 3 Milestone 1"/"netlist.cir";lines=path.read_text(encoding="utf-8-sig").splitlines()
    components={s.split()[0]:s.split() for s in lines if s and not s.startswith(("*",".")) and s.split()[0][0].upper() in "RCDX"}
    expected={"C10":["in","_net3"],"R12":["_net3","_net1"],"R11":["_net1","s1_out"],"C11":["_net1","s1_out"],"R16":["s1_out","_net5"],"R17":["_net5","notch_out"],"R18":["0","_net6"],"C15":["_net5","0"],"C16":["s1_out","_net6"],"C17":["_net6","notch_out"],"C12":["notch_out","_net4"],"R13":["_net4","_net2"],"R14":["_net2","out"],"C13":["_net2","out"]}
    for key,nodes in expected.items():
        if components[key][1:3]!=nodes: raise ValueError("Topology changed for "+key)
    if components["XX3"][1:7]!=["0","_net1","vp","vn","s1_out","MCP6001"] or components["XX4"][1:7]!=["0","_net2","vp","vn","out","MCP6001"]: raise ValueError("Op-amp topology changed")
    values={key:components[key][3] for key in expected}
    review=["* Receiver model review copy derived from original student source.","* Original component values retained; environment-specific paths removed.","* External dependencies are NOT bundled. Supply compatible licensed include/model files.","* This copy has not been rerun; no executable-simulation verification is claimed."]
    for line in lines[1:]:
        if line.upper().startswith(".INCLUDE"):
            dependency="ngspice_mathfunc.inc" if "mathfunc" in line else "MCP6001.lib"
            review.append('.INCLUDE "'+dependency+'"')
        else: review.append(line)
    (DL/"receiver-model.cir").write_text("\n".join(review)+"\n",encoding="utf-8")
    parts=start("Receiver model topology","Source-derived two-stage active receiver and twin-T network. Circuit connections and values are extracted from the original netlist; no simulation rerun.",720)
    txt(parts,54,55,"Receiver model topology","title");txt(parts,54,90,"Connections and component values extracted from the original Qucs/ngspice netlist","sub")
    blocks=[("Active stage 1","XX3 / MCP6001",[f"Input: C10 {values['C10']} + R12 {values['R12']}",f"Feedback: R11 {values['R11']}",f"Parallel feedback: C11 {values['C11']}","Output node: s1_out"]),
        ("Twin-T network","s1_out to notch_out",[f"R16 / R17: {values['R16']} / {values['R17']}",f"R18: {values['R18']}",f"C15: {values['C15']}",f"C16 / C17: {values['C16']} / {values['C17']}"]),
        ("Active stage 2","XX4 / MCP6001",[f"Input: C12 {values['C12']} + R13 {values['R13']}",f"Feedback: R14 {values['R14']}",f"Parallel feedback: C13 {values['C13']}","Output node: out"])]
    for i,(title,sub,rows) in enumerate(blocks):
        x=60+i*375
        parts.append(f'<rect x="{x}" y="160" width="330" height="260" rx="10" fill="#fff" stroke="#bed0c6" stroke-width="2"/>')
        txt(parts,x+22,200,title,"title",'style="font-size:23px"');txt(parts,x+22,232,sub,"sub")
        for j,row in enumerate(rows):txt(parts,x+22,278+j*32,row)
    parts.append('<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0L8,4L0,8Z" fill="#176d87"/></marker></defs>')
    for a,b in [(390,430),(765,805)]:parts.append(f'<path d="M{a} 290H{b}" stroke="#176d87" stroke-width="3" marker-end="url(#arrow)"/>')
    txt(parts,60,480,"Model details","title",'style="font-size:23px"')
    txt(parts,60,520,"Source terms include 100 Hz, 2 kHz, and 20 kHz. The netlist requests a 5 ms transient analysis.")
    txt(parts,60,554,"Values retain SPICE notation: K = kilo, MEG = mega, N = nano, P = pico.")
    txt(parts,60,608,"Two amplifiers are modeled individually using the MCP6001/2/4 macromodel family; the PCB uses an MCP6002.","small")
    txt(parts,60,636,"Topology view omits bias/supply circuitry. It is an extracted explanation, not a full schematic or new simulation result.","small")
    txt(parts,60,664,"The topology view records model structure and values; laboratory measurements are separate evidence.","small")
    save(parts,"receiver-model.svg")
    return {"artifact":"m1","asset":"assets/evidence/receiver-model.svg","sources":[source(path)],"download":"assets/evidence/downloads/receiver-model.cir",
        "observedFacts":{"opAmpInstances":[components["XX3"],components["XX4"]],"selectedValuesSpiceNotation":values,"transientCommand":next(s for s in lines if s.strip().startswith("tran "))},
        "method":"Validate original node connections and draw a simplified topology with original component values. A separately named review netlist replaces environment-specific include paths with neutral dependency names.",
        "limitations":["No simulation rerun or measured gain verified.","Vendor model header covers the MCP6001/2/4 family; model pin assignments and implementation still need checking.","Microchip-family model header inspected; vendor libraries excluded from the exported portfolio.","Diagram omits bias/supply network."]}
def sexpr(content):
    stack=[];root=None
    for token in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',content):
        if token=="(":
            node=[]
            if stack:stack[-1].append(node)
            stack.append(node)
        elif token==")":
            node=stack.pop()
            if not stack:root=node
        else:stack[-1].append(json.loads(token) if token.startswith('"') else token)
    if stack or not root:raise ValueError("Unbalanced CAD")
    return root
def children(node,key):return [v for v in node[1:] if isinstance(v,list) and v and v[0]==key]
def child(node,key,default=None):
    found=children(node,key);return found[0] if found else default
def pair(node,key):
    value=child(node,key);return float(value[1]),float(value[2])
def pcb():
    path=SRC/"Lab 3 Milestone 3"/"receiver_pcb"/"receiver_pcb.kicad_pcb"
    tree=sexpr(path.read_text(encoding="utf-8-sig"));fps=children(tree,"footprint");segments=children(tree,"segment")
    edges=[v for v in children(tree,"gr_line") if child(v,"layer",[None,""])[1]=="Edge.Cuts"]
    for rect in children(tree,"gr_rect"):
        if child(rect,"layer",[None,""])[1]!="Edge.Cuts": continue
        a,b=pair(rect,"start"),pair(rect,"end")
        corners=[a,(b[0],a[1]),b,(a[0],b[1]),a]
        edges.extend(["gr_line",["start",str(p[0]),str(p[1])],["end",str(q[0]),str(q[1])],["layer","Edge.Cuts"]] for p,q in zip(corners,corners[1:]))
    if not edges:raise ValueError("Board outline requires unsupported geometry")
    ends=[p for e in edges for p in [pair(e,"start"),pair(e,"end")]]
    xmin,xmax=min(p[0] for p in ends),max(p[0] for p in ends);ymin,ymax=min(p[1] for p in ends),max(p[1] for p in ends)
    bw,bh=xmax-xmin,ymax-ymin;remaining=[(pair(e,"start"),pair(e,"end")) for e in edges]
    first,end=remaining.pop(0);polygon=[first,end]
    while remaining:
        found=False
        for i,(a,b) in enumerate(remaining):
            if math.dist(end,a)<.001 or math.dist(end,b)<.001:
                end=b if math.dist(end,a)<.001 else a;polygon.append(end);remaining.pop(i);found=True;break
        if not found:raise ValueError("Unchained board outline")
    if math.dist(polygon[0],polygon[-1])>.001:raise ValueError("Open board outline")
    parts=start("Receiver PCB layout","Source-derived top-view rendering of original KiCad board outline, front/back copper segments, pads, holes, and footprint silkscreen. Fabrication design only.")
    txt(parts,54,55,"Receiver PCB layout","title");txt(parts,54,90,"Source-derived view of the KiCad receiver board layout.","sub")
    scale=min(1035/bw,610/bh);dx=(1200-bw*scale)/2-xmin*scale;dy=150-ymin*scale
    parts.append(f'<g transform="translate({dx} {dy}) scale({scale})">')
    pts=" ".join(f"{x},{y}" for x,y in polygon);parts.append(f'<polygon points="{pts}" fill="#20433d" stroke="#102c26" stroke-width=".35"/>')
    counts=Counter();refs=[];pads=0
    for layer,color in [("B.Cu","#7f9ad0"),("F.Cu","#e3a26b")]:
        for seg in segments:
            if child(seg,"layer",[None,""])[1]!=layer:continue
            a,b=pair(seg,"start"),pair(seg,"end");width=float(child(seg,"width")[1])
            parts.append(f'<path d="M{a[0]} {a[1]}L{b[0]} {b[1]}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" opacity=".9"/>');counts[layer]+=1
    for fp in fps:
        at=child(fp,"at");x,y=float(at[1]),float(at[2]);angle=float(at[3]) if len(at)>3 else 0
        props={p[1]:p[2] for p in children(fp,"property")};ref=props.get("Reference","")
        if re.fullmatch(r"[A-Za-z]{1,4}\d+",ref):refs.append({"reference":ref,"value":props.get("Value",""),"xMm":x,"yMm":y,"rotationDegrees":angle})
        parts.append(f'<g transform="translate({x} {y}) rotate({-angle})">')
        for line in children(fp,"fp_line"):
            if child(line,"layer",[None,""])[1] not in ["F.SilkS","B.SilkS"]:continue
            a,b=pair(line,"start"),pair(line,"end")
            parts.append(f'<path d="M{a[0]} {a[1]}L{b[0]} {b[1]}" stroke="#e8eee3" stroke-width=".13" fill="none"/>')
        for circle in children(fp,"fp_circle"):
            if child(circle,"layer",[None,""])[1] not in ["F.SilkS","B.SilkS"]:continue
            a,b=pair(circle,"center"),pair(circle,"end");parts.append(f'<circle cx="{a[0]}" cy="{a[1]}" r="{math.dist(a,b)}" stroke="#e8eee3" stroke-width=".13" fill="none"/>')
        for pad in children(fp,"pad"):
            px,py=pair(pad,"at");w,h=pair(pad,"size");shape=pad[3]
            if shape=="circle":parts.append(f'<circle cx="{px}" cy="{py}" r="{w/2}" fill="#e8c879"/>')
            else:
                radius=min(w,h)/2 if shape=="oval" else (min(w,h)*.2 if shape=="roundrect" else 0)
                parts.append(f'<rect x="{px-w/2}" y="{py-h/2}" width="{w}" height="{h}" rx="{radius}" fill="#e8c879"/>')
            drill=child(pad,"drill")
            if drill and len(drill)>1 and re.fullmatch(r"\d*\.?\d+",drill[1]):parts.append(f'<circle cx="{px}" cy="{py}" r="{float(drill[1])/2}" fill="#142b27"/>')
            pads+=1
        parts.append("</g>")
        if re.fullmatch(r"[A-Za-z]{1,4}\d+",ref):txt(parts,round(x,3),round(y-2.4,3),ref,"",'style="font-size:1.05px;fill:#fff;font-weight:700" text-anchor="middle"')
    parts.append("</g>")
    txt(parts,54,650,f"Board outline: {bw:.2f} x {bh:.2f} mm. {len(fps)} footprints; {pads} pads.")
    txt(parts,54,680,"Orange: front copper. Blue: back copper. Gold: pads. Pale lines: footprint silkscreen.","small")
    txt(parts,54,707,"Simplified view omits copper fills, vias, arcs, 3D bodies, and free text; native files define manufacturing geometry.","small")
    save(parts,"receiver-pcb.svg")
    return {"artifact":"m3","asset":"assets/evidence/receiver-pcb.svg","sources":[source(path)],
        "observedFacts":{"formatVersion":child(tree,"version")[1],"generatorVersion":child(tree,"generator_version")[1],"outlineMm":{"width":bw,"height":bh},"footprints":len(fps),"pads":pads,"straightCopperSegmentsByLayer":dict(counts),"components":refs},
        "method":"Read KiCad S-expressions without opening/resaving native CAD. Use original rectangular/straight Edge.Cuts geometry; render original straight copper segments, footprint placements, pads/drills, and straight/circular footprint silkscreen. Free text and personal metadata are omitted.",
        "limitations":["KiCad 10 native source was not opened or migrated using installed KiCad 9.","Simplified geometry omits copper pours, vias, arcs, 3D bodies, and free text; pad rotation details are simplified.","No DRC, fabrication acceptance, assembled PCB photograph, or physical PCB test verified.","Native CAD retained internally pending metadata/sharing review; no raw CAD download is published."]}
def main():
    OUT.mkdir(parents=True,exist_ok=True);DL.mkdir(parents=True,exist_ok=True);AUDIT.parent.mkdir(parents=True,exist_ok=True)
    records={"m1":model(),"m2":scope_asset("m2","Receiver breadboard oscilloscope captures",[SRC/"Lab 3 Milestone 2"/f"scope_{n}.csv" for n in [17,20,21]],"receiver-breadboard.svg",[f"receiver-capture-{n}.csv" for n in [17,20,21]]),
        "m3":pcb(),"lab4":scope_asset("lab4","LED laboratory oscilloscope traces",[SRC/"Lab 4"/"scope_0.csv"],"led-characterization.svg",["led-capture.csv"],True)}
    public=[r["asset"] for r in records.values()]
    public += ["assets/evidence/downloads/receiver-model.cir"]+[f"assets/evidence/downloads/receiver-capture-{n}.csv" for n in [17,20,21]]+["assets/evidence/downloads/led-capture.csv"]
    report={"schemaVersion":1,"generatedAt":"2026-11-10","dateBasis":"Client-provided local draft date; source creation dates are not inferred.","publicFiles":public,"artifacts":records,
        "excluded":["AI-generated Lab4 reports, PDFs, DOCX, and Code_Generated_Image plots","Vendor libraries with unverified redistribution rights","Course slides, absolute source paths, free CAD text, and personal metadata"],
        "validation":{"svgXmlParsed":True,"sourceHashesRecorded":True,"csvUnitsValidated":True,"csvTimeOrderValidated":True,"nativePcbNotResaved":True,"simulationRerun":False,"physicalPcbTest":False}}
    AUDIT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"publicFiles":public,"pcbFootprints":records["m3"]["observedFacts"]["footprints"],"status":"generated"}))
if __name__=="__main__":main()
