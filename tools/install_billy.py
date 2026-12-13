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
silver=(165,172,183); shell=silver; tip=(247,30,36); black=(13,14,17)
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
# Eight-vertex rings make a continuous surface across the stock joints.
# Each parent leaves its end ring in slots 0–7; the child loads the next
# ring in slots 8–15 under its own transform, then joins the two rings.
def ring(x, ry, rz, y=0, z=0, squared=False):
    verts=[]
    corners=((1,-.82),(1,.82),(.82,1),(-.82,1),(-1,.82),(-1,-.82),(-.82,-1),(.82,-1))
    for i in range(8):
        if squared:
            c,d=corners[i]
            # Broad planes read as one manufactured case, bevels catch the light.
            tone=(.98,.98,.82,.82,.68,.68,.87,.87)[i]
            color=tuple(round(v*tone) for v in silver)
        else:
            c=math.cos(math.tau*i/8)
            d=math.sin(math.tau*i/8)
            color=rgb(silver,unit((0,c,d)))
        verts.append(((x,round(y+ry*c),round(z+rz*d)),color))
    return verts

def tube(part, specs, cap_start, cap_end):
    rings=[ring(*r,squared=part in ('hip','torso')) for r in specs]
    for left,right in zip(rings,rings[1:]):
        for i in range(8):
            j=(i+1)%8
            mesh[part]+=[(left[i],left[j],right[i]),(left[j],right[j],right[i])]
    for rr,closed,flip in [(rings[0],cap_start,True),(rings[-1],cap_end,False)]:
        if closed:
            for i in range(1,7):
                mesh[part].append((rr[0],rr[i+1],rr[i]) if flip else (rr[0],rr[i],rr[i+1]))
    return rings[0],rings[-1]

skin_specs={
    'hip':([(-15,36,45),(-9,41,50),(38,41,50),(49,41,50)],False,True),
    'torso':([(-11,41,50),(57,41,50),(67,41,50),(74,36,45)],True,False),
    'upper_arm':([(-20,9,10),(-8,14,14),(14,16,16),(36,15,15),(50,14,14)],False,True),
    'forearm':([(13,14,14),(29,14,14),(44,12,12),(50,11,11)],True,True),
    'hand':([(6,11,11),(16,14,14),(29,14,14),(38,10,10),(42,4,5)],True,False),
    'hand_open':([(6,11,11),(17,12,15),(30,10,17),(41,6,12),(45,4,8)],True,False),
    'thigh':([(-23,13,14),(-7,19,19),(20,20,20),(47,19,19),(65,17,17)],False,True),
    'shin':([(14,17,17),(27,17,17),(42,15,15),(51,14,14)],True,True),
    'foot':([(5,14,14),(18,19,18,6),(34,25,23,9),(48,24,24,11),(61,18,21,10),(66,9,16,10)],True,False),
}
skin={}
for part,(specs,joined_before,joined_after) in skin_specs.items():
    start,end=tube(part,specs,not joined_before,not joined_after)
    skin[part]=(start if joined_before else None,end if joined_after else None)
# The rounded head still has Billy’s recognizable silhouette and face.
tube('head',[(-13,21,26),(3,25,34),(16,30,37)],True,True)
# Match Billy's reference art: three red buttons in a vertical column.
# The buttons and their low-profile bezels stay attached to the breathing torso.
# Centers span the full shell: upper and middle on the torso, low on its base.
for part,height in (('torso',54),('torso',1),('hip',10)):
    sphere(part,(height,41,0),(12,3,12),(36,38,43),3,8)
    sphere(part,(height,44,0),(11,3,11),(245,20,8),3,8)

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
# Move only the visual attachment points. Stock collision and timings are kept.
new, shoulders = re.subn(r'(GEO_ANIMATED_PART\(LAYER_\w+, (?:67|68), -10, -?)79(, NULL\))',r'\g<1>54\2',new)
new, hips = re.subn(r'(GEO_ANIMATED_PART\(LAYER_\w+, 13, -8, -?)42(, NULL\))',r'\g<1>26\2',new)
assert shoulders==24 and hips==24, (shoulders,hips)
new, knees = re.subn(r'(GEO_ANIMATED_PART\(LAYER_\w+, )89(, 0, 0, billy_shin)',r'\g<1>82\2',new)
new, feet = re.subn(r'(GEO_ANIMATED_PART\(LAYER_\w+, )67(, 0, 0, (?:billy_foot\w*|NULL)\))',r'\g<1>63\2',new)
assert knees==24 and feet==24,(knees,feet)
# Lower only the draw origin, keeping the shorter legs close to the original
# ground line without changing Mario's collision, jump heights, or camera.
anchor='        GEO_SCALE(0x00, 16384),\n        GEO_OPEN_NODE(),\n'
assert new.count(anchor)==1
new=new.replace(anchor,anchor+'            GEO_TRANSLATE_NODE(0x00, 0, -8, 0),\n            GEO_OPEN_NODE(),\n')
tail='            GEO_ASM(1, geo_mirror_mario_backface_culling),\n'
assert new.count(tail)==1
new=new.replace(tail,tail+'            GEO_CLOSE_NODE(),\n')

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
    start,end=skin.get(part,(None,None))
    for suffix,verts in [('start',start),('end',end)]:
        if verts is not None:
            lines.append(f'static const Vtx {prefix}_{suffix}[] = {{')
            for xyz,c in verts:
                lines.append('    {{{%d, %d, %d}, 0, {0, 0}, {%d, %d, %d, 255}}},'%(*xyz,*c))
            lines.append('};')
    for part2,variant,m,t in sorted(needed):
        if (part2,m)!=(part,metal):continue
        lines += [f'const Gfx {variant}[] = {{','    gsDPPipeSync(),','    gsSPTexture(0, 0, 0, G_TX_RENDERTILE, G_OFF),','    gsSPClearGeometryMode(G_LIGHTING | G_TEXTURE_GEN | G_TEXTURE_GEN_LINEAR),',f"    gsDPSetCombineMode(G_CC_{'SHADEFADEA' if t else 'SHADE'}, G_CC_{'SHADEFADEA' if t else 'SHADE'}),"]
        if start is not None:
            lines.append(f'    gsSPVertex({prefix}_start, 8, 8),')
            for i in range(8):
                j=(i+1)%8
                lines.append(f'    gsSP2Triangles({i}, {j}, {i+8}, 0, {j}, {j+8}, {i+8}, 0),')
        for i,(vs,ix) in enumerate(packs):
            lines.append(f'    gsSPVertex({prefix}_v{i}, {len(vs)}, 0),')
            for j in range(0,len(ix)-1,2):
                lines.append('    gsSP2Triangles(%d, %d, %d, 0, %d, %d, %d, 0),'%(*ix[j],*ix[j+1]))
            if len(ix)%2: lines.append('    gsSP1Triangle(%d, %d, %d, 0),'%tuple(ix[-1]))
        if end is not None:
            lines.append(f'    gsSPVertex({prefix}_end, 8, 0),')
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
