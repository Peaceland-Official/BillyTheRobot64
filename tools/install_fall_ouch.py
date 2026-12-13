#!/usr/bin/env python3
"""Install a user-supplied fall voice in a local SM64 US checkout.

Usage: python3 install_fall_ouch.py path/to/sm64 cleaned-mono-16000hz.aiff
No recording is embedded here. The caller supplies their own clip locally.
"""
import json, shutil, struct, sys
from pathlib import Path
root,clip=map(Path,sys.argv[1:])
payload=clip.read_bytes()
assert payload[:4]==b'FORM' and payload[8:12]==b'AIFF',"Supply uncompressed AIFF."
def edit(relative,old,new):
 p=root/relative;t=p.read_text()
 if t.count(old)!=1:raise SystemExit(f'Unexpected source in {relative}')
 p.write_text(t.replace(old,new,1))
bank=root/'sound/sound_banks/0A_mario_peach.json'
data=json.loads(bank.read_text())
assert len(data['instrument_list'])==24 and 'inst23' not in data['instruments']
name='17_billy_fall_ouch_custom'
data['instruments']['inst23']={"release_rate":208,"envelope":"envelope0","sound":name}
data['instrument_list'].append('inst23')
bank.write_text(json.dumps(data,indent=4)+'\n')
shutil.copyfile(clip,root/f'sound/samples/sfx_mario_peach/{name}.aiff')
a='sound_ref .sound_mario_punch_wah\nsound_ref .sound_mario_uh'
edit('sound/sequences/00_sound_player.s',a,'sound_ref .sound_mario_punch_wah\nsound_ref .sound_billy_fall_ouch')
a='.sound_mario_jump_hoo:\n'
edit('sound/sequences/00_sound_player.s',a,'''.sound_billy_fall_ouch:
chan_setbank 10
chan_setinstr 24
chan_setlayer 0, .layer_billy_fall_ouch
chan_end

.layer_billy_fall_ouch:
layer_note1 39, 0x70, 127
layer_end

'''+a)
a='#define SOUND_MARIO_PUNCH_WAH '
edit('include/sounds.h',a,'#define SOUND_BILLY_FALL_OUCH SOUND_ARG_LOAD(SOUND_BANK_VOICE, 0x25, 0xFF, SOUND_NO_PRIORITY_LOSS | SOUND_DISCRETE)\n'+a)
p=root/'src/game/mario_actions_airborne.c';s=p.read_text()
a=s.index('s32 check_fall_damage(');b=s.index('s32 check_kick_or_dive_in_air(',a)
chunk=s[a:b];original='play_sound(SOUND_MARIO_ATTACKED, m->marioObj->header.gfx.cameraToObject);'
assert chunk.count(original)==2
chunk=chunk.replace(original,'play_sound(SOUND_BILLY_FALL_OUCH, m->marioObj->header.gfx.cameraToObject);')
chunk=chunk.replace('return drop_and_set_mario_action(m, hardFallAction, 4);','''drop_and_set_mario_action(m, hardFallAction, 4);
                m->flags |= MARIO_MARIO_SOUND_PLAYED;
                return TRUE;''')
s=s[:a]+chunk+s[b:]
p.write_text(s)
