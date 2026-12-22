"""Build explicit local Fatstack FIR variants; never installs a plugin."""
import argparse
from pathlib import Path
import os
import platform
import importlib.metadata
import subprocess
from dsp_lab.cmsis import compile_f64
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, write_json

ROOT=Path(__file__).resolve().parents[2]
PIN='6c27d38bd524ad829e20b2f95d6e792bea6b9b52'
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--sdk',type=Path,required=True)
p.add_argument('--cmsis',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--sanitizers',action='store_true')
p.add_argument('--target',choices=('native','mpc-a55'),default='native')
p.add_argument('--baseline-source',type=Path,required=True,help='Explicit unchanged released wrapper source directory')
a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
flags=['-O2','-ffp-contract=off','-fno-fast-math','-fno-omit-frame-pointer']
if a.sanitizers:flags+=['-fsanitize=address,undefined']
if a.target=='mpc-a55':
 if a.sanitizers:raise ValueError('Sanitizers are supported only by this native test recipe')
 zig=[str(a.sdk/'.sdk-tools/zigenv/bin/python'),'-m','ziglang']
 cc=[*zig,'cc'];cxx=[*zig,'c++']
 flags+=['-target','aarch64-linux-gnu.2.31','-mcpu=cortex_a55','-fPIC']
 system=[];suffix='.so';shared=['-shared']
else:
 cc=['clang'];cxx=['clang++']
 system=['-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
 suffix='.dylib';shared=['-shared','-dynamiclib']
cmsis=compile_f64(a.cmsis,a.output/'cmsis',compiler=tuple(cc),flags=tuple(flags),neon=True,expected_revision=PIN)
common=[*cxx,'-std=c++17',*flags,*system,'-I'+str(get_include()),'-I'+str(a.sdk/'framework'),*cmsis['defines'],*cmsis['include_flags']]
source=ROOT/'mpc-skin/plugins/Fatstack/src/Fatstack.cpp'
headers={p.name:sha256(p) for p in sorted(get_include().rglob('*.hpp'))}
baseline_hashes={p.name:sha256(p) for p in a.baseline_source.iterdir() if p.is_file()}
report={'target':a.target,'runtime_headers_sha256':headers,'baseline_sources_sha256':baseline_hashes,'plan_sha256':sha256(Path(__file__).with_name('PLAN.json')),'status':'building','cmsis':cmsis,'flags':flags,'source_sha256':sha256(source),'variants':{}}
report['environment']={'platform':platform.platform(),'machine':platform.machine(),'compiler':subprocess.check_output([*cxx,'--version'],text=True),
 'sdk_revision':subprocess.check_output(['git','-C',str(a.sdk),'rev-parse','HEAD'],text=True).strip()}
report['candidate_sources_sha256']={p.name:sha256(p) for p in source.parent.iterdir() if p.is_file()}
report['sdk_headers_sha256']={p.relative_to(a.sdk).as_posix():sha256(p) for p in sorted((a.sdk/'framework').rglob('*.h'))}
report['recipe_sha256']=sha256(Path(__file__))
report['dsp_lab_direct_url']=importlib.metadata.distribution('freqheads-dsp-lab').read_text('direct_url.json')
for backend,name in [(0,'frozen'),(0,'legacy'),(1,'ordered'),(2,'cmsis')]:
 dest=a.output/('fatstack-'+name+suffix)
 variant_source=a.baseline_source/'Fatstack.cpp' if name=='frozen' else source
 cmd=[*common,'-DFATSTACK_FIR_BENCHMARK','-DFATSTACK_FIR_BACKEND='+str(backend),*shared,str(variant_source)]
 if backend==2:cmd += [x['path'] for x in cmsis['objects']]
 cmd += ['-o',str(dest)]
 result=subprocess.run(cmd,capture_output=True,text=True)
 (a.output/(name+'-build.log')).write_text(result.stdout+result.stderr)
 if result.returncode:raise RuntimeError(name+' build failed: '+result.stderr)
 report['variants'][name]={'path':str(dest),'sha256':sha256(dest),'command':cmd,'bytes':dest.stat().st_size,'source_sha256':sha256(variant_source)}
 print(name,'built',flush=True)
host=Path(__file__).with_name('host.cpp');host_cmd=[*common,str(host)]
if a.target=='mpc-a55':host_cmd+=['-ldl','-pthread']
host_cmd+=['-o',str(a.output/'host')]
subprocess.run(host_cmd,check=True)
report['host']={'source_sha256':sha256(host),'sha256':sha256(a.output/'host'),'command':host_cmd}
assert headers=={p.name:sha256(p) for p in sorted(get_include().rglob('*.hpp'))}
assert baseline_hashes=={p.name:sha256(p) for p in a.baseline_source.iterdir() if p.is_file()}
report['status']='PASS';write_json(a.output/'build.json',report)
