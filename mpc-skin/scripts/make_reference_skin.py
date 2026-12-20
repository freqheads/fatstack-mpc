#!/usr/bin/env python3
"""Generate the final approved skin, preserving the original artwork outside live widgets."""
import argparse, sys, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
p=argparse.ArgumentParser()
p.add_argument("mockup",type=Path)
p.add_argument("sdk",type=Path)
a=p.parse_args()
sys.path.insert(0,str(a.sdk.resolve()/"tools"))
import gen_ui as u
out=Path(__file__).resolve().parents[2]/"plugins/Fatstack/skins"; out.mkdir(exist_ok=True)
im=Image.open(a.mockup).convert("RGB")
if abs(im.width/im.height-1568/981)>.02: raise ValueError("Expected full final approved mockup including host chrome")
im=im.resize((1568,981),Image.Resampling.LANCZOS)
# Reference coordinates, excluding host chrome.
art=im.crop((0,112,1568,907))
d=ImageDraw.Draw(art)
def rect(box,fill): d.rectangle((box[0],box[1]-112,box[2],box[3]-112),fill=fill)
def xy(x,y,w,h): return f"{round(x*1280/1568)} {round((y-112)*628/795)} {round(w*1280/1568)} {round(h*628/795)}"
# Remove static numeric values and meter lights, keeping frames and captions.
for x in (326,690,1059): rect((x+12,705,x+172,743),(13,8,5))
for x in (48,78,1432,1463): rect((x-1,341,x+19,680),(10,7,5))
rect((191,811,365,846),(13,8,5))
rect((691,788,743,840),(13,8,5))
rect((990,791,1327,839),(13,8,5))
rect((1360,795,1474,832),(13,8,5))
art.resize((1280,628),Image.Resampling.LANCZOS).save(out/"background.png")
# Reuse each original knob's surrounding texture. Reconstruct only moving ring and face pointer.
N=101; S=256
for idx,(cx,cy) in enumerate([(414,542),(783,542),(1152,542)]):
    base=im.crop((cx-156,cy-156,cx+156,cy+156)).resize((S,S),Image.Resampling.LANCZOS)
    face=base.crop((47,47,209,209))
    # Reflect the lower half to remove the baked pointer.
    face.paste(face.crop((0,81,162,162)).transpose(Image.Transpose.FLIP_TOP_BOTTOM),(0,0))
    mask=Image.new("L",(162,162)); ImageDraw.Draw(mask).ellipse((0,0,161,161),fill=255)
    strip=Image.new("RGB",(S,S*N))
    for i in range(N):
        frame=base.copy(); dr=ImageDraw.Draw(frame)
        dr.arc((12,12,244,244),135,405,fill=(35,17,8),width=23)
        for j in range(18):
            start=135+j*15
            dr.arc((12,12,244,244),start,start+12,fill=(255,210,8) if (j+1)/18<=i/100 else (99,49,10),width=20)
        frame.paste(face,(47,47),mask)
        theta=math.radians(135+270*i/100)
        pts=[(128+r*math.cos(theta),128+r*math.sin(theta)) for r in (27,76)]
        glow=Image.new("RGBA",(S,S)); ImageDraw.Draw(glow).line(pts,fill=(255,130,0,220),width=13)
        frame.paste(glow.filter(ImageFilter.GaussianBlur(4)),(0,0),glow.filter(ImageFilter.GaussianBlur(4)))
        ImageDraw.Draw(frame).line(pts,fill=(255,236,115),width=5)
        strip.paste(frame,(0,i*S))
    strip.save(out/f"knob{idx}.png")
# Meter strips, normalized -60..0 dB. No fake illuminated levels.
meter=Image.new("RGB",(20,340*61),(10,7,5))
for i in range(61):
    dr=ImageDraw.Draw(meter)
    for j in range(20):
        y=i*340+323-j*17
        dr.rectangle((1,y,18,y+13),fill=((255,220-j*5,0) if (j+1)*3<=i else (49,25,8)))
meter.save(out/"meter.png")
meter.crop((0,0,20,340)).save(out/"meter_off.png")
meter.crop((0,60*340,20,61*340)).save(out/"meter_on.png")
# Auto gain checkbox and mix strip.
for on in (False,True):
    img=Image.new("RGB",(52,52),(13,8,5)); dr=ImageDraw.Draw(img)
    dr.rounded_rectangle((3,3,48,48),radius=9,outline=(255,210,0),width=4)
    if on: dr.line([(12,26),(22,36),(41,13)],fill=(255,220,0),width=6)
    img.save(out/("auto_on.png" if on else "auto_off.png"))
mix=Image.new("RGB",(330,48*N),(13,8,5))
for i in range(N):
    dr=ImageDraw.Draw(mix); y=i*48; x=15+300*i/100
    dr.rounded_rectangle((10,y+18,320,y+30),radius=6,fill=(65,30,8))
    dr.line((15,y+24,x,y+24),fill=(255,210,0),width=12)
    dr.ellipse((x-13,y+10,x+13,y+36),fill=(160,150,145),outline=(255,210,0),width=2)
mix.save(out/"mix.png")
obj=u.obj; center="horizontallyCentred verticallyCentred"
def entry(name,typ,data,bounds,idx=None,focus="No"):
    return u.entry(name,typ,data,bounds,focus,"Hide" if idx is not None else "Show","Always",remap=[("Data",f"Parameter {idx}")] if idx is not None else [])
def label(name,bounds,idx=None,text=None):
    return entry(name,"Label",u.label_data("Value" if idx is not None else "Text","ffffdf35",24,center,text),bounds,idx)
defs=[]; children=[]
for i,(cx,name) in enumerate([(414,"Fatness"),(783,"Color"),(1152,"Gain")]):
    # Local control component has knob and live readout; original name remains in artwork.
    w=round(312*1280/1568); h=round(312*628/795)
    local=[entry("knob","Knob",u.knob_filmstrip_data(f"knob{i}.png",N),f"0 0 {w} {h}"),
           entry("value","Label",u.label_data("Value","ffffdf35",27,center),f"48 {round((704-386)*628/795)} {w-96} 30")]
    defs.append((name,u.component_definition(u.control_actions("knob overlay"),local,"00000000")))
    children.append(entry(name,name,obj(("version",1),("handleName","Data")),xy(cx-156,386,312,365),i+1,"Yes"))
# Meter widgets use filmstrip with no focus. Host must poll parameter values.
for x,idx in [(48,6),(78,7),(1432,8),(1463,9)]:
    children.append(entry(f"meter{idx}","Meter",obj(("version",3),("direction","Up"),("invert",False),("inactiveImage","meter_off.png"),("peakImage","meter_on.png"),("rmsImage","meter_on.png"),("peakHandle",f"Parameter {idx}"),("rmsHandle",f"Parameter {idx}"),("peakHoldHandle",f"Hold/Parameter {idx}"),("peakHoldSize",2),("peakHoldColour","ffffdf35")),xy(x,341,20,340)))
defs.append(("quality",u.component_definition(u.control_actions("menu overlay"),[entry("value","Label",u.label_data("Value","ffffdf35",24,center),"0 0 142 28")],"00000000")))
children.append(entry("Oversampling","quality",obj(("version",1),("handleName","Data")),xy(191,811,174,35),10,"Yes"))
defs.append(("menu overlay",u.overlay_component("MenuOverlay",u.menu_overlay_data(),"ff100c13")))
children.append(entry("Auto Gain","Button",u.button_data("auto_on.png","auto_off.png",1,1),xy(691,788,52,52),5,"Yes"))
children.append(entry("Mix","Knob",u.knob_filmstrip_data("mix.png",N,"Horizontal"),xy(990,791,337,48),4,"Yes"))
children.append(label("Mix value",xy(1360,795,114,37),4))
defs.append(("knob overlay",u.overlay_component("KnobOverlay",u.knob_overlay_data(False),"ff100c13")))
def tab(name,index,items,rects,bg=""):
    return obj(("version",1),("tabName",name),("fnKeyIndex",index),("fnKeySubIndex",0),("componentDefinition",u.component_definition([],items,"ff100c13",bg_image=bg)),("qlinkBoundsData",rects))
# Output trim is retained on a separate tab; original main panel stays uncluttered.
tabs=[tab("FATSTACK",0,children,["200 210 870 300","145 530 1055 70"],"background.png"),tab("OUTPUT",1,[entry("Output","Slider",u.slider_data(),"300 200 680 100",0,"Yes")],["290 190 700 120"])]
info=obj(("version",1),("type","CompleteDescription"))
tui=obj(("pageData",obj(("version",1),("componentDefinitions",obj(("version",2),("importFiles",[]),("localComponentDefinitions",[obj(("key",k),("value",v)) for k,v in defs]))),("replacementStrings",[obj(("key","Parameter 10"),("value",["1x","2x","4x"])),obj(("key","Parameter 5"),("value",["Off","On"]))]),("info",info),("tabs",tabs))))
def qmap(mapping): return obj(*[(f"Q-Link {i}",mapping.get(i,-1)) for i in range(1,17)])
maps=[obj(("Tab",i+1),("SubTab",1),("Bank Direction","RowTopDown"),("Q-Links",qmap(m))) for i,m in enumerate([{13:1,14:2,15:3,9:10,10:5,11:4},{13:0}])]
q=obj(("version",4),("info",info),("Screen Mode Q-Links",obj(("version",4),("map",maps))),("Program Mode Q-Links",qmap({1:0,2:1,3:2,4:3,5:4,6:5})))
for name,data in [("TUI.json",tui),("Q-Links.json",q)]: (out/name).write_text(u.dump_json(data)+"\n")
print("Generated final skin candidate:",out)
