from pathlib import Path
import shutil,json,subprocess,difflib,hashlib
ROOT=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc')
OUT=ROOT/'experiments/oversampling-efficiency-round4/agents/053'
S=Path('/private/tmp/fatstack-r4-053'); S.mkdir(exist_ok=False)
P=Path('/private/tmp/fatstack-r3-post-balanced')
shutil.copytree(P/'src',S/'src');shutil.copytree(P/'dsp-lab',S/'dsp-lab',ignore=shutil.ignore_patterns('__pycache__','build','dist','*.egg-info'))
header='''#pragma once
#include <cstring>
#include <cstdint>
namespace dsp_lab { namespace runtime {
// Caller owns synchronization and supplies complete dependency key.
template<class Value> class ScalarValueCache {
 bool valid_=false; std::uint32_t key_=0; Value value_{};
public:
 void invalidate() noexcept { valid_=false; }
 template<class Compute> Value get(float key,Compute compute) {
  std::uint32_t bits; std::memcpy(&bits,&key,sizeof bits);
  if(!valid_ || bits!=key_) { value_=compute(key);key_=bits;valid_=true; }
  return value_;
 }
}; }}
'''
h=S/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_scalar_value_cache.hpp';h.write_text(header)
doc='''# ScalarValueCache<Value>\n\nPrivate proposal. get(float key, Compute compute) memoizes one value by exact Float bit key. Caller provides every dependency through this key; unsuitable for time-dependent/smoothed values. Compute accepts the original Float and returns Value without precision conversion. invalidate() discards validity; construction starts invalid. Caller owns synchronization; no atomics, allocation, exception handling or latency. A throwing Compute leaves previous validity/key untouched. No audio state or smoothing trajectory is cached. Signed zeros and NaN payloads remain distinct. Example: ScalarValueCache<double> c; c.get(0.f, [](float db){return std::pow(10., double(db)/20.);});\n\nThe Fatstack consumer caches only db(safe(0)), never outputLevel or rendered samples. Re-reading safe(0) per reset/block catches SDK direct state loading and normalized automation without relying on parameterChanged notifications. Preset selection preserves Output.\n'''
(S/'dsp-lab/docs/SCALAR_VALUE_CACHE.md').write_text(doc)
patch=''.join(difflib.unified_diff([],header.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/runtime_scalar_value_cache.hpp'))+''.join(difflib.unified_diff([],doc.splitlines(True),fromfile='/dev/null',tofile='b/docs/SCALAR_VALUE_CACHE.md'))
(OUT/'dsp-lab.patch').write_text(patch)
f=S/'src/Fatstack.cpp'; original=f.read_text()
extra='''
#if CACHE_MODE
#include <dsp_lab/runtime_scalar_value_cache.hpp>
#endif
'''
s=extra+original
s=s.replace('db(safe(0))','cachedOutput(safe(0))')
pos='    float safe(int index) const'
function='''    double cachedOutput(float key) {
#if CACHE_MODE == 1
        return trimCache.get(key, [](float v){return db(v);});
#elif CACHE_MODE == 2
        return trimCache.get(0.f, [key](float){return db(key);});
#else
        return db(key);
#endif
    }
#if CACHE_MODE
    dsp_lab::runtime::ScalarValueCache<double> trimCache;
#endif
'''
s=s.replace(pos,function+pos);f.write_text(s)
(OUT/'wrapper.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='a/src/Fatstack.cpp',tofile='b/src/Fatstack.cpp')))
probe=r'''
#include "src/Fatstack.cpp"
#include <cassert>
#include <cstdio>
int main(){
 FatstackSkin p;p.prepare(48000,37);assert(p.numParams()==17);
 p.setNormalised(0,2.f/3.f);assert(p.get(0)==0.f);
 auto fresh=p.internalSaveState();auto old=fresh;old.resize(old.size()-6);for(size_t i=old.size()-4;i<old.size();++i)old[i]=0;
 float l[37],r[37],ol[37],orr[37];const float* in[]={l,r};float* out[]={ol,orr};mpc::ProcessContext c;c.inputs=in;c.outputs=out;c.numInputs=c.numOutputs=2;c.numFrames=37;
 for(int b=0;b<96;++b){
  if(b==8)p.setNormalised(0,0.f);
  if(b==16)p.setNormalised(0,1.f);
  if(b==24){p.selectFactoryProgram(1);assert(p.get(0)==12.f);}
  if(b==32){assert(p.stageChunk(old.data(),old.size()));assert(p.internalLoadState(old.data(),old.size()));p.reset();assert(p.get(0)==0.f);}
  if(b==40)p.set(0,-6.f);
  if(b==48){assert(p.stageChunk(fresh.data(),fresh.size()));assert(p.internalLoadState(fresh.data(),fresh.size()));p.reset();}
  if(b==56){p.set(0,-24.f);p.reset();}
  if(b==64)p.setNormalised(0,2.f/3.f);
  for(int n=0;n<37;++n){l[n]=b>=72?0.f:float(.13*std::sin((37*b+n)*.137));r[n]=b>=72?0.f:float(.11*std::cos((37*b+n)*.113));}
  p.process(c);fwrite(ol,sizeof(float),37,stdout);fwrite(orr,sizeof(float),37,stdout);
 }
}
'''
(S/'probe.cpp').write_text(probe);(OUT/'probe.cpp').write_text(probe)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
commands=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text())['commands']
base=next(c for c in commands if any(str(v).endswith('/sdk-test.cpp') for v in c))
base=[x.replace(str(P),str(S)) for x in base]
base[base.index(str(S/'sdk-test.cpp'))]=str(S/'probe.cpp')
# Keep corrected adaptive CMSIS configuration from actual test recipe.
plan={'worker':'053','objective':'Exact control target caching with preset/automation/valid legacy state invalidation; stale-cache negative','source_hashes':{str(p.relative_to(S)):sha(p) for p in (S/'src').glob('*') if p.is_file()},'header_sha256':sha(h),'probe_sha256':sha(S/'probe.cpp'),'policies':['contraction-off','SDK-default-native'],'modes':[0,1,2],'frames_per_run':3552,'channels':2}
(OUT/'plan.json').write_text(json.dumps(plan,indent=2))
result={'plan_sha256':sha(OUT/'plan.json'),'commands':[],'comparisons':[],'failures':[],'limits':['Control/output cache only; no CPU clocks or speed claim.','No MPC ARM execution, listening or hardware validation.','Bounded 48kHz/37-frame full-wrapper cohort; not full production acceptance.','Same-policy comparisons only; existing core pragma still constrains contraction.','Private source stage required; no production edits or pin upgrades.']}
for policy in plan['policies']:
 outputs={}
 for mode in [0,1,2]:
  cmd=list(base);cmd[cmd.index('-o')+1]=str(S/('probe-'+policy+str(mode)));cmd.insert(1,'-DCACHE_MODE='+str(mode))
  if policy=='SDK-default-native':cmd=[x for x in cmd if x not in ['-ffp-contract=off','-fno-fast-math']]
  cp=subprocess.run(cmd,capture_output=True);result['commands'].append({'argv':cmd,'exit':cp.returncode,'stderr':cp.stderr.decode()})
  if cp.returncode:result['failures'].append({'policy':policy,'mode':mode,'compile':True});continue
  run=subprocess.run([cmd[cmd.index('-o')+1]],capture_output=True);outputs[mode]=run.stdout
  result['commands'].append({'argv':[cmd[cmd.index('-o')+1]],'exit':run.returncode,'stderr':run.stderr.decode(),'output_sha256':hashlib.sha256(run.stdout).hexdigest(),'output_bytes':len(run.stdout)})
  if run.returncode:result['failures'].append({'policy':policy,'mode':mode,'run':True})
 if len(outputs)==3:
  for mode in [1,2]:
   a,b=outputs[0],outputs[mode]; unequal=sum(a[i:i+4]!=b[i:i+4] for i in range(0,min(len(a),len(b)),4));result['comparisons'].append({'policy':policy,'candidate_mode':mode,'words':len(a)//4,'unequal_words':unequal,'expected': 'exact' if mode==1 else 'stale-cache detected','passed':len(a)==len(b) and (unequal==0 if mode==1 else unequal>0)})
result['hashes']={str(p.relative_to(OUT)):sha(p) for p in OUT.iterdir() if p.is_file()};result['no_jobs']=True
(OUT/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps({'comparisons':result['comparisons'],'failures':result['failures']}))
