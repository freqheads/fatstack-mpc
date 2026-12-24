from pathlib import Path
import subprocess,json
w=Path('/private/tmp/fatstack-r3-052');cms=Path('/private/tmp/fatstack-r2-cmsis'); cmds=[]
for n in ['arm_fir_f32','arm_fir_init_f32','arm_fir_decimate_f32','arm_fir_decimate_init_f32']:
 c=['clang','-O3','-ffp-contract=off','-DARM_MATH_NEON','-I'+str(cms/'Include'),'-I'+str(cms/'PrivateInclude'),'-c',str(cms/'Source/FilteringFunctions'/f'{n}.c'),'-o',str(w/f'{n}.o')];cmds.append(c);subprocess.run(c,check=True)
for name in ['contracts','probe']:
 c=['clang++','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-std=c++17','-O3','-ffp-contract=off','-DARM_MATH_NEON','-I'+str(w/'dsp-lab/src/dsp_lab/include'),'-I'+str(cms/'Include'),str(w/f'{name}.cpp'),*[str(w/f'{n}.o') for n in ['arm_fir_f32','arm_fir_init_f32','arm_fir_decimate_f32','arm_fir_decimate_init_f32']],'-o',str(w/name)];cmds.append(c);subprocess.run(c,check=True)
 c=[str(w/name)];cmds.append(c);r=subprocess.check_output(c,text=True);print(name,r);(w/f'{name}.json').write_text(r)
(w/'commands.json').write_text(json.dumps(cmds,indent=2))
