from pathlib import Path
import json,shutil,subprocess,difflib,sys,importlib.util
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent; R=H.parents[3]; O=Path('/private/tmp/fatstack-r2-059');B=Path('/private/tmp/fatstack-r2-041');O.mkdir(exist_ok=True)
shutil.copytree(B/'src',O/'src',dirs_exist_ok=True)
patch=''
for name in ['FatstackCore.h','LimiterIsland.h']:
 p=O/'src'/name;s=p.read_text();t=s
 if name=='FatstackCore.h':
  # Proxy is exact around gate boundary. Large signals remain hot at both gates.
  needle='b[ch][n]=limitAwake?fatstackDynamics::softClip(static_cast<float>(a[ch][n]),p[n].knee):a[ch][n];'
  assert needle in t
  t=t.replace(needle,'''b[ch][n]=limitAwake?(
#ifdef FATSTACK_LIMITER_ISLAND
                    limiterObserver && std::abs(a[ch][n])>IdleGate::threshold*2 ? a[ch][n] :
#endif
                    fatstackDynamics::softClip(static_cast<float>(a[ch][n]),p[n].knee)):a[ch][n];''')
 else:
  needle='if(selected==0)return delayed.legacy[channel];';assert needle in t
  t=t.replace(needle,'''if(selected==0){
            const double clipped=delayed.active?fatstackDynamics::softClip(float(delayed.input[channel]),delayed.knee):delayed.input[channel];
            const double post=delayed.post?fatstackDynamics::multiply(float(clipped),fatstackMath::decibels(-.1f)):clipped;
            return float(post*delayed.gain);
        }''')
 p.write_text(t);patch+=''.join(difflib.unified_diff(s.splitlines(True),t.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
(H/'candidate.patch').write_text(patch)
parent=json.load(open(R/'experiments/oversampling-near1x-round2/agents/041/result.json'))
cmd=[v.replace(str(B)+'/src',str(O)+'/src').replace(str(B)+'/auto.dylib',str(O)+'/auto.dylib') for v in parent['commands'][0]]
subprocess.run(cmd,check=True,capture_output=True)
sdk=O/'sdk-test.cpp';sdk.write_text((B/'sdk-test.cpp').read_text().replace(str(B)+'/src',str(O)+'/src'))
sdkcmd=cmd[:cmd.index(str(O/'src/Fatstack.cpp'))]+[str(sdk)]+[v for v in cmd if v.endswith('.o')]+['-o',str(O/'test')]
subprocess.run(sdkcmd,check=True,capture_output=True);sdkout=subprocess.run([str(O/'test')],capture_output=True,text=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for workload in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(workload,48000)
 for f in ['1x','2x','4x','8x']:
  y,tr=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=O/'auto.dylib'),x,48000,37,controls,f,True)
  z,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=B/'auto.dylib'),x,48000,37,controls,f,True)
  rows.append(dict(workload=workload,factor=f,metrics=study.score(z,y,48000),input_hash=__import__('hashlib').sha256(x.tobytes()).hexdigest()))
res=dict(worker_id='059',question='Avoid redundant base-rate clip when output reconstructed only for actual1x route',kind='experiment',status='tested',method='Private actual CMSIS/SIMD043/mono041 full SDK wrapper. Preserve input/knee/active/post/gain history. Exact tiny-signal waveform below twice IdleGate threshold; large waveform proxy remains hot. Original Float clip/post then Double gain is deferred to selected1x. Complete native ARM64 outputs, no fitting or deletions.',commands=[cmd,sdkcmd],candidate_path=str(O/'auto.dylib'),sdk={'returncode':sdkout.returncode,'stdout':sdkout.stdout,'stderr':sdkout.stderr},scalar_results={'cases':len(rows),'exact_cases':sum(r['metrics']['unequal_float_words']==0 for r in rows),'unequal_words':sum(r['metrics']['unequal_float_words'] for r in rows)},cases=rows,hashes={n:sha256(O/'src'/n) for n in ['FatstackCore.h','LimiterIsland.h']},limits=['No CPU timing, hardware or listening claim.','Gate proxy argument relies on current knee>=.9 and bounded post-gain; not a generic shared-kernel change.','Finite corpus not universal proof; dedicated threshold rounding/nonfinite and parameter AutoGain matrix pending.','Large proxy intermediate may overflow Float where original clip does not; FP exception flag preservation not established.'])
res['hashes'].update(binary=sha256(O/'auto.dylib'),recipe=sha256(Path(__file__)))
write_json(H/'result.json',res);print(res['scalar_results'],res['sdk'])
