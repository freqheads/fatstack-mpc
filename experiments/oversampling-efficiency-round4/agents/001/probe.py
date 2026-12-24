"""Fatstack corrected controls; shared build/capture/provenance APIs stay DSP Lab."""
import json,shutil,subprocess,sys,datetime
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];BASE=Path('/private/tmp/fatstack-r3-post-balanced');STAGE=Path('/private/tmp/fatstack-r4-001')
if STAGE.exists():raise SystemExit('Fresh stage required')
STAGE.mkdir();shutil.copytree(BASE/'src',STAGE/'src');shutil.copytree(BASE/'dsp-lab',STAGE/'dsp-lab',ignore=shutil.ignore_patterns('build','dist','*.egg-info','__pycache__','.git'))
old=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text())
commands=[c for c in old['commands'] if '-dynamiclib'in c][:3]
header=(STAGE/'src/LimiterIsland.h').read_text();assert 'const double y=fatstackDynamics::multiply(x,fatstackMath::decibels(-.1f));'in header
lock={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'objective':'Same-policy reproducible controls; cross-policy outputs descriptive only. No numerical fidelity threshold.','policies':{'off':['-ffp-contract=off','-fno-fast-math'],'sdkdefault':'Remove both study-specific switches; retain other O2 native wrapper flags and unchanged linked vendor objects. This is native SDK-default contraction context, not ARM execution.'},'cases':{'workloads':['quiet_bass','busy_transients','quiet_to_hot','silence_wake'],'rate':48000,'block':37,'factor':['1x','8x'],'events':True,'variants':['default','fixed','adaptive']},'source_hashes':{str(p.relative_to(STAGE)):sha256(p)for p in sorted(STAGE.rglob('*'))if p.is_file()},'object_hashes':{v:sha256(Path(v))for c in commands for v in c if v.endswith('.o')},'host_sha256':sha256(Path('/private/tmp/fatstack-stable-island-final/host'))}
write_json(HERE/'LOCK.json',lock)
result={'status':'running','commands':[],'cases':[],'libraries':{},'lock_sha256':sha256(HERE/'LOCK.json'),'limits':['Native default contraction with unchanged prebuilt vendor objects is not a rebuilt SDK-default vendor stack.','No ARM execution, CPU, listening or fidelity-over1x conclusion.','Bounded 48k37 cohort does not close 8k Color or44.1k startup failures.']}
try:
 for policy in ['off','sdkdefault']:
  (STAGE/policy).mkdir()
  for original in commands:
   cmd=[v.replace(str(BASE),str(STAGE))for v in original]
   if policy=='sdkdefault':cmd=[v for v in cmd if v not in ['-ffp-contract=off','-fno-fast-math']]
   dest=STAGE/policy/Path(original[-1]).name;cmd[cmd.index('-o')+1]=str(dest)
   proc=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append({'argv':cmd,'exit':proc.returncode,'stderr':proc.stderr});assert proc.returncode==0,proc.stderr
   result['libraries'][policy+'/'+dest.stem]={'path':str(dest),'sha256':sha256(dest)}
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
 for name in lock['cases']['workloads']:
  x,controls=recipe.workload(name,48000)
  for variant in ['default','fixed','adaptive']:
   for factor in ['1x','8x']:
    ys={}
    for policy in ['old','off','sdkdefault']:
     plugin=(BASE if policy=='old'else STAGE/policy)/(variant+'.dylib')
     ys[policy],_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=plugin),x,48000,37,controls,factor,True)
    row={'workload':name,'variant':variant,'factor':factor,'controls':controls,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'output_hashes':{k:__import__('hashlib').sha256(y.tobytes()).hexdigest()for k,y in ys.items()},'off_vs_retained':study.score(ys['old'],ys['off'],48000),'cross_policy':study.score(ys['off'],ys['sdkdefault'],48000)}
    result['cases'].append(row)
 result['status']='complete';result['summary']={'cases':len(result['cases']),'same_policy_exact':sum(r['off_vs_retained']['unequal_float_words']==0 for r in result['cases']),'cross_policy_exact':sum(r['cross_policy']['unequal_float_words']==0 for r in result['cases'])}
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(HERE/'result.json',result)
print(result['summary'])
