#!/usr/bin/env python3
"""Generate original Billy meshes and attach them to the stock SM64 player skeleton."""
import math, re, subprocess, sys
from collections import defaultdict
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else 'upstream')
if (root/'actors/mario/billy_mesh.inc.c').exists():
    raise SystemExit("Already installed; use a clean SM64 checkout.")
mesh = defaultdict(list)
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(v):
    mag=math.sqrt(dot(v,v))
    return tuple(x/mag for x in v)
def rgb(base,n):
    light=.72+.31*max(0,dot(n,unit((1,.55,-.34))))
    return tuple(min(255,round(v*light)) for v in base)
def surface(part, pts, ts, direction, base):
    out=[]
    for q in ts:
        a,b,c=(pts[i] for i in q)
        face=cross(sub(b[0],a[0]),sub(c[0],a[0]))
        if dot(face,face)<.01: continue
        if dot(face,direction)<0: q=(q[0],q[2],q[1])
        out.append(tuple((tuple(round(x) for x in pts[i][0]),rgb(base,pts[i][1])) for i in q))
    mesh[part].extend(t for t in out if len(set(v[0] for v in t))==3)
silver=(173,180,190); joint=(47,53,63); shell=(114,126,144); tip=(247,30,36); black=(13,14,17)
def box(part, center, sizes, r, base):
    half=[s/2 for s in sizes]
    limit=[h-r for h in half]
    for fixed in range(3):
        u,v=[i for i in range(3) if i!=fixed]
        for sign in (1,-1):
            outward=[0.,0.,0.]; outward[fixed]=sign
            points=[]
            for V in [-half[v],-limit[v],limit[v],half[v]]:
                for U in [-half[u],-limit[u],limit[u],half[u]]:
                    p=[0.,0.,0.]; p[fixed]=sign*half[fixed]; p[u]=U; p[v]=V
                    core=[max(-l,min(l,x)) for x,l in zip(p,limit)]
                    n=unit(sub(p,core))
                    points.append((tuple(c+k+r*a for c,k,a in zip(center,core,n)),n))
            tris=[]
            for row in range(3):
                for col in range(3):
                    a=4*row+col
                    tris += [(a,a+1,a+5),(a,a+5,a+4)]
            surface(part,points,tris,outward,base)
def sphere(part, center, radii, base, rings=5, sides=10):
    pts=[]
    for j in range(rings+1):
        t=math.pi*j/rings
        for i in range(sides):
            p=2*math.pi*i/sides
            n=(math.cos(t),math.sin(t)*math.cos(p),math.sin(t)*math.sin(p))
            pts.append((tuple(c+x*r for c,x,r in zip(center,n,radii)),n))
    for j in range(rings):
        for i in range(sides):
            a=j*sides+i; b=j*sides+(i+1)%sides
            for q in ((a,a+sides,b+sides),(a,b+sides,b)):
                direction=tuple(sum(pts[k][1][d] for k in q) for d in range(3))
                # Local indexed patch keeps orientation independent of pole position.
                surface(part,[pts[k] for k in q],[(0,1,2)],direction,base)
def ink(part,y,coords,base=black):
    pts=[((x,y,z),(0,1,0)) for x,z in coords]
    surface(part,pts,[(0,i,i+1) for i in range(1,len(pts)-1)],(0,1,0),base)
def stroke(part,y,points,width):
    for (x0,z0),(x1,z1) in zip(points,points[1:]):
        a,b=unit((z1-z0,x0-x1)); d=width/2
        ink(part,y,[(x0+a*d,z0+b*d),(x1+a*d,z1+b*d),(x1-a*d,z1-b*d),(x0-a*d,z0-b*d)])
    for x,z in points:
        ink(part,y,[(x+width/2*math.cos(i*math.tau/8),z+width/2*math.sin(i*math.tau/8)) for i in range(8)])

# SM64 player joint space: X points up the torso and Y points out of the face.
box('head',(61,1,0),(116,139,177),18,silver)
box('head',(136,-2,0),(48,34,37),6,shell)
sphere('head',(163,-2,0),(22,28,30),tip)
for z in [-20,20]:
    stroke('head',72,[(63,z),(87,z)],6)
stroke('head',72,[(42-13*math.cos((i-4)*math.pi/8),32*math.sin((i-4)*math.pi/8)) for i in range(9)],5.5)
# Floating armor panels over dark pivot bearings. Each bearing is centered on
# its animation joint, so it stays seated while adjacent shells swing.
box('hip',(2,0,0),(51,85,91),13,shell)
box('torso',(32,0,0),(72,103,111),16,silver)
sphere('torso',(-9,0,0),(19,27,30),joint,3,6)
sphere('head',(-1,0,0),(14,21,23),joint,3,6)
parts=[
    ('upper_arm',(30,0,0),(48,37,40),8,silver,(15,17,17)),
    ('forearm',(29,0,0),(42,39,42),8,shell,(15,16,17)),
    ('hand',(23,0,0),(42,41,44),10,silver,(13,13,14)),
    ('hand_open',(25,0,0),(46,30,49),8,silver,(13,13,14)),
    ('thigh',(43,0,0),(68,48,49),11,shell,(19,19,19)),
    ('shin',(33,0,0),(51,48,48),10,silver,(17,18,18)),
    ('foot',(29,11,0),(117,57,66),12,shell,(16,18,18)),
]
for name,center,size,r,color,pivot in parts:
    box(name,center,size,r,color)
    sphere(name,(0,0,0),pivot,joint,3,6)
# All original cap/yaw, hand selection, held-object nodes, and animation joints stay intact.
geo_path = root/'actors/mario/geo.inc.c'
geo=geo_path.read_text()
body_variant=None
needed=set()
def replacement(line):
    global body_variant
    declaration=re.match(r'const GeoLayout (\w+)',line)
    if declaration:
        body_variant=declaration[1]
    if not re.search(r'GEO_(DISPLAY_LIST|ANIMATED_PART)\(',line):
        return line
    if 'GEO_DISPLAY_LIST(LAYER_ALPHA' in line:
        return line
    m=re.search(r'(mario_\w+)\)',line)
    if not m: return line
    name=m[1]
    if 'cap_wings' in name and 'hand' not in name: return line
    if re.search(r'cap_(on|off)',name): part='head'
    elif '_butt' in name: part='hip'
    elif '_torso' in name: part='torso'
    elif '_forearm' in name: part='forearm'
    elif '_arm' in name: part='upper_arm'
    elif '_hand' in name: part='hand_open' if re.search(r'open|peace',name) else 'hand'
    elif '_thigh' in name: part='thigh'
    elif '_leg' in name: part='shin'
    elif '_foot' in name: part='foot'
    else: raise ValueError(name)
    metal=False
    transparent='LAYER_TRANSPARENT' in line
    variant=f'billy_{part}'+('_metal' if metal else '')+('_fade' if transparent else '')
    needed.add((part,variant,metal,transparent))
    return line.replace(name,variant,1)
new=''.join(map(replacement,geo.splitlines(keepends=True)))
torso_rot=r'(GEO_ASM\(0, geo_mario_tilt_torso\),\n\s*GEO_ROTATION_NODE\(0x00, 0, 0, 0\),\n\s*GEO_OPEN_NODE\(\),\n)'
pattern=torso_rot + r'(\s*GEO_ANIMATED_PART\(LAYER_\w+, 68, 0, 0, billy_torso\w*\),.*?)(\n            GEO_CLOSE_NODE\(\),)'
def breathing(m):
    original=m[2]
    indent=re.match(r'\s*',original)[0]
    return m[1]+indent+'GEO_ASM(0, geo_billy_breath),\n'+indent+'GEO_SCALE(0x00, 65536),\n'+indent+'GEO_OPEN_NODE(),\n'+ '\n'.join('    '+x for x in original.splitlines())+'\n'+indent+'GEO_CLOSE_NODE(),'+m[3]
new,count=re.subn(pattern,breathing,new,flags=re.S)
assert count==12, count
geo_path.write_text(new)
lines=['/* Generated original Billy mesh. No external texture assets. */']
def emit(part,metal):
    global lines
    tris=mesh[part]; packs=[]; vertices=[]; indices=[]; table={}
    for tri in tris:
        unique=set(tri)-table.keys()
        if len(vertices)+len(unique)>16:
            packs.append((vertices,indices));vertices=[];indices=[];table={}
        inds=[]
        for v in tri:
            if v not in table: table[v]=len(vertices);vertices.append(v)
            inds.append(table[v])
        indices.append(inds)
    packs.append((vertices,indices))
    prefix=f'billy_{part}'+('_metal' if metal else '')
    for i,(vs,_) in enumerate(packs):
        lines.append(f'static const Vtx {prefix}_v{i}[] = {{')
        for xyz,c in vs:
            if metal:
                y=max(0,min(240,round(sum(c)*.37+35)))
                c=(max(0,y-13),y,min(255,y+16))
            lines.append('    {{{%d, %d, %d}, 0, {0, 0}, {%d, %d, %d, 255}}},'%(*xyz,*c))
        lines.append('};')
    for part2,variant,m,t in sorted(needed):
        if (part2,m)!=(part,metal):continue
        lines += [f'const Gfx {variant}[] = {{','    gsDPPipeSync(),','    gsSPTexture(0, 0, 0, G_TX_RENDERTILE, G_OFF),','    gsSPClearGeometryMode(G_LIGHTING | G_TEXTURE_GEN | G_TEXTURE_GEN_LINEAR),',f"    gsDPSetCombineMode(G_CC_{'SHADEFADEA' if t else 'SHADE'}, G_CC_{'SHADEFADEA' if t else 'SHADE'}),"]
        for i,(vs,ix) in enumerate(packs):
            lines.append(f'    gsSPVertex({prefix}_v{i}, {len(vs)}, 0),')
            for j in range(0,len(ix)-1,2):
                lines.append('    gsSP2Triangles(%d, %d, %d, 0, %d, %d, %d, 0),'%(*ix[j],*ix[j+1]))
            if len(ix)%2: lines.append('    gsSP1Triangle(%d, %d, %d, 0),'%tuple(ix[-1]))
        lines += ['    gsSPSetGeometryMode(G_LIGHTING),','    gsSPEndDisplayList(),','};']
for part,metal in sorted(set((p,m) for p,_,m,_ in needed)):
    emit(part,metal)
(root/'actors/mario/billy_mesh.inc.c').write_text('\n'.join(lines)+'\n')
f=root/'actors/group0.c'; f.write_text(f.read_text().replace('#include "mario/model.inc.c"','#include "mario/model.inc.c"\n#include "mario/billy_mesh.inc.c"'))
f=root/'actors/group0.h'; f.write_text(f.read_text().replace('// mario\n','// mario\n'+''.join(f'extern const Gfx {n}[];\n' for _,n,_,_ in sorted(needed))))
f=root/'src/game/mario_misc.h'; f.write_text(f.read_text().replace('Gfx *geo_mario_tilt_torso', 'Gfx *geo_billy_breath(s32 callContext, struct GraphNode *node, UNUSED Mat4 *c);\nGfx *geo_mario_tilt_torso'))
f=root/'src/game/mario_misc.c'; mark='/**\n * Makes Mario\'s upper body tilt'
impl=r'''/* Ease a subtle four-second breathing loop in/out without moving feet or physics. */
Gfx *geo_billy_breath(s32 callContext, struct GraphNode *node, UNUSED Mat4 *c) {
    static u32 lastUpdate;
    static s32 weight;
    struct GraphNodeScale *scaleNode = (struct GraphNodeScale *) node->next;
    u32 frame = gGlobalTimer;
    s32 idle = gBodyStates[0].action == ACT_IDLE;
    if (callContext == GEO_CONTEXT_RENDER) {
        if (frame != lastUpdate) {
            if (frame - lastUpdate > 1) {
                weight = 0;
            }
            lastUpdate = frame;
            if (idle && weight < 12) {
                weight++;
            } else if (!idle && weight > 0) {
                weight--;
            }
        }
        scaleNode->scale = 1.0f + (1.0f - coss((s16)(frame << 9))) * (0.0275f / 12) * weight;
    }
    return NULL;
}

'''
assert mark in f.read_text()
f.write_text(f.read_text().replace(mark,impl+mark))
# The original 4 MB layout has a small menu/level memory pool. Retain only
# the vanilla lists still used by wings or other stock actors.
p=root/'actors/mario/model.inc.c'
stock=p.read_text()
rx=re.compile(r'^(?:(?:ALIGNED8|static|const) )*(?:Lights1|Vtx|u8|Gfx)\s+(\w+)\s*(?:\[\])?\s*=.*?\n(?:\};|\);)\n',re.M|re.S)
entries={m[1]:m[0] for m in rx.finditer(stock)}
if len(entries) < 300: raise SystemExit('Unsupported Mario model source.')
roots=set(re.findall(r'\bmario_[a-zA-Z0-9_]+\b',(root/'actors/mario/geo.inc.c').read_text()))
others=subprocess.check_output(['git','-C',str(root),'grep','-h','-I','-E','mario_','--','src','actors',':!actors/mario',':!actors/group0.h'],text=True)
roots.update(re.findall(r'\bmario_[a-zA-Z0-9_]+\b',others))
keep=roots & entries.keys()
while True:
    more=set(re.findall(r'\bmario_[a-zA-Z0-9_]+\b','\n'.join(entries[k] for k in keep))) & entries.keys()
    if more <= keep:break
    keep |= more

p.write_text(rx.sub(lambda m:m[0] if m[1] in keep else '',stock))

print(f'Generated {len(needed)} model display lists and inserted {count} breathing nodes.')
