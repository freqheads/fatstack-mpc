"""Rebuild same-source fixed-factor controls for the two detector candidates; no clocks."""
from pathlib import Path
from dsp_lab.provenance import sha256,write_json
import sys,subprocess,json,datetime,hashlib
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;STAGE=Path('/private/tmp/fatstack-r4-fixed-controls');assert not STAGE.exists();STAGE.mkdir()
parents={'lived-detector':Path('/private/tmp/fatstack-r4-lived-detector'),'compact-sink':Path('/private/tmp/fatstack-r4-compact-sink')}
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'objective':'Same-source fixed0-3 controls, detector disabled at compiletime, preserve001fixed whole outputs exactly before CPU. No firmwareclaim.','source_hashes':{name:{str(p.relative_to(parent/'src')):sha256(p)for p in (parent/'src').rglob('*')if p.is_file()}for name,parent in parents.items()},'rates':[8000,44100,48000,96000],'blocks':[1,37,128,511],'profiles':['quiet_bass','busy_transients','quiet_to_hot','silence_wake'],'factors':['1x','2x','4x','8x'],'policies':['off','sdkdefault'],'events':True};write_json(HERE/'fixed-controls-plan.json',plan)
result={'status':'running','plan_sha256':sha256(HERE/'fixed-controls-plan.json'),'commands':[],'cases':[]};write_json(HERE/'results/fixed-controls.json',result)
old=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text());basecmd=next(c for c in old['commands']if '-dynamiclib'in c and c[-1]=='/private/tmp/fatstack-r3-post-balanced/fixed.dylib')
for name,parent in parents.items():
 for policy in plan['policies']:
  cmd=[v.replace('/private/tmp/fatstack-r3-post-balanced',str(parent))for v in basecmd];cmd[cmd.index('-o')+1]=str(STAGE/(name+'-'+policy+'.dylib'))
  if policy=='sdkdefault':cmd=[v for v in cmd if v not in ['-ffp-contract=off','-fno-fast-math']]
  p=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append({'argv':cmd,'exit':p.returncode,'stderr':p.stderr});write_json(HERE/'results/fixed-controls.json',result);assert p.returncode==0,p.stderr
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
try:
 for policy in plan['policies']:
  for rate in plan['rates']:
   for profile in plan['profiles']:
    x,controls=recipe.workload(profile,rate)
    for block in plan['blocks']:
     for factor in plan['factors']:
      ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r4-001')/policy/'fixed.dylib'),x,rate,block,controls,factor,True)
      for name in parents:
       y,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=STAGE/(name+'-'+policy+'.dylib')),x,rate,block,controls,factor,True)
       result['cases'].append({'candidate':name,'policy':policy,'rate':rate,'profile':profile,'block':block,'factor':factor,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'output_hashes':{'control':hashlib.sha256(ref.tobytes()).hexdigest(),'candidate':hashlib.sha256(y.tobytes()).hexdigest()},'score':study.score(ref,y,rate)})
    write_json(HERE/'results/fixed-controls.json',result)
   print(policy,rate,len(result['cases']),flush=True)
 result['status']='complete';result['summary']={name:{'cases':sum(c['candidate']==name for c in result['cases']),'exact':sum(c['candidate']==name and c['score']['unequal_float_words']==0 for c in result['cases'])}for name in parents};result['libraries']={p.name:sha256(p)for p in STAGE.glob('*.dylib')}
finally:write_json(HERE/'results/fixed-controls.json',result)
print(result.get('summary'),flush=True)
