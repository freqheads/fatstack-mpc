"""Fatstack ABI lifecycle markers; candidate audio library stays byte-identical."""
from pathlib import Path
import datetime,difflib,json,os,shutil,subprocess
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[2];T=Path('/private/tmp/fatstack-arm64-recovery');assert not T.exists()and not(A/'DIAGNOSTIC-BUILD-PLAN.json').exists()
(T/'src').mkdir(parents=True);(T/'payload').mkdir()
base=R/'experiments/adaptive-oversampling/host.cpp';main=R/'experiments/stable-oversampling/auto_host.cpp';text=base.read_text()
old='~FatstackRun(){if(e){e->dispatcher(e,effMainsChanged,0,0,nullptr,0);e->dispatcher(e,effClose,0,0,nullptr,0);}if(lib)dlclose(lib);}'
new='''~FatstackRun(){std::cerr<<"DIAG before_mains_off\\n";if(e){e->dispatcher(e,effMainsChanged,0,0,nullptr,0);std::cerr<<"DIAG before_effClose\\n";e->dispatcher(e,effClose,0,0,nullptr,0);std::cerr<<"DIAG after_effClose\\n";}if(lib){std::cerr<<"DIAG before_dlclose\\n";dlclose(lib);std::cerr<<"DIAG after_dlclose\\n";}std::cerr<<"DIAG destructor_done\\n";}'''
assert text.count(old)==1;text=text.replace(old,new);(T/'src/host_base.cpp').write_text(text)
text=main.read_text().replace('#include "../adaptive-oversampling/host.cpp"','#include "host_base.cpp"');needle='std::cout.write(reinterpret_cast<char*>(output.data()),std::streamsize(output.size()*sizeof(float)));';assert text.count(needle)==1;text=text.replace(needle,'std::cerr<<"DIAG all_callbacks_finite\\n";'+needle+'std::cout.flush();std::cerr<<"DIAG output_flushed\\n";');(T/'src/host.cpp').write_text(text)
patch=''
for original,changed,name in [(base,T/'src/host_base.cpp','host_base.cpp'),(main,T/'src/host.cpp','host.cpp')]:patch+=''.join(difflib.unified_diff(original.read_text().splitlines(True),changed.read_text().splitlines(True),fromfile='a/'+name,tofile='b/'+name))
(A/'diagnostic-host.patch').write_text(patch)
sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk');zig=sdk/'.sdk-tools/zigenv/lib/python3.13/site-packages/ziglang/zig';inc='/private/tmp/fatstack-r4-noise-package/wheel-venv/lib/python3.13/site-packages/dsp_lab/include';cmd=[str(zig),'c++','-target','aarch64-linux-gnu.2.31','-mcpu=cortex_a55','-std=c++17','-O2','-I'+str(sdk/'framework'),'-I'+inc,str(T/'src/host.cpp'),'-ldl','-o',str(T/'payload/diagnostic-host')]
old_payload=Path('/private/tmp/fatstack-promotion-device-benchmark/payload-with-deadline')
for name in ['deadline','released.so','adaptive.so','quiet_bass-44100.f32']:os.link(old_payload/name,T/'payload'/name)
write_json(A/'DIAGNOSTIC-BUILD-PLAN.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),objective='Locate ARM64 render crash by marking finite output completion, flush, mains-off, close and dlclose. Library/inputs unchanged.',changes='Host stderr/flush only; no DSP/library instrumentation.',command=cmd,runner_sha256=sha256(A/'prepare_diagnostic.py'),sources={str(p):sha256(p)for p in(T/'src').glob('*.cpp')},patch_sha256=sha256(A/'diagnostic-host.patch')))
env=os.environ.copy();env.update(ZIG_GLOBAL_CACHE_DIR='/private/tmp/fatstack-r3-086/zig-global',ZIG_LOCAL_CACHE_DIR=str(T/'zig-local'));p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=90);report=dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr,payload=str(T/'payload'));assert p.returncode==0,p.stderr
report['files']={p.name:dict(bytes=p.stat().st_size,sha256=sha256(p))for p in sorted((T/'payload').iterdir())};write_json(A/'diagnostic-build.json',report);print('diagnostic built',sum(v['bytes']for v in report['files'].values()))
