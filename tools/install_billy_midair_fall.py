#!/usr/bin/env python3
"""Install a locally supplied midair falling voice for Billy.
Usage: python3 install_billy_midair_fall.py sm64 mono-16000hz.aiff
The hard-landing Ouch, attacks, and other damage voices are not changed.
"""
import json,shutil,sys
from pathlib import Path
root,clip=map(Path,sys.argv[1:])
raw=clip.read_bytes()
assert raw[:4]==b'FORM' and raw[8:12]==b'AIFF'
p=root/'sound/sound_banks/0A_mario_peach.json'
bank=json.loads(p.read_text())
n=len(bank['instrument_list'])
name='23_billy_midair_fall_custom'
inst=f'inst{n-1}'
assert inst not in bank['instruments']
bank['instruments'][inst]={'release_rate':208,'envelope':'envelope0','sound':name}
bank['instrument_list'].append(inst)
p.write_text(json.dumps(bank,indent=4)+'\n')
shutil.copyfile(clip,root/f'sound/samples/sfx_mario_peach/{name}.aiff')
p=root/'sound/sequences/00_sound_player.s'
s=p.read_text()
old='  sound_ref .sound_peach_dear_mario\n  sound_ref .sound_mario_jump_hoo\n'
assert s.count(old)==1
s=s.replace(old,'  sound_ref .sound_peach_dear_mario\n  sound_ref .sound_billy_midair_fall\n')
p.write_text(s.replace('.sound_mario_jump_hoo:\n',f'''.sound_billy_midair_fall:
chan_setbank 10
chan_setinstr {n}
chan_setlayer 0, .layer_billy_midair_fall
chan_end

.layer_billy_midair_fall:
layer_note1 39, 0xD0, 127
layer_end

.sound_mario_jump_hoo:
''',1))
p=root/'include/sounds.h'
s=p.read_text()
mark='#define SOUND_MARIO_PUNCH_WAH '
assert s.count(mark)==1
p.write_text(s.replace(mark,'#define SOUND_BILLY_MIDAIR_FALL SOUND_ARG_LOAD(SOUND_BANK_VOICE, 0x29, 0xD0, SOUND_NO_PRIORITY_LOSS | SOUND_DISCRETE)\n'+mark))
p=root/'src/game/mario_actions_airborne.c'
s=p.read_text()
a=s.index('void play_far_fall_sound('); b=s.index('#ifndef VERSION_JP',a)
assert s[a:b].count('SOUND_MARIO_WAAAOOOW')==1
p.write_text(s[:a]+s[a:b].replace('SOUND_MARIO_WAAAOOOW','SOUND_BILLY_MIDAIR_FALL')+s[b:])
