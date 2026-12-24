"""Independent whole-wrapper regression of root correction, without rebuilding it."""
import hashlib,json,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
TMP=Path('/private/tmp/fatstack-r3-073');TMP.mkdir(exist_ok=True)
tempfile.tempdir=str(TMP)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
candidate=Path('/private/tmp/fatstack-r3-corrected-residual-v2/auto.dylib')
reference=Path('/private/tmp/fatstack-r2-uniform-clip/auto.dylib')
prior=json.loads((ROOT/'experiments/oversampling-near1x-round2/agents/002/result.json').read_text())
rows=[];commands=[];rate=48000;n=36000;t=signals.time_axis(rate,n)
for name in ('quiet997','quiet20000','quiet22500','hot_bass','hot_high','hot_twotone','hot_noise','alternating'):
    controls=[0,0,-18] if name.startswith('quiet') else [70,60,0]
    if name.startswith('quiet'):v=signals.tone(t,float(name[5:]),.03)
    elif name=='hot_bass':v=signals.tone(t,127.337,.5)
    elif name=='hot_high':v=signals.tone(t,9973.117,.5)
    elif name=='hot_twotone':v=signals.tone(t,707.331,.3)+signals.tone(t,10501.331,.3)
    elif name=='hot_noise':v=signals.normal_noise(.20,n,seed=20002)*np.exp(-np.remainder(t,.137)/.03)
    else:v=.5*np.where(np.arange(n)%2,1.,-1.)
    v[t<.04]=0;v[t>.62]=0
    x=signals.stereo(v,-v*.37).astype('<f4');ih=hashlib.sha256(x.tobytes()).hexdigest()
    assert all(r['input_sha256']==ih for r in prior['cases'] if r['probe']==name)
    (TMP/(name+'-input.f32')).write_bytes(x.tobytes())
    for block in (37,511):
        for factor in ('4x','8x'):
            outputs=[];traces=[];hashes=[]
            for tag,plugin in [('reference',reference),('candidate',candidate)]:
                args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=plugin)
                commands.append(study.command(args,'render',rate,block,controls,factor,False,n))
                y,tr=study.render(args,x,rate,block,controls,factor)
                p=TMP/(name+'-'+str(block)+'-'+factor+'-'+tag+'.f32');p.write_bytes(y.tobytes())
                outputs.append(y);traces.append(tr);hashes.append(sha256(p))
            rows.append({'probe':name,'rate':rate,'block':block,'factor':factor,'controls':controls,'input_sha256':ih,'raw_output_sha256':dict(zip(('reference','candidate'),hashes)),'metrics':study.score(*outputs,rate),'candidate_peak':float(np.max(np.abs(outputs[1]))),'reference_peak':float(np.max(np.abs(outputs[0]))),'trace':traces[1]})
    print(name,flush=True)
failures=[r for r in rows if not r['metrics']['screen_pass']]
sources=[Path(__file__),ROOT/'experiments/adaptive-oversampling/run_study.py',ROOT/'experiments/oversampling-near1x-round2/agents/002/run.py',ROOT/'experiments/oversampling-fidelity-round3/coordinator/corrected_residual.py',Path('/private/tmp/fatstack-r3-corrected-residual-v2/src/LimiterIsland.h')]
shared=Path('/private/tmp/fatstack-r3-corrected-residual-v2/dsp-lab/src/dsp_lab/include')
result={'worker_id':'073','question':'Independently falsify root residual-delta LTI correction using prior002 hostile clipping/passband witnesses','kind':'independent_falsification','status':'falsified_samefactor_preservation' if failures else 'bounded_screens_pass','method':'Unmodified built root-v2 full wrapper versus unmodified uniform current fixed-factor wrapper; exact prior002 stereo input hashes, complete36000frames with startup and silence/tail, selected4/8, callbacks37/511, no events/fitting/normalization/delay alignment. Existing study.score thresholds unchanged. Fresh host process each render.','commands':commands,'source_hashes':{str(p):sha256(p)for p in sources},'binary_hashes':{str(p):sha256(p)for p in [candidate,reference,Path('/private/tmp/fatstack-stable-island-final/host')]},'shared_dependency_hashes':{str(p.relative_to(shared)):sha256(p)for p in sorted(shared.rglob('*'))if p.is_file()},'scalar_metrics':{'cases':len(rows),'failures':len(failures),'passes':len(rows)-len(failures),'worst_residual_peak_dbfs':max(r['metrics']['residual_peak_dbfs']for r in rows),'max_candidate_peak':max(r['candidate_peak']for r in rows)},'cases':rows,'failures':failures,'conclusion':'LTI compensation cannot replace missing factor-dependent nonlinear residual. Actual root candidate evaluated without implementation changes; adverse samefactor records remain explicit. Linear response restoration alone is insufficient qualification.','limitations':['No independent ideal-fidelity oracle, CPU timing, hardware or listening acceptance.','48k native only; no automation/reset reuse or ceilings transitions exercised.','Prior002 fixtures and root artifacts reused; this is independent evaluation, not independent candidate implementation.','Samefactor preservation screen does not establish quality improvement over1x.','Root correction can remove raw delayed-HF leakage while retaining old interpolation-filter passband bias and lower-factor nonlinear aliases.','No claim about subsequent same-factor sparse residual candidates036/042/043.'],'runnable_artifact':str(Path(__file__)),'raw_artifact_path':str(TMP)}
write_json(HERE/'result.json',result)
print(result['scalar_metrics'])
