#!/usr/bin/env python3
"""Install a reversible blank playtest map on the pinned SM64 US source tree.

Run after the character and HUD installers. The neutral starting map occupies the
existing opening-area slot. Original courses remain in source, but have no entrances
in this build. The regular save selector is kept.
"""
from pathlib import Path
from sys import argv
root = Path(argv[1])
cdir = root/'levels/castle_grounds'

def change(path, old, new):
    data = path.read_text()
    if data.count(old) != 1:
        raise SystemExit(f'Source marker missing or ambiguous: {path}: {old[:72]}')
    path.write_text(data.replace(old,new,1))

p=cdir/'script.c'
s=p.read_text()
a=s.index('static const LevelScript script_func_local_1[]')
b=s.index('const LevelScript level_castle_grounds_entry[]',a)
s=s[:a]+'''extern const GeoLayout billy_canvas_geo[];
extern const Collision billy_canvas_collision[];

'''+s[b:]
a=s.index('    LOAD_MODEL_FROM_GEO(')
b=s.index('    END_AREA(),',a)
s=s[:a]+'''    AREA(1, billy_canvas_geo),
        OBJECT(MODEL_NONE, 0, 0, 0, 0, 180, 0, BPARAM2(WARP_NODE_0A), bhvAirborneWarp),
        WARP_NODE(WARP_NODE_0A, LEVEL_CASTLE_GROUNDS, 1, WARP_NODE_0A, WARP_NO_CHECKPOINT),
        WARP_NODE(WARP_NODE_DEATH, LEVEL_CASTLE_GROUNDS, 1, WARP_NODE_0A, WARP_NO_CHECKPOINT),
        TERRAIN(billy_canvas_collision),
        SET_BACKGROUND_MUSIC(0, SEQ_SOUND_PLAYER),
        TERRAIN_TYPE(TERRAIN_STONE),
'''+s[b:]
s=s.replace('MARIO_POS(/*area*/ 1, /*yaw*/ 180, /*pos*/ -1328, 260, 4664)', 'MARIO_POS(1, 180, 0, 0, 0)')
for line in ['_water_skybox_mio0SegmentRomStart','_outside_mio0SegmentRomStart','_group10_mio0SegmentRomStart','_group10_geoSegmentRomStart','_group15_mio0SegmentRomStart','_group15_geoSegmentRomStart','JUMP_LINK(script_func_global_11)','JUMP_LINK(script_func_global_16)']:
    s='\n'.join(x for x in s.split('\n') if line not in x)
p.write_text(s)
geo=cdir/'geo.c'
with geo.open('a') as f:
    f.write('''
extern const Gfx billy_canvas_floor[];
const GeoLayout billy_canvas_geo[] = {
    GEO_NODE_SCREEN_AREA(10, SCREEN_WIDTH/2, SCREEN_HEIGHT/2, SCREEN_WIDTH/2, SCREEN_HEIGHT/2),
    GEO_OPEN_NODE(),
        GEO_ZBUFFER(0),
        GEO_OPEN_NODE(),
            GEO_NODE_ORTHO(100),
            GEO_OPEN_NODE(),
                GEO_BACKGROUND_COLOR(0xB5FB),
            GEO_CLOSE_NODE(),
        GEO_CLOSE_NODE(),
        GEO_ZBUFFER(1),
        GEO_OPEN_NODE(),
            GEO_CAMERA_FRUSTUM_WITH_FUNC(45, 100, 18000, geo_camera_fov),
            GEO_OPEN_NODE(),
                GEO_CAMERA(16, 0, 400, 900, 0, 0, 0, geo_camera_main),
                GEO_OPEN_NODE(),
                    GEO_DISPLAY_LIST(LAYER_OPAQUE, billy_canvas_floor),
                    GEO_RENDER_OBJ(),
                GEO_CLOSE_NODE(),
            GEO_CLOSE_NODE(),
        GEO_CLOSE_NODE(),
    GEO_CLOSE_NODE(),
    GEO_END(),
};
''')
leveldata=cdir/'leveldata.c'
size=5600
step=1400
tiles=[]
for i,x in enumerate(range(-size,size,step)):
    for j,z in enumerate(range(-size,size,step)):
        shade=(189,197,205) if (i+j)%2==0 else (177,186,197)
        tiles.append((x,z,shade))

with leveldata.open('a') as f:
    f.write('\n/* Neutral test floor, shaded by vertex color with no texture dependency. */\n')
    for n in range(0,len(tiles),4):
        f.write(f'static const Vtx billy_canvas_vtx_{n}[] = {{\n')
        for x,z,(r,g,b) in tiles[n:n+4]:
            for xx,zz in [(x,z),(x,z+step),(x+step,z+step),(x+step,z)]:
                f.write(f'    {{{{ {{ {xx}, 0, {zz} }}, 0, {{ 0, 0 }}, {{ {r}, {g}, {b}, 255 }} }}}},\n')
        f.write('};\n')
    f.write('const Gfx billy_canvas_floor[] = {\n'
            '    gsDPPipeSync(),\n'
            '    gsSPClearGeometryMode(G_LIGHTING),\n'
            '    gsDPSetCombineMode(G_CC_SHADE, G_CC_SHADE),\n')
    for n in range(0,len(tiles),4):
        f.write(f'    gsSPVertex(billy_canvas_vtx_{n}, 16, 0),\n')
        for i in range(0,16,4):
            f.write(f'    gsSP2Triangles({i}, {i+1}, {i+2}, 0, {i}, {i+2}, {i+3}, 0),\n')
    f.write('    gsSPSetGeometryMode(G_LIGHTING),\n'
            '    gsSPEndDisplayList(),\n'
            '};\n')
    f.write('''
const Collision billy_canvas_collision[] = {
    COL_INIT(),
    COL_VERTEX_INIT(12),
    COL_VERTEX(-5600, 0, -5600),
    COL_VERTEX(-5600, 0,  5600),
    COL_VERTEX( 5600, 0,  5600),
    COL_VERTEX( 5600, 0, -5600),
    COL_VERTEX(-4800, -300, -4800),
    COL_VERTEX(-4800, -300,  4800),
    COL_VERTEX( 4800, -300,  4800),
    COL_VERTEX( 4800, -300, -4800),
    COL_VERTEX(-4800, 1200, -4800),
    COL_VERTEX(-4800, 1200,  4800),
    COL_VERTEX( 4800, 1200,  4800),
    COL_VERTEX( 4800, 1200, -4800),
    COL_TRI_INIT(SURFACE_DEFAULT, 10),
    COL_TRI(0, 1, 2), COL_TRI(0, 2, 3),
    COL_TRI(4, 8, 9), COL_TRI(4, 9, 5),
    COL_TRI(5, 9, 10), COL_TRI(5, 10, 6),
    COL_TRI(6, 10, 11), COL_TRI(6, 11, 7),
    COL_TRI(7, 11, 8), COL_TRI(7, 8, 4),
    COL_TRI_STOP(),
    COL_END(),
};
''')
change(root/'src/game/level_update.c',
       'if (save_file_exists(gCurrSaveFileNum - 1)) {\n                        set_mario_action(gMarioState, ACT_IDLE, 0);',
       'if (gCurrLevelNum == LEVEL_CASTLE_GROUNDS || save_file_exists(gCurrSaveFileNum - 1)) {\n                        set_mario_action(gMarioState, ACT_IDLE, 0);')
p=root/'levels/intro/script.c'
s=p.read_text()
a=s.index('const LevelScript level_intro_splash_screen[]')
b=s.index('const LevelScript level_intro_mario_head_regular[]',a)
p.write_text(s[:a]+'''const LevelScript level_intro_splash_screen[] = {
    SET_REG(16),
    EXIT_AND_EXECUTE(0x14, _menuSegmentRomStart, _menuSegmentRomEnd, level_main_menu_entry_1),
};

'''+s[b:])
