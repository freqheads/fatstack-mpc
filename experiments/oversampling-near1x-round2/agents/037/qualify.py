"""Additional measured native contracts; no clocks."""
from pathlib import Path
import json,subprocess,sys,importlib.util,hashlib,difflib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-037');SHARED=OUT/'dsp-lab'
test=SHARED/'tests/cpp/reduced_contracts.cpp'
test.write_text(r'''#include <dsp_lab/runtime_tanh_reduced.hpp>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <limits>
float fromBits(uint32_t b){float x;std::memcpy(&x,&b,4);return x;}
uint32_t bits(float x){uint32_t b;std::memcpy(&b,&x,4);return b;}
int main(){unsigned directed=0;for(uint32_t b:{0u,1u,2u,0x007fffffu,0x00800000u,0x33800000u,0x397fffffu})for(uint32_t sign:{0u,0x80000000u}){float x=fromBits(b|sign);assert(bits(dsp_lab::runtime::tanhReducedFloat(x))==bits(x));assert(bits(std::tanh(x))==bits(x));++directed;}for(float x:{10.f,11.f,16.f,1e10f,std::numeric_limits<float>::max(),std::numeric_limits<float>::infinity()})for(float sign:{-1.f,1.f}){assert(dsp_lab::runtime::tanhReducedFloat(sign*x)==sign);assert(std::tanh(sign*x)==sign);++directed;}assert(std::isnan(dsp_lab::runtime::tanhReducedFloat(std::numeric_limits<float>::quiet_NaN())));++directed;float maxe=0;uint32_t rng=37;unsigned finite=0;for(unsigned i=0;i<1000000;++i){rng=rng*1664525u+1013904223u;float x=fromBits(rng);if(!std::isfinite(x))continue;float y=dsp_lab::runtime::tanhReducedFloat(x);assert(std::isfinite(y)&&std::abs(y)<=1.f);maxe=std::max(maxe,std::abs(y-std::tanh(x)));++finite;}printf("%u %u %.12g\n",directed,finite,maxe);}
'''.replace('#include <cassert>','#include <cassert>\n#include <initializer_list>\n#include <algorithm>'))
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-fsanitize=address,undefined','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(SHARED/'src/dsp_lab/include'),str(test),'-o',str(OUT/'contracts')]
subprocess.run(cmd,check=True,capture_output=True);v=subprocess.check_output([str(OUT/'contracts')],text=True).split()
x=json.loads((HERE/'result.json').read_text());x['contracts']={'directed_checks':int(v[0]),'finite_random_bit_checks':int(v[1]),'random_bit_max_abs_error':float(v[2]),'sanitizers':'ASAN+UBSAN pass','scope':'native sampled plus directed tiny/subnormal/zero-sign/plateau/NaN/Inf'};x['commands'].append(cmd)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[];original=[]
for name in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 a,controls=recipe.workload(name,48000)
 r,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),a,48000,128,controls,'8x')
 y,t=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'auto.dylib'),a,48000,128,controls,'8x')
 rows.append({'workload':name,'factor':'8x','metrics':study.score(r,y,48000),'trace':t,'input_sha256':hashlib.sha256(a.tobytes()).hexdigest()})
 for factor in ('2x','4x','8x'):
  r,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-stable-island-final/island.dylib')),a,48000,128,controls,factor)
  y,t=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib'),a,48000,128,controls,factor)
  original.append({'workload':name,'factor':factor,'metrics':study.score(r,y,48000),'input_sha256':hashlib.sha256(a.tobytes()).hexdigest()})
x['auto_cases']=rows;x['original_same_topology_cases']=original;x['scalar_results'].update(auto_screens=sum(r['metrics']['screen_pass'] for r in rows),original_screens=sum(r['metrics']['screen_pass'] for r in original))
x['hashes']['contracts_source']=sha256(test);x['hashes']['contracts_binary']=sha256(OUT/'contracts');x['hashes']['qualification_recipe']=sha256(Path(__file__))
x['hashes']['core_unchanged']=sha256(OUT/'src/FatstackCore.h')==sha256(Path('/private/tmp/fatstack-r2-001/src/FatstackCore.h'))
write_json(HERE/'result.json',x)
p=HERE/'dsp-lab.patch';s=p.read_text();s+=''.join(difflib.unified_diff([],test.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(test.relative_to(SHARED))));p.write_text(s)
print(json.dumps({'contracts':x['contracts'],'scalar_results':x['scalar_results']}))
