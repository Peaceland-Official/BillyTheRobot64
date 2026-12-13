#!/usr/bin/env python3
"""Install a local Billy idle recording in an SM64 US checkout.
Usage: python3 install_billy_idle_voice.py sm64 mono-16000hz.aiff
The recording is supplied separately and remains local.
"""
import json,shutil,sys
from pathlib import Path
root,clip=map(Path,sys.argv[1:])
raw=clip.read_bytes()
assert raw[:4]==b'FORM' and raw[8:12]==b'AIFF'
bank=root/'sound/sound_banks/0A_mario_peach.json'
data=json.loads(bank.read_text())
n=len(data['instrument_list'])
name='22_billy_idle_custom'
instrument=f'inst{n-1}'
assert instrument not in data['instruments']
data['instruments'][instrument]={'release_rate':208,'envelope':'envelope0','sound':name}
data['instrument_list'].append(instrument)
bank.write_text(json.dumps(data,indent=4)+'\n')
shutil.copyfile(clip,root/f'sound/samples/sfx_mario_peach/{name}.aiff')
p=root/'sound/sequences/00_sound_player.s'
s=p.read_text();a=s.index('.channel2_table:\n');b=s.index('#ifdef VERSION_JP',a)
lines=s[a:b].splitlines(keepends=True)
assert lines[0x17+1]=='sound_ref .sound_mario_coughing3\n'
lines[0x17+1]='sound_ref .sound_billy_idle\n'
s=s[:a]+''.join(lines)+s[b:]
p.write_text(s.replace('.sound_mario_jump_hoo:\n',f'''.sound_billy_idle:
chan_setbank 10
chan_setinstr {n}
chan_setlayer 0, .layer_billy_idle
chan_end

.layer_billy_idle:
layer_note1 39, 0x300, 127
layer_end

.sound_mario_jump_hoo:
''',1))
p=root/'include/sounds.h'
s=p.read_text()
mark='#define SOUND_MARIO_PUNCH_WAH '
assert s.count(mark)==1
p.write_text(s.replace(mark,'#define SOUND_BILLY_IDLE SOUND_ARG_LOAD(SOUND_BANK_VOICE, 0x17, 0x80, SOUND_NO_PRIORITY_LOSS | SOUND_DISCRETE)\n'+mark))
p=root/'src/game/mario_actions_stationary.c'
s=p.read_text().replace('#include "camera.h"', '#include "camera.h"\n#include "game_init.h"')
a=s.index('s32 act_idle(struct MarioState *m) {')
b=s.index('    if (m->actionState == 3)',a)
s=s[:a]+'''// Count consecutive gameplay frames, not idle-animation cycles.
static u32 sBillyLastIdleFrame;
static u16 sBillyIdleFrames;

'''+s[a:b]+'''    if (gGlobalTimer != sBillyLastIdleFrame + 1) {
        sBillyIdleFrames = 0;
    }
    sBillyLastIdleFrame = gGlobalTimer;
    if (sBillyIdleFrames < 361 && ++sBillyIdleFrames == 360) {
        play_sound(SOUND_BILLY_IDLE, m->marioObj->header.gfx.cameraToObject);
    }

'''+s[b:]
p.write_text(s)
