#!/usr/bin/env python3
"""Turn a light-background Billy drawing into SM64's 16x16 life-counter glyph.

Usage: python3 install_billy_hud.py path/to/sm64 path/to/billy-art.png
Requires Pillow. The supplied artwork is used locally and not embedded here.
"""
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops, ImageFilter

root, art = map(Path, argv[1:])
source = Image.open(art).convert('RGBA')
matte = Image.new('RGBA', source.size, 'white')
matte.alpha_composite(source)
rgb = matte.convert('RGB')
# Remove the paper, not the figure's light reflections or grey fill.
rgb_min = ImageChops.darker(ImageChops.darker(*rgb.split()[:2]), rgb.getchannel('B'))
ink = rgb_min.point(lambda p: 255 if p < 200 else 0)
bounds = ink.getbbox()
if bounds is None:
    raise SystemExit('No drawing detected on the light background.')
rgb, ink = rgb.crop(bounds), ink.crop(bounds)
scale = min(14/rgb.width, 16/rgb.height)
size = (round(rgb.width*scale), round(rgb.height*scale))
# Keep the fine eyes and smile from disappearing at native HUD size.
dark_radius = max(3, 2*round(0.25/scale)+1)
# The red antenna contains black in two channels too; require all three to be dark.
r,g,b = rgb.split()
edge = ImageChops.lighter(ImageChops.lighter(r,g),b).point(lambda p: 255 if p < 45 else 0)
from PIL import ImageOps
edge = ImageOps.invert(edge).filter(ImageFilter.MinFilter(dark_radius)).resize(size,Image.Resampling.LANCZOS)
small = rgb.convert('RGBA')
small.putalpha(ink)
small = small.resize(size,Image.Resampling.LANCZOS)
alpha = small.getchannel('A').point(lambda p: 255 if p >= 126 else 0)
shade = edge.point(lambda p: min(255,max(0,int((255-p)*1.3))))
small = Image.composite(Image.new('RGBA',size,(5,5,5,255)),small,shade)
small.putalpha(alpha)
canvas = Image.new('RGBA',(16,16))
canvas.paste(small,((16-size[0])//2,(16-size[1])//2))
target = root/'textures/segment2/segment2.05A00.rgba16.png'
if not target.is_file() or Image.open(target).size != canvas.size:
    raise SystemExit('Extract the original US game assets before installing this glyph.')
canvas.save(target)
