from pathlib import Path
from PIL import Image, ImageDraw
import sys
root=Path(__file__).resolve().parents[2]/'plugins/Fatstack'
assets=root/'assets'; assets.mkdir(exist_ok=True)
im=Image.open(sys.argv[1]).convert('RGB')
w,h=im.size
# Crop only branding and mascot, excluding the mockup's host chrome and controls.
art=im.crop((int(w*.105),int(h*.10),int(w*.855),int(h*.425)))
art.thumbnail((1216,300),Image.Resampling.LANCZOS)
bg=Image.new('RGB',(1280,628),(19,15,24)); d=ImageDraw.Draw(bg)
for y in range(628):
    t=y/627; d.line((0,y,1279,y),fill=(int(25-10*t),int(16-5*t),int(32-12*t)))
bg.paste(art,((1280-art.width)//2,8))
d=ImageDraw.Draw(bg)
d.rounded_rectangle((12,325,1267,609),radius=24,fill=(19,17,23),outline=(121,55,17),width=2)
bg.save(assets/'fatstack-background.png')
