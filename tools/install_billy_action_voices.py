#!/usr/bin/env python3
"""Install Billy jump, triple jump and hit voices in an SM64 US checkout.
Usage: python3 install_billy_action_voices.py sm64 jump.aiff triple.aiff damage.aiff
Use local uncompressed mono 16 kHz AIFFs; no recorded voices are distributed here.
"""
import json, re, shutil, sys
from pathlib import Path
root,jump,triple,damage=map(Path,sys.argv[1:])
paths=[jump,triple,damage]
for clip in paths:
    raw=clip.read_bytes()
    assert raw[:4]==b'FORM' and raw[8:12]==b'AIFF'
bank=root/'sound/sound_banks/0A_mario_peach.json'
data=json.loads(bank.read_text())
n=len(data['instrument_list'])
assert n in (24,25,26)
names=['jump_ih','triple_woah','damage_aah']
for j,(name,clip) in enumerate(zip(names,paths)):
    name=f'{19+j}_billy_{name}_custom'
    instrument=f'inst{n+j-1}'
    assert instrument not in data['instruments']
    data['instruments'][instrument]={'release_rate':208,'envelope':'envelope0','sound':name}
    data['instrument_list'].append(instrument)
    shutil.copyfile(clip,root/f'sound/samples/sfx_mario_peach/{name}.aiff')
bank.write_text(json.dumps(data,indent=4)+'\n')

p=root/'sound/sequences/00_sound_player.s'
asm=p.read_text()
start=asm.index('.channel2_table:\n');end=asm.index('#ifdef VERSION_JP',start)
lines=asm[start:end].splitlines(keepends=True)
for slot,old,new in [(0x27,'mario_wah2','billy_jump_ih'),(0x12,'mario_panting1','billy_triple_woah')]:
    assert lines[slot+1]==f'sound_ref .sound_{old}\n'
    lines[slot+1]=f'sound_ref .sound_{new}\n'
asm=asm[:start]+''.join(lines)+asm[end:]
def voice(label,instrument,length):
    return (f'.sound_{label}:\nchan_setbank 10\nchan_setinstr {instrument}\n'
            f'chan_setlayer 0, .layer_billy_{instrument}\nchan_end\n\n'
            f'.layer_billy_{instrument}:\nlayer_note1 39, {length}, 127\nlayer_end\n\n')
asm=asm.replace('.sound_mario_jump_hoo:\n',voice('billy_jump_ih',n,64)+voice('billy_triple_woah',n+1,80)+'.sound_mario_jump_hoo:\n',1)
a=asm.index('.sound_mario_attacked:\n');b=asm.index('.sound_mario_ooof:\n',a)
asm=asm[:a]+voice('mario_attacked',n+2,104)+asm[b:]
p.write_text(asm)

p=root/'include/sounds.h'
a='#define SOUND_MARIO_PUNCH_WAH '
s=p.read_text();assert s.count(a)==1
p.write_text(s.replace(a,'''#define SOUND_BILLY_JUMP_IH SOUND_ARG_LOAD(SOUND_BANK_VOICE, 0x27, 0xC0, SOUND_NO_PRIORITY_LOSS | SOUND_DISCRETE)
#define SOUND_BILLY_TRIPLE_WOAH SOUND_ARG_LOAD(SOUND_BANK_VOICE, 0x12, 0xC0, SOUND_NO_PRIORITY_LOSS | SOUND_DISCRETE)
'''+a))
p=root/'src/game/mario.c';s=p.read_text()
a=s.index('void play_mario_jump_sound(');b=s.index('/**',a)
s=s[:a]+'''void play_mario_jump_sound(struct MarioState *m) {
    u32 voice = SOUND_BILLY_JUMP_IH;
    if (m->action == ACT_TRIPLE_JUMP || m->action == ACT_FLYING_TRIPLE_JUMP
        || m->action == ACT_SPECIAL_TRIPLE_JUMP) {
        voice = SOUND_BILLY_TRIPLE_WOAH;
    }
    play_sound_if_no_flag(m, voice, MARIO_MARIO_SOUND_PLAYED);
}

'''+s[b:]
a='    if (marioSound == 0) {\n        play_mario_jump_sound(m);\n    }'
assert s.count(a)==1
s=s.replace(a,'''    if (marioSound == 0 || (marioSound != -1 && actionSound == SOUND_ACTION_TERRAIN_JUMP
                           && m->action != ACT_SLIDE_KICK)) {
        play_mario_jump_sound(m);
        return;
    }''')
p.write_text(s)
p=root/'src/game/mario_actions_airborne.c';s=p.read_text()
a='        play_sound(SOUND_MARIO_HERE_WE_GO, m->marioObj->header.gfx.cameraToObject);\n        m->actionState = 1;'
assert s.count(a)==1
p.write_text(s.replace(a,'        m->actionState = 1;'))
