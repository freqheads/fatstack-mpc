"""Build explicit opt-in Fatstack limiter-island candidates; never install."""
import argparse,json,subprocess
from pathlib import Path
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json,toolchain
p=argparse.ArgumentParser(__doc__);p.add_argument('--sdk',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--cmsis-build',type=Path,required=True);p.add_argument('--sanitizers',action='store_true');a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
r=Path(__file__).resolve().parents[2];source=r/'mpc-skin/plugins/Fatstack/src/Fatstack.cpp';cmsis=json.loads(a.cmsis_build.read_text())
# Reuse the exact external C objects that built the released native library.
flags=['-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-fno-omit-frame-pointer','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(a.sdk/'framework'),'-DFATSTACK_FIR_BACKEND=2',*cmsis['defines'],*cmsis['include_flags']]
if a.sanitizers: flags+=['-fsanitize=address,undefined']
report={'flags':flags,'dsp_lab':toolchain(),'cmsis_objects':{x['path']:sha256(Path(x['path'])) for x in cmsis['objects']},'source_files':{str(x.relative_to(r)):sha256(x) for folder in ('plugins/Fatstack/src','mpc-skin/plugins/Fatstack/src') for x in sorted((r/folder).glob('*')) if x.is_file()},'variants':{}}
for name,defines in [('legacy',[]),('island',['-DFATSTACK_LIMITER_ISLAND=1']),('shadow',['-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_SHADOW=1']),('auto',['-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1']),('auto-shadow',['-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1','-DFATSTACK_ISLAND_SHADOW=1'])]:
 cmd=['clang++',*flags,*defines,'-shared','-dynamiclib',str(source),*[x['path'] for x in cmsis['objects']],'-o',str(a.output/(name+'.dylib'))]
 c=subprocess.run(cmd,capture_output=True,text=True);(a.output/(name+'-build.log')).write_text(c.stdout+c.stderr)
 if c.returncode:raise RuntimeError(c.stderr)
 report['variants'][name]={'command':cmd,'sha256':sha256(a.output/(name+'.dylib'))}
 print(name,'built',flush=True)
hostcmd=['clang++',*flags,str(Path(__file__).with_name('auto_host.cpp')),'-o',str(a.output/'host')]
subprocess.run(hostcmd,check=True,capture_output=True)
report['host']={'command':hostcmd,'sha256':sha256(a.output/'host'),'source_sha256':sha256(Path(__file__).with_name('auto_host.cpp'))}
write_json(a.output/'build.json',report)
