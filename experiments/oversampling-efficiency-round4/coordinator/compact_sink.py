"""Integrate worker006 witness into corrected Fatstack controller, independently of cache."""
from pathlib import Path
import shutil,json,subprocess,sys,datetime,hashlib
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BASE=Path('/private/tmp/fatstack-r4-lived-detector');STAGE=Path('/private/tmp/fatstack-r4-compact-sink');assert not STAGE.exists();STAGE.mkdir()
shutil.copytree(BASE/'src',STAGE/'src');shutil.copytree(BASE/'dsp-lab',STAGE/'dsp-lab',ignore=shutil.ignore_patterns('.git','build','dist','__pycache__','*.egg-info'))
header='src/dsp_lab/include/dsp_lab/runtime_planar_output_view.hpp';shutil.copyfile(Path('/private/tmp/fatstack-r4-004/dsp-lab')/header,STAGE/'dsp-lab'/header)
p=STAGE/'src/LimiterIsland.h';original=p.read_text();s=original.replace('#include <cstring>','#include <cstring>\n#include <dsp_lab/runtime_planar_output_view.hpp>')
s=s.replace('    dsp_lab::runtime::MonotonicWindow<double,81> peakWindow;\n','').replace('    dsp_lab::runtime::MonotonicWindow<float,81,std::less_equal<float>> kneeWindow;\n','')
s=s.replace('    bool queuesDirty=false;\n','').replace('    std::uint64_t certifiedFrames=0,rebuilds=0;','    std::uint64_t certifiedFrames=0;')
s=s.replace('void reset(int initial){peakWindow.reset();kneeWindow.reset();','void reset(int initial){')
s=s.replace('livedExtrema.reset();queuesDirty=false;certifiedFrames=rebuilds=0;','livedExtrema.reset();certifiedFrames=0;')
s=s.replace('    std::array<std::vector<float>,2> output;','    std::array<std::vector<float>,2> output;\n    dsp_lab::runtime::PlanarOutputView<float,2> offOutput;')
s=s.replace('    void begin(int selected){','    void bindOffOutput(float*const* destination,int count){if(ceiling==0)offOutput.bind(destination,std::size_t(count));else offOutput.clear();}\n    void begin(int selected){')
s=s.replace('void copy(float*const* destination,int count)const {for','void copy(float*const* destination,int count)const {if(offOutput.valid())return;for')
s=s.replace('output[c][std::size_t(writeOffset+n)]=remaining?','(offOutput.valid()?offOutput.channel(std::size_t(c)):output[c].data())[std::size_t(writeOffset+n)]=remaining?')
p.write_text(s)
p=STAGE/'src/Fatstack.cpp';s=p.read_text();assert 'island.begin(desired);'in s;s=s.replace('island.begin(desired);','island.begin(desired);island.bindOffOutput(mainOutput,count);');p.write_text(s)
(HERE/'compact-sink.patch').write_text('')
for name in ['LimiterIsland.h','Fatstack.cpp']:
 r=subprocess.run(['diff','-u','--label','a/src/'+name,'--label','b/src/'+name,str(BASE/'src'/name),str(STAGE/'src'/name)],capture_output=True,text=True)
 with (HERE/'compact-sink.patch').open('a')as f:f.write(r.stdout)
lock={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent':str(BASE),'stage':str(STAGE),'objective':'Compose006independent detector with004Offoutput sink and remove obsolete detectorstorage; exact full outputs first, noCPUinference.','source_hashes':{str(p.relative_to(STAGE)):sha256(p)for p in STAGE.rglob('*')if p.is_file()},'cases':{'rates':[8000,44100,48000,96000],'blocks':[1,37,128,511],'factors':['1x','2x','4x','8x'],'workloads':['quiet_bass','busy_transients','quiet_to_hot','silence_wake'],'events':True,'policies':['off','sdkdefault']},'limits':['fixed ceiling perrender; live changes/nonfinite challenge separate','no cached Core output composition; live switching challenge remains','unchanged vendor objectpolicy']}
write_json(HERE/'compact-sink-plan.json',lock);result={'status':'running','plan_sha256':sha256(HERE/'compact-sink-plan.json'),'commands':[],'cases':[]}
def run(cmd):
 p=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append({'argv':cmd,'exit':p.returncode,'stderr':p.stderr});write_json(HERE/'results/compact-sink.json',result);assert p.returncode==0,p.stderr
old=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text());cmd=next(c for c in old['commands']if '-dynamiclib'in c and c[-1].endswith('/adaptive.dylib'))
for policy in lock['cases']['policies']:
 cc=[v.replace('/private/tmp/fatstack-r3-post-balanced',str(STAGE))for v in cmd];cc[cc.index('-o')+1]=str(STAGE/(policy+'.dylib'))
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
    write_json(HERE/'results/compact-sink.json',result)
   print(policy,rate,len(result['cases']),flush=True)
 result['status']='complete';result['summary']={'cases':len(result['cases']),'word_exact':sum(r['score']['unequal_float_words']==0 for r in result['cases'])};result['libraries']={p.name:sha256(p)for p in STAGE.glob('*.dylib')}
finally:write_json(HERE/'results/compact-sink.json',result)
print(result.get('summary'),flush=True)
