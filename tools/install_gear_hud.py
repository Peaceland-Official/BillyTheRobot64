#!/usr/bin/env python3
"""Install a user-drawn shaded gear in only the upper-right SM64 HUD counter.
Usage: python3 install_gear_hud.py path/to/sm64 path/to/gear.png
The artwork is supplied locally, not embedded in this installer.
"""
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops

root, art=map(Path,argv[1:])
src=Image.open(art).convert('RGBA')
paper=Image.new('RGBA',src.size,'white')
paper.alpha_composite(src)
gray=paper.convert('L')
mask=gray.point(lambda p:255 if p<222 else 0)
box=mask.getbbox()
if box is None:
    raise SystemExit('No gear detected on the light background.')
gray,mask=gray.crop(box),mask.crop(box)
scale=16/max(gray.size)
dims=tuple(round(d*scale) for d in gray.size)
# Box-filter shape and luminance separately so the teeth and hole don't
# pick up white pixels from the paper. Maintain the drawing's light gradient.
method=Image.Resampling.BOX
coverage=mask.resize(dims,method)
shade=ImageChops.multiply(gray,mask).resize(dims,method)
grid=[]
for y in range(16):
    row=[]
    for x in range(16):
        sx=x-(16-dims[0])//2
        sy=y-(16-dims[1])//2
        c=coverage.getpixel((sx,sy)) if 0<=sx<dims[0] and 0<=sy<dims[1] else 0
        if c<116:
            row.append(0);continue
        luminance=255*shade.getpixel((sx,sy))/c
        # Adapt contrast to the game's small five-bit texture: darker bevel
        # on silhouette pixels and a brighter highlight on the drawn surface.
        v=min(231,max(45,round(luminance*1.23+15)))
        if c<190:
            v=round(v*.62)
        r,g,b=(min(31,max(0,(v+x)//8)) for x in (0,1,4))
        row.append((r<<11)|(g<<6)|(b<<1)|1)
    grid.append(row)
assert len({i for row in grid for i in row})>8 and grid[8][8]==0
p=root/'src/game/hud.c'
text=p.read_text()
mark='void render_hud_stars(void) {'
old='    print_text(GFX_DIMENSIONS_RECT_FROM_RIGHT_EDGE(HUD_STARS_X), HUD_TOP_Y, "-"); // \'Star\' glyph'
if text.count(old)!=1 or text.count(mark)!=1:
    raise SystemExit('Unexpected or already patched HUD source.')
artdata='ALIGNED8 static const u8 sBillyGearHudTexture[] = {\n'
for row in grid:
    data=bytes(b for px in row for b in px.to_bytes(2,'big'))
    artdata+='    '+', '.join(f'0x{b:02X}' for b in data)+',\n'
artdata+='};\n\n'
new='''    gSPDisplayList(gDisplayListHead++, dl_hud_img_begin);
    render_hud_tex_lut(GFX_DIMENSIONS_RECT_FROM_RIGHT_EDGE(HUD_STARS_X), 224 - HUD_TOP_Y,
                       (u8 *) sBillyGearHudTexture);
    gSPDisplayList(gDisplayListHead++, dl_hud_img_end);'''
p.write_text(text.replace(mark,artdata+mark,1).replace(old,new,1))
