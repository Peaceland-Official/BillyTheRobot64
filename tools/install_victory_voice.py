#!/usr/bin/env python3
"""Install original user-provided victory dialogue into an SM64 US checkout.
Usage: python3 install_victory_voice.py path/to/sm64 mono-16000hz.aiff
The recording is intentionally supplied locally, not embedded in this script.
"""
import json, shutil, sys
from pathlib import Path
root, clip = map(Path, sys.argv[1:])
aiff = clip.read_bytes()
assert aiff[:4] == b'FORM' and aiff[8:12] == b'AIFF'
def edit(rel, old, new):
    p=root/rel
    source=p.read_text()
    if source.count(old) != 1:
        raise SystemExit(f'Unexpected source in {rel}: {old!r}')
    p.write_text(source.replace(old,new,1))

bank=root/'sound/sound_banks/0A_mario_peach.json'
data=json.loads(bank.read_text())
n=len(data['instrument_list'])
assert n in (24,25)
instrument=f'inst{n-1}'
assert instrument not in data['instruments']
name='18_billy_victory_custom'
data['instruments'][instrument]={'release_rate':208,'envelope':'envelope0','sound':name}
data['instrument_list'].append(instrument)
bank.write_text(json.dumps(data,indent=4)+'\n')
shutil.copyfile(clip,root/f'sound/samples/sfx_mario_peach/{name}.aiff')
sequence='sound/sequences/00_sound_player.s'
src=(root/sequence).read_text()
slot25='.sound_billy_fall_ouch' if '.sound_billy_fall_ouch:' in src else '.sound_mario_uh'
edit(sequence,f'sound_ref .sound_mario_punch_wah\nsound_ref {slot25}\nsound_ref .sound_mario_hrmm',
     f'sound_ref .sound_mario_punch_wah\nsound_ref {slot25}\nsound_ref .sound_billy_victory')
edit(sequence,'.sound_mario_jump_hoo:\n',f'''.sound_billy_victory:
chan_setbank 10
chan_setinstr {n}
chan_setlayer 0, .layer_billy_victory
chan_end

.layer_billy_victory:
layer_note1 39, 0x150, 127
layer_end

.sound_mario_jump_hoo:
''')
header='include/sounds.h'
edit(header,'#define SOUND_MARIO_PUNCH_WAH ','''#define SOUND_BILLY_VICTORY SOUND_ARG_LOAD(SOUND_BANK_VOICE, 0x26, 0xFE, SOUND_NO_PRIORITY_LOSS | SOUND_DISCRETE)
#define SOUND_MARIO_PUNCH_WAH ''')
cutscene='src/game/mario_actions_cutscene.c'
# Start well before the course-exit transition so the full line fits.
edit(cutscene,'''            case 42:
                play_sound(SOUND_MARIO_HERE_WE_GO, m->marioObj->header.gfx.cameraToObject);''',
     '''            case 6:
                if (gCurrLevelNum != LEVEL_BOWSER_1 && gCurrLevelNum != LEVEL_BOWSER_2) {
                    play_sound(SOUND_BILLY_VICTORY, gGlobalSoundSource);
                }''')
# The final Bowser fight already plays Billy's line when he drops the Grand Star.
edit(cutscene,'''    if (animFrame == 88) {
        play_sound(SOUND_MARIO_HERE_WE_GO, m->marioObj->header.gfx.cameraToObject);
    }
''','')
def boss(file, line):
    old=next(x for x in (root/f'src/game/behaviors/{file}.inc.c').read_text().splitlines() if line in x)
    pad=old[:len(old)-len(old.lstrip())]
    edit(f'src/game/behaviors/{file}.inc.c', old+'\n',
         pad+'play_sound(SOUND_BILLY_VICTORY, gGlobalSoundSource);\n'+old+'\n')
boss('bowser','gSecondCameraFocus->oAngleVelYaw = o->oAngleVelYaw;')
# King Bob-omb's JP and US branches share the reward stage.
edit('src/game/behaviors/king_bobomb.inc.c',
     '#ifndef VERSION_JP\n        cur_obj_spawn_star_at_y_offset(2000',
     '        play_sound(SOUND_BILLY_VICTORY, gGlobalSoundSource);\n'
     '#ifndef VERSION_JP\n        cur_obj_spawn_star_at_y_offset(2000')
for file, lines in {
    'whomp':['spawn_default_star(180.0f, 3880.0f, 340.0f);'],
    'boo':['big_boo_spawn_ghost_hunt_star();','big_boo_spawn_merry_go_round_star();','big_boo_spawn_balcony_star();'],
    'bully':['spawn_default_star(130.0f, 1600.0f, -4335.0f);','spawn_default_star(0, 950.0f, -6800.0f);','spawn_default_star(3700.0f, 600.0f, -5500.0f);'],
    'eyerok':['spawn_default_star(0.0f, -900.0f, -3700.0f);'],
    'wiggler':['spawn_default_star(0.0f, 2048.0f, 0.0f);'],
    'mr_i':['spawn_default_star(1370, 2000.0f, -320.0f);'],
    'klepto':['spawn_default_star(-5550.0f, 300.0f, -930.0f);'],
}.items():
    for line in lines:
        boss(file,line)
