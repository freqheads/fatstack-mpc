"""Integrate worker006 witness into corrected Fatstack controller, independently of cache."""
from pathlib import Path
import shutil,json,subprocess,sys,datetime,hashlib
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BASE=Path('/private/tmp/fatstack-r3-post-balanced');STAGE=Path('/private/tmp/fatstack-r4-lived-detector');assert not STAGE.exists();STAGE.mkdir()
shutil.copytree(BASE/'src',STAGE/'src');shutil.copytree(BASE/'dsp-lab',STAGE/'dsp-lab',ignore=shutil.ignore_patterns('.git','build','dist','__pycache__','*.egg-info'))
header='src/dsp_lab/include/dsp_lab/runtime_lived_unsafe_extrema.hpp';shutil.copyfile(Path('/private/tmp/fatstack-r4-006/dsp-lab')/header,STAGE/'dsp-lab'/header)
p=STAGE/'src/LimiterIsland.h';original=p.read_text();s=original.replace('#include <cstring>','#include <cstring>\n#include <dsp_lab/runtime_lived_unsafe_extrema.hpp>')
s=s.replace('    bool queuesDirty=false;','    dsp_lab::runtime::LivedUnsafeExtrema<double,float,81> livedExtrema;\n    bool queuesDirty=false;')
a=s.index('    void rebuildQueues(){');b=s.index('    bool permitsLinear(',a)
s=s[:a]+'    void rebuildQueues(){} // Independent observation ring rebuilds only at expiration.\n'+s[b:]
a=s.index('        rebuildQueues();\n        const double peak=peakWindow.push');b=s.index('        if(!linear)initialLinearPermit=false;',a)
s=s[:a]+'''        const double samplePeak=std::max(std::abs(left),std::abs(right));
        const bool finite=std::isfinite(left)&&std::isfinite(right)&&std::isfinite(kneeValue);
        const bool witness=finite&&samplePeak*interpolationBound>=double(std::min(1.f,kneeValue))*.98;
        const auto extrema=livedExtrema.push(samplePeak,kneeValue,witness,finite);
        const bool linear=finite&&!extrema.forcedNegative&&extrema.high*interpolationBound<double(std::min(1.f,extrema.low))*.98;
'''+s[b:]
s=s.replace('queuesDirty=false;certifiedFrames=rebuilds=0;','livedExtrema.reset();queuesDirty=false;certifiedFrames=rebuilds=0;')
a='safeFrames+=std::uint64_t(fastSpan);certifiedFrames+=std::uint64_t(fastSpan);queuesDirty=true;'
b='''safeFrames+=std::uint64_t(fastSpan);certifiedFrames+=std::uint64_t(fastSpan);
                    for(int i=0;i<fastSpan;++i){const int j=done+i;const double peak=std::max(std::abs(left[j]),std::abs(right[j]));
                        if(!livedExtrema.appendCertified(peak,knees[j]))(void)livedExtrema.push(peak,knees[j],false,true);}'''
assert a in s;s=s.replace(a,b);p.write_text(s)
r=subprocess.run(['diff','-u','--label','a/src/LimiterIsland.h','--label','b/src/LimiterIsland.h',str(BASE/'src/LimiterIsland.h'),str(p)],capture_output=True,text=True);(HERE/'lived-detector.patch').write_text(r.stdout)
lock={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent':str(BASE),'stage':str(STAGE),'objective':'Exact full-controller integration of006 unsafe lifetime with independent observation chronology; noCPUinference.','source_hashes':{str(p.relative_to(STAGE)):sha256(p)for p in STAGE.rglob('*')if p.is_file()},'cases':{'rates':[8000,44100,48000,96000],'blocks':[1,37,128,511],'factors':['1x','2x','4x','8x'],'workloads':['quiet_bass','busy_transients','quiet_to_hot','silence_wake'],'events':True,'policies':['off','sdkdefault']},'limits':['fixed ceiling perrender; live changes/nonfinite challenge separate','no cached Core output composition yet','unchanged vendor objectpolicy']}
write_json(HERE/'lived-detector-plan.json',lock);result={'status':'running','plan_sha256':sha256(HERE/'lived-detector-plan.json'),'commands':[],'cases':[]}
def run(cmd):
 p=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append({'argv':cmd,'exit':p.returncode,'stderr':p.stderr});write_json(HERE/'results/lived-detector.json',result);assert p.returncode==0,p.stderr
old=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text());cmd=next(c for c in old['commands']if '-dynamiclib'in c and c[-1].endswith('/adaptive.dylib'))
for policy in lock['cases']['policies']:
 cc=[v.replace(str(BASE),str(STAGE))for v in cmd];cc[cc.index('-o')+1]=str(STAGE/(policy+'.dylib'))
 if policy=='sdkdefault':cc=[v for v in cc if v not in ['-ffp-contract=off','-fno-fast-math']]
 run(cc)
print('builds complete',flush=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
from types import SimpleNamespace
try:
 for policy in lock['cases']['policies']:
  for rate in lock['cases']['rates']:
   for name in lock['cases']['workloads']:
    x,controls=recipe.workload(name,rate)
    for block in lock['cases']['blocks']:
     for factor in lock['cases']['factors']:
      ys={}
      for label,plugin in [('control',Path('/private/tmp/fatstack-r4-001')/policy/'adaptive.dylib'),('witness',STAGE/(policy+'.dylib'))]:
       ys[label],_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=plugin),x,rate,block,controls,factor,True)
      result['cases'].append({'policy':policy,'rate':rate,'name':name,'block':block,'factor':factor,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'output_hashes':{k:hashlib.sha256(y.tobytes()).hexdigest()for k,y in ys.items()},'score':study.score(ys['control'],ys['witness'],rate)})
    write_json(HERE/'results/lived-detector.json',result)
   print(policy,rate,len(result['cases']),flush=True)
 result['status']='complete';result['summary']={'cases':len(result['cases']),'word_exact':sum(r['score']['unequal_float_words']==0 for r in result['cases'])};result['libraries']={p.name:sha256(p)for p in STAGE.glob('*.dylib')}
finally:write_json(HERE/'results/lived-detector.json',result)
print(result.get('summary'),flush=True)
