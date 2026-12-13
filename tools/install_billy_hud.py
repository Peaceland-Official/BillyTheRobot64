#!/usr/bin/env python3
"""Install a pixel-fit Billy lives glyph on an extracted SM64 US checkout.

The line art is adapted to a 16-pixel grid so the smile stays legible.
The stock head graphic is retained for the separate camera-mode HUD.
Usage: python3 install_billy_hud_crisp.py path/to/sm64
"""
from pathlib import Path
from sys import argv

root=Path(argv[1])
c=root/'bin/segment2.c'
text=c.read_text()
rows=(
    "......####......",
    ".....#rrrr#.....",
    ".....#rrrr#.....",
    "......####......",
    "......#ss#......",
    "......#ss#......",
    ".##############.",
    ".#hhhhhhhhhhhh#.",
    ".#hhh#hhhh#hhh#.",
    ".#hhh#hhhh#hhh#.",
    ".#hhhhhhhhhhhh#.",
    ".#hh#hhhhhh#hh#.",
    ".#hhh#hhhh#hhh#.",
    ".#hhhh####hhhh#.",
    ".#hhhhhhhhhhhh#.",
    ".##############.",
)
palette={'.':0x0000, '#':0x0843, 'r':0xF843, 's':0x6B5B, 'h':0xA529}
assert len(rows)==16 and all(len(row)==16 for row in rows)
glyph='ALIGNED8 static const Texture texture_hud_char_billy_head[] = {\n'
for row in rows:
    data=bytes(b for ch in row for b in palette[ch].to_bytes(2,'big'))
    glyph+='    '+', '.join(f'0x{b:02X}' for b in data)+',\n'
glyph+='};\n\n'
old='const Texture *const main_hud_lut[] = {'
assert text.count(old)==1 and 'texture_hud_char_billy_head' not in text
a=text.index(old)
b=text.index('\n};',a)
table=text[a:b].replace('texture_hud_char_mario_head','texture_hud_char_billy_head')
c.write_text(text[:a]+glyph+table+text[b:])
