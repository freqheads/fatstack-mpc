from pathlib import Path
import shutil,json,subprocess,sys,datetime,hashlib
ROOT=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc')
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
from dsp_lab.provenance import sha256,write_json
BASE=Path('/private/tmp/fatstack-r3-post-balanced');STAGE=Path('/private/tmp/fatstack-r4-native-cache-retry');OUT=ROOT/'experiments/oversampling-efficiency-round4/coordinator'
assert not STAGE.exists()
STAGE.mkdir();shutil.copytree(BASE/'src',STAGE/'src');shutil.copytree(BASE/'dsp-lab',STAGE/'dsp-lab',ignore=shutil.ignore_patterns('.git','build','dist','__pycache__','*.egg-info'))
def edit(name,a,b):
 p=STAGE/'src'/name;s=p.read_text();assert a in s,(name,a);p.write_text(s.replace(a,b))
edit('FatstackCore.h','    void setLimiterObserver(LimiterObserver observer,void* state) {','    void requireNativeLimiterOutput(bool enabled) { nativeLimiterOutput=enabled; }\n    void setLimiterObserver(LimiterObserver observer,void* state) {')
edit('FatstackCore.h','limiterObserver && std::abs(a[ch][n])','limiterObserver && !nativeLimiterOutput && std::abs(a[ch][n])')
edit('FatstackCore.h','    LimiterObserver limiterObserver=nullptr;','    bool nativeLimiterOutput=false;\n    LimiterObserver limiterObserver=nullptr;')
edit('LimiterIsland.h','bool active=false,post=false;','bool active=false,post=false,nativeValid=false;')
edit('LimiterIsland.h','    bool initialLinearPermit=true;','    bool nativeInputValid=false;\n    bool initialLinearPermit=true;')
edit('LimiterIsland.h','        if(selected==0 || selected>=4){','        if(selected==0 || selected>=4){\n            if(delayed.nativeValid)return delayed.legacy[channel];')
edit('LimiterIsland.h','public:\n    void reserve','public:\n    bool wantsNativeOutput() const {return mode==0 || mode>=4 || (remaining && (previous==0 || previous>=4));}\n    void setNativeInputValid(bool valid){nativeInputValid=valid;}\n    void reserve')
edit('LimiterIsland.h','f.active=active;f.post=post;','f.active=active;f.post=post;f.nativeValid=nativeInputValid;')
edit('Fatstack.cpp','            island.begin(desired);','            island.begin(desired);\n            const bool actualNative=island.wantsNativeOutput();\n            commonCore.requireNativeLimiterOutput(actualNative);island.setNativeInputValid(actualNative);')
(OUT/'native-cache.patch').write_text('')
for name in ['FatstackCore.h','LimiterIsland.h','Fatstack.cpp']:
 r=subprocess.run(['diff','-u','--label','a/src/'+name,'--label','b/src/'+name,str(BASE/'src'/name),str(STAGE/'src'/name)],capture_output=True,text=True)
 with (OUT/'native-cache.patch').open('a')as f:f.write(r.stdout)
lock={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'objective':'Preserve complete same-policy corrected outputs while reusing actual native Core output; no CPU/fidelity promotion threshold.','stage':str(STAGE),'parent':str(BASE),'source_hashes':{str(p.relative_to(STAGE/'src')):sha256(p)for p in (STAGE/'src').rglob('*')if p.is_file()},'cases':{'rates':[8000,44100,48000,96000],'blocks':[1,37,128,511],'factors':['1x','2x','4x','8x'],'workloads':['quiet_bass','busy_transients','quiet_to_hot','silence_wake'],'events':True,'policies':['off','sdkdefault']},'limits':['unchanged vendor objects; wrapper policy only','known old fidelity failures remain','fixed ceiling per render; dynamic ceiling/reset challenge separate','no clocks during swarm']}
write_json(OUT/'native-cache-plan.json',lock)
result={'status':'running','commands':[],'cases':[],'plan_sha256':sha256(OUT/'native-cache-plan.json')}
write_json(OUT/'results/native-cache.json',result)
def run(cmd):
 p=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append({'argv':cmd,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr});write_json(OUT/'results/native-cache.json',result);assert p.returncode==0,p.stderr
old=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text());cmd=next(c for c in old['commands']if '-dynamiclib'in c and c[-1].endswith('/adaptive.dylib'))
for policy in lock['cases']['policies']:
 cc=[v.replace(str(BASE),str(STAGE))for v in cmd];cc[cc.index('-o')+1]=str(STAGE/(policy+'.dylib'))
 if policy=='sdkdefault':cc=[v for v in cc if v not in ['-ffp-contract=off','-fno-fast-math']]
 run(cc)
print('builds complete',flush=True)
import run_study as study
sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
from types import SimpleNamespace
import numpy as np
try:
 for policy in lock['cases']['policies']:
  for rate in lock['cases']['rates']:
   for name in lock['cases']['workloads']:
    x,controls=recipe.workload(name,rate)
    for block in lock['cases']['blocks']:
     for factor in lock['cases']['factors']:
      ys={}
      for label,plugin in [('control',Path('/private/tmp/fatstack-r4-001')/policy/'adaptive.dylib'),('cache',STAGE/(policy+'.dylib'))]:
       ys[label],_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=plugin),x,rate,block,controls,factor,True)
      result['cases'].append({'policy':policy,'rate':rate,'name':name,'block':block,'factor':factor,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'output_hashes':{k:hashlib.sha256(y.tobytes()).hexdigest()for k,y in ys.items()},'score':study.score(ys['control'],ys['cache'],rate)})
    write_json(OUT/'results/native-cache.json',result)
   print(policy,rate,len(result['cases']),flush=True)
 result['status']='complete';result['summary']={'cases':len(result['cases']),'word_exact':sum(r['score']['unequal_float_words']==0 for r in result['cases'])};result['libraries']={p.name:sha256(p)for p in STAGE.glob('*.dylib')}
finally:write_json(OUT/'results/native-cache.json',result)
print(result.get('summary'),flush=True)
