from pathlib import Path
import subprocess,json,hashlib,sys
ROOT=Path(__file__).resolve().parent;STAGE=Path('/private/tmp/fatstack-r4-048');PVT=STAGE/'dsp-lab'
sys.path.insert(0,str(PVT/'src'))
from dsp_lab.cpp import include_flags
from dsp_lab.provenance import sha256 as sha256_file
CMS=Path('/private/tmp/fatstack-r2-cmsis')
incs=include_flags()+['-I'+str(CMS/p) for p in ['Include','PrivateInclude','ComputeLibrary/Include']]+['-I'+str(STAGE)]
defs=['-D__GNUC_PYTHON__','-DDISABLEFLOAT16','-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL']
commands=[];runs=[]
def run(cmd):
 p=subprocess.run(cmd,text=True,capture_output=True);commands.append({'argv':cmd,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr});
 if p.returncode: (ROOT/'commands.json').write_text(json.dumps(commands,indent=2));raise SystemExit(p.stderr or p.stdout)
 return p.stdout
for name,flags in [('strict',['-ffp-contract=off','-fno-fast-math']),('default',[])]:
 objects=[]
 sources=[CMS/'Source/FilteringFunctions'/n for n in ['arm_fir_f32.c','arm_fir_init_f32.c','arm_fir_decimate_f32.c','arm_fir_decimate_init_f32.c']]+[PVT/'src/dsp_lab/native/cmsis_fir_scatter_f32.c']
 for src in sources:
  obj=STAGE/(name+'-'+src.stem+'.o');run(['clang','-std=c11','-O2']+flags+defs+incs+['-c',str(src),'-o',str(obj)]);objects.append(str(obj))
 exe=STAGE/('probe-'+name);run(['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']+flags+defs+incs+[str(ROOT/'probe.cpp')]+objects+['-o',str(exe)])
 out=run([str(exe)]);runs.append({'policy':name,'metrics':json.loads(out),'binary_sha256':sha256_file(exe)})
(ROOT/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(ROOT/'metrics.json').write_text(json.dumps(runs,indent=2)+'\n');print(json.dumps(runs,indent=2))
