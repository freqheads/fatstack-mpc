"""Two prospective policies under the stronger FIR transparency guard; no CPU clocks."""
from pathlib import Path
import sys,subprocess,shutil,json,datetime,hashlib
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=Path('/private/tmp/fatstack-r4-transparency-causal');STAGE=Path('/private/tmp/fatstack-r4-transparency-holds');assert not STAGE.exists();STAGE.mkdir()
DSP=STAGE/'dsp-lab';shutil.copytree(BASE/'dsp-lab',DSP,ignore=shutil.ignore_patterns('.git','build','dist','*.egg-info','__pycache__'))
p=DSP/'src/dsp_lab/include/dsp_lab/runtime_lti_variation_guard.hpp';old=p.read_text();s=old.replace('double relativeBudget,double absoluteBudget)const','double relativeBudget,double absoluteBudget,double referenceFloor=0)const').replace('relativeBudget<0||absoluteBudget<0)','relativeBudget<0||absoluteBudget<0||!std::isfinite(referenceFloor)||referenceFloor<0)').replace('bound<=relativeBudget*s.peak','bound<=relativeBudget*std::max(s.peak,referenceFloor)');assert s!=old;p.write_text(s);(HERE/'runtime_lti_variation_guard_noise.hpp').write_text(s)
contract='''# Numerical reference floor and support-derived hold policies

These new policies follow the causal transparency prototype; previous source/results remain unchanged. The relative2.5e-4 and absolute2e-5 controller budgets retain their values, but the new optional reference floor explicitly relaxes the relative guard at extremely small levels: errorBound≤relativeBudget*max(peak,referenceFloor), still bounded by absoluteBudget. It is not the same predicate as the earlier relative-only guard. No primary output acceptance threshold changes.

The private shared `allows(summary,relativeBudget,absoluteBudget,referenceFloor=0)` API validates the optional floor as finite/nonnegative. Default0 preserves previous behavior. The consumer supplies floor1e-6 in pre-limiter Float amplitude units; below that reference, the maximum allowed model error is2.5e-10. This aims to keep callback-local numerical floors from forcing the high-rate path. These are engineering units, not hearing thresholds or a formal full-control/IEEE guarantee. Caller-readonly models, ownership, reset, allocation and rounding assumptions are unchanged.

Two concrete policies are frozen before output. `long` retains250ms consecutive guard eligibility. `support` requires81 consecutive eligible observations, derived from the existing81-frame detector/knee support, under the stronger linearity+operator guard. Both retain immediate safety upshift,64-frame FIR replay,512-frame fade, all parameter/state mappings and32reported frames. The support policy is one changed eligibility mechanism, not a scan of hold constants. Both evaluate every observation causally; no pooled span shortcut.

The smaller hold might reduce unnecessary high-rate processing after a transient. It may also increase transitions and replay cost. The numerical floor may change tiny startup words. Both require complete fixed-path/1x/prefix and old-tail regressions, fresh locked outputs and final serial CPU measurements; no result is assumed. The unqualified full-chain oracle and hardware/listening limits remain.
'''
(HERE/'noise-holds-contract.md').write_text(contract)
with (DSP/'docs/proposals/lti-variation-guard.md').open('a')as f:f.write('\n\n`allows` additionally accepts `referenceFloor=0` in input-amplitude units. It must be finite and nonnegative; the relative comparison becomes bound≤relativeBudget*max(summary.peak,referenceFloor). Default0 preserves earlier behavior. This optional absolute-reference mechanism requires explicit consumer policy/acceptance; it is not a hearing threshold.\n')
example=DSP/'examples/runtime_lti_variation_guard.cpp';s=example.read_text();s=s.replace('w.push({INFINITY});','w.reset();auto tiny=w.push({1e-12});assert(!m.allows(tiny,2.5e-4,2e-5));assert(m.allows(tiny,2.5e-4,2e-5,1e-6));assert(!m.allows(tiny,2.5e-4,2e-5,-1));\nw.push({INFINITY});');example.write_text(s);(HERE/'noise-holds-example.cpp').write_text(s)
for label in ['long','support']:
 src=STAGE/label/'src';shutil.copytree(BASE/'src',src);p=src/'LimiterIsland.h';original=p.read_text();s=original.replace('relativeTransparencyBudget=2.5e-4,absoluteTransparencyBudget=2e-5;','relativeTransparencyBudget=2.5e-4,absoluteTransparencyBudget=2e-5,numericalReferenceFloor=1e-6;').replace('variation,relativeTransparencyBudget,absoluteTransparencyBudget)','variation,relativeTransparencyBudget,absoluteTransparencyBudget,numericalReferenceFloor)')
 if label=='support':
  assert s.count('safeFrames>=std::uint64_t(sampleRate*.25)')==1;s=s.replace('safeFrames>=std::uint64_t(sampleRate*.25)','safeFrames>=std::uint64_t(81)')
 p.write_text(s);r=subprocess.run(['diff','-u','--label','a/src/LimiterIsland.h','--label','b/src/LimiterIsland.h',str(BASE/'src/LimiterIsland.h'),str(p)],capture_output=True,text=True);(HERE/('noise-hold-'+label+'.patch')).write_text(r.stdout)
r=subprocess.run(['diff','-u','--label','a/src/dsp_lab/include/dsp_lab/runtime_lti_variation_guard.hpp','--label','b/src/dsp_lab/include/dsp_lab/runtime_lti_variation_guard.hpp',str(BASE/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_lti_variation_guard.hpp'),str(DSP/'src/dsp_lab/include/dsp_lab/runtime_lti_variation_guard.hpp')],capture_output=True,text=True);(HERE/'noise-holds-dsp-lab.patch').write_text(r.stdout)
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'objective':'Frozen numerical-floor mechanism and one81-support eligibility policy under causal operator guard. Compare matching fixed output; no changed output acceptance gates.','parent':str(BASE),'source_hashes':{str(p.relative_to(STAGE)):sha256(p)for p in STAGE.rglob('*')if p.is_file()},'policies':['off','sdkdefault'],'holds':['long','support'],'variants':['adaptive','fixed'],'engineering_policy':{'relative':2.5e-4,'absolute':2e-5,'reference_floor':1e-6,'low_level_allowance':2.5e-10,'holds':{'long':'250ms','support':'81consecutive eligible observations'}},'rates':[8000,44100,48000,96000],'blocks':[1,37,128,511],'profiles':['quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot'],'factors':['1x','2x','4x','8x'],'events':True,'old_tail':{'input':'/private/tmp/fatstack-r3-076/8000-color_controls.npy','host':'/private/tmp/fatstack-r3-097/host','policies':['off','sdkdefault'],'blocks':[1,37,128,511],'factors':[1,2,4,8],'events':True,'localization_window':[11592,12000]},'gates':'Unchanged historical study.score, not hearing certification; fixed/selected1x exact words; complete stereo failures retained; no fresh holdout output.'};write_json(HERE/'noise-holds-plan.json',plan)
result={'status':'running','plan_sha256':sha256(HERE/'noise-holds-plan.json'),'commands':[],'cases':[],'tail_cases':[]}
def run(cmd):
 p=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append({'argv':cmd,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr});write_json(HERE/'results/noise-holds.json',result);assert p.returncode==0,p.stderr
try:
 old=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text())
 for label in plan['holds']:
  for variant in plan['variants']:
   for policy in plan['policies']:
    cmd=next(c for c in old['commands']if '-dynamiclib'in c and c[-1]=='/private/tmp/fatstack-r3-post-balanced/'+variant+'.dylib');cmd=[v.replace('/private/tmp/fatstack-r3-post-balanced/src',str(STAGE/label/'src')).replace('/private/tmp/fatstack-r3-post-balanced/dsp-lab',str(DSP))for v in cmd];cmd[cmd.index('-o')+1]=str(STAGE/label/(variant+'-'+policy+'.dylib'))
    if policy=='sdkdefault':cmd=[v for v in cmd if v not in ['-ffp-contract=off','-fno-fast-math']]
    run(cmd)
 for policy in plan['policies']:
  cmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(DSP/'src/dsp_lab/include'),*(['-ffp-contract=off','-fno-fast-math']if policy=='off'else[]),str(example),'-o',str(STAGE/('example-'+policy))];run(cmd);run([str(STAGE/('example-'+policy))])
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
 for policy in plan['policies']:
  for rate in plan['rates']:
   for profile in plan['profiles']:
    x,controls=recipe.workload('busy_transients'if profile=='mono_hot'else profile,rate)
    if profile=='mono_hot':x[:,1]=x[:,0]
    for block in plan['blocks']:
     for factor in plan['factors']:
      ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r4-001')/policy/'fixed.dylib'),x,rate,block,controls,factor,True)
      for label in plan['holds']:
       for variant in plan['variants']:
        y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=STAGE/label/(variant+'-'+policy+'.dylib')),x,rate,block,controls,factor,True)
        result['cases'].append({'hold':label,'variant':variant,'policy':policy,'rate':rate,'profile':profile,'block':block,'factor':factor,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'hashes':{'fixed_control':hashlib.sha256(ref.tobytes()).hexdigest(),'candidate':hashlib.sha256(y.tobytes()).hexdigest()},'metrics':study.score(ref,y,rate),'trace':trace})
    write_json(HERE/'results/noise-holds.json',result)
   print(policy,rate,len(result['cases']),flush=True)
 from dsp_lab.hosts import render_float32
 from dsp_lab.workspace import audio_workspace
 x=np.load(plan['old_tail']['input'])
 with audio_workspace()as work:
  for policy in plan['policies']:
   for block in plan['blocks']:
    for factor in plan['old_tail']['factors']:
     common=['8000',str(block),str(int(np.log2(factor))),'1',str(len(x)),str(work/'trace.json'),'0'];ref=render_float32([plan['old_tail']['host'],str(Path('/private/tmp/fatstack-r4-001')/policy/'fixed.dylib'),*common],x)
     for label in plan['holds']:
      y=render_float32([plan['old_tail']['host'],str(STAGE/label/('adaptive-'+policy+'.dylib')),*common],x);lo,hi=plan['old_tail']['localization_window'];result['tail_cases'].append({'hold':label,'policy':policy,'block':block,'factor':factor,'metrics':study.score(ref,y,8000),'tail_unequal_words':int(np.count_nonzero(ref[lo:hi].view(np.uint32)!=y[lo:hi].view(np.uint32))),'hashes':{'control':hashlib.sha256(ref.tobytes()).hexdigest(),'candidate':hashlib.sha256(y.tobytes()).hexdigest()}})
 result['summary']={label:{variant:{'cases':sum(r['hold']==label and r['variant']==variant for r in result['cases']),'exact':sum(r['hold']==label and r['variant']==variant and r['metrics']['unequal_float_words']==0 for r in result['cases']),'screen_pass':sum(r['hold']==label and r['variant']==variant and r['metrics']['screen_pass']for r in result['cases'])}for variant in plan['variants']}for label in plan['holds']};result['summary']['tail']={label:{'cases':sum(r['hold']==label for r in result['tail_cases']),'screen_pass':sum(r['hold']==label and r['metrics']['screen_pass']for r in result['tail_cases']),'tail_word_exact':sum(r['hold']==label and r['tail_unequal_words']==0 for r in result['tail_cases'])}for label in plan['holds']};result['status']='complete';result['libraries']={str(p.relative_to(STAGE)):sha256(p)for p in STAGE.rglob('*.dylib')}
except Exception as e:result['status']='failed';result['error']=str(e);raise
finally:write_json(HERE/'results/noise-holds.json',result)
print(result.get('summary'),flush=True)
