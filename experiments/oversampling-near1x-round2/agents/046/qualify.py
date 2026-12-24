from pathlib import Path
import json,subprocess,sys,importlib.util
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab import signals
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-046');inc=OUT/'dsp-lab/src/dsp_lab/include'
host=(ROOT/'experiments/adaptive-oversampling/host.cpp').read_text();needle="s<<']';}"
assert needle in host
host=host.replace(needle,"""s<<']';auto fn=reinterpret_cast<void(*)(AEffect*,std::uint64_t*)>(dlsym(lib,"FatstackCurvatureCounters"));if(fn){std::uint64_t v[3]{};fn(e,v);s<<",\\\"curvature_checks\\\":"<<v[0]<<",\\\"identity_accepted\\\":"<<v[1]<<",\\\"identity_rejected\\\":"<<v[2];}}""")
(OUT/'host.cpp').write_text(host)
common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-I/private/tmp/fatstack-1.3-release-venv/lib/python3.13/site-packages/dsp_lab/include','-I'+str(inc)]
cmd=common+[str(OUT/'host.cpp'),'-o',str(OUT/'host')];subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
counts=[]
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(name,48000)
 y,tr=study.render(SimpleNamespace(output=OUT,plugin=OUT/'auto.dylib'),x,48000,37,controls,'8x');counts.append(dict(workload=name,trace=tr))
# Explicit transient/noise/HF rejection after a long quiet warmup.
t=signals.time_axis(48000,48000)
for name,mono in [('step',np.r_[np.zeros(24000),np.full(24000,.03)]),('HF',signals.tone(t,22500,.03)),('impulse',np.r_[np.zeros(24000),.8,np.zeros(23999)])]:
 x=signals.stereo(mono,mono);y,tr=study.render(SimpleNamespace(output=OUT,plugin=OUT/'auto.dylib'),x,48000,37,(30,20,-6),'8x');counts.append(dict(workload=name,trace=tr,input_sha256=sha256bytes(x))) if False else counts.append(dict(workload=name,trace=tr,input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest()))
test=OUT/'dsp-lab/tests/cpp/curvature.cpp';test.parent.mkdir(parents=True,exist_ok=True)
test.write_text(r'''#include <dsp_lab/runtime_curvature_identity.hpp>
#include <cassert>
#include <cstdio>
int main(){unsigned rng=46;int checks=0;for(int shape=0;shape<3;++shape){std::array<float,65>g{};if(shape==0)g[32]=1;else {g[31]=.25f;g[32]=.5f;g[33]=.25f;if(shape==2){g[32]+=.00001f;g[31]+=.000001f;}}dsp_lab::runtime::CurvatureIdentity65 c;c.configure(g.data());for(int n=0;n<10000;++n){std::array<float,65>x{};for(auto&v:x){rng=rng*1664525+1013904223;v=(int(rng>>8)-8388608)*0x1p-23f;}double y=0;for(int k=0;k<65;++k)y+=double(g[k])*x[k];assert(std::abs(y-x[32])<=c.bound(x.data()));++checks;}std::array<float,65>x{};x.fill(.03f);assert(c.bound(x.data())<1e-5);x[0]=.8f;assert(c.bound(x.data())>1e-5);}printf("%d bound checks; constant accepted; transient rejected\n",checks);}
''')
contracts=[]
for name,flags in [('normal',[]),('sanitized',['-fsanitize=address,undefined'])]:
 c=common+flags+[str(test),'-o',str(OUT/name)];subprocess.run(c,check=True,capture_output=True);contracts.append(subprocess.check_output([str(OUT/name)],text=True))
p=HERE/'result.json';r=json.loads(p.read_text());r['eligibility_records']=counts;r['contracts']=contracts;r['hashes'].update({str(q):sha256(q) for q in [Path(__file__),test,OUT/'host.cpp',OUT/'host']});r['scalar_results']['identity_accepted_total']=sum(x['trace'].get('identity_accepted',0) for x in counts);r['scalar_results']['identity_rejected_total']=sum(x['trace'].get('identity_rejected',0) for x in counts)
# Reconstructing patch includes all wrapper adaptation, not just early header version.
import difflib
patch=''
for name in ['LimiterIsland.h','Fatstack.cpp']:
 old=(Path('/private/tmp/fatstack-r2-043/src')/name).read_text();new=(OUT/'src'/name).read_text();patch+=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
(HERE/'candidate.patch').write_text(patch)
doc=OUT/'dsp-lab/docs/api/runtime_curvature_identity.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text((HERE/'API.md').read_text())
shared=OUT/'dsp-lab';(HERE/'dsp-lab.patch').write_text(''.join(''.join(difflib.unified_diff([],q.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(q.relative_to(shared)))) for q in [inc/'dsp_lab/runtime_curvature_identity.hpp',test,doc]))
write_json(p,r);print(json.dumps(r['scalar_results']));print(json.dumps(counts))
