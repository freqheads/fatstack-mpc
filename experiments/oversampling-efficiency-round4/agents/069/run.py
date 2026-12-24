from pathlib import Path
import json, shutil, subprocess
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent; R=A.parents[3]; T=Path('/private/tmp/fatstack-r4-069'); T.mkdir(exist_ok=False)
B=Path('/private/tmp/fatstack-r3-post-balanced')
shutil.copytree(B/'src',T/'src');shutil.copytree(B/'dsp-lab',T/'dsp-lab');shutil.copy2(A/'probe.cpp',T/'probe.cpp')
old=json.loads((R/'experiments/oversampling-fidelity-round3/agents/095/commands.json').read_text())[0]
cmd=[str(T/'probe.cpp') if x.endswith('/contract.cpp') else x.replace(str(B),str(T)) for x in old]
cmd[cmd.index('-o')+1]=str(T/'probe')
inputs=[A/'probe.cpp',A/'run.py']+list((T/'src').glob('*'))+[Path(x) for x in cmd if x.endswith('.o')]+list((T/'dsp-lab/src/dsp_lab/include').rglob('*.hpp'))
write_json(A/'plan.json',{'cases':48,'ids':['output','gain'],'fields':['plain','normalized','both'],'values':['NaN','+Inf','-Inf','below range','above range','min','max','default'],'audio_process_calls':0,'command':cmd,'hashes':{str(p):sha256(p) for p in inputs if p.is_file()}})
b=subprocess.run(cmd,capture_output=True,text=True,timeout=95);(A/'build.log').write_text(b.stdout+b.stderr)
rows=[]
if b.returncode==0:
 q=subprocess.run([str(T/'probe')],capture_output=True,text=True,timeout=20);(A/'run.log').write_text(q.stdout+q.stderr);rows=[json.loads(x) for x in q.stdout.splitlines()];code=q.returncode
else:code=None
write_json(A/'observations.json',rows)
neg=[r for r in rows if not r['semantic_pair_expected_valid']];valid=[r for r in rows if r['semantic_pair_expected_valid']]
write_json(A/'result.json',{'worker':'069','status':'semantic_gap_reproduced' if len(rows)==48 else 'probe_failed','question':'Nonfinite state semantic validator negative controls','build_exit':b.returncode,'run_exit':code,'scalar_metrics':{'cases':len(rows),'framing_success':sum(r['framing_success'] for r in rows),'semantic_invalid_cases':len(neg),'invalid_restores_accepted':sum(r['restore_success'] for r in neg),'invalid_nonfinite_readbacks':sum(not r['readback_finite'] for r in neg),'valid_controls':len(valid),'valid_controls_accepted':sum(r['restore_success'] for r in valid),'audio_process_calls':0},'commands':[cmd,[str(T/'probe')]],'binary_sha256':sha256(T/'probe') if (T/'probe').exists() else None,'evidence':['plan.json','observations.json','build.log','run.log'],'limits':['Only corrected CMSIS adaptive translation unit, native macOS, same-thread restore/readback.','No audio from invalid state; no crash, DSP recovery, CPU, hardware, fidelity or production claims.','Pair expectation is test-only and checks finite/range properties; it does not check v2 plain/normalized consistency and is not a proposed parser or deployed validator.','No legacy state rejection policy or production change introduced; malformed-ID cases belong to worker070.','Temporary private copied sources are required for executable rebuild; immutable plan hashes retain identities.'],'failures':[] if len(rows)==48 else ['Build/run failed; see logs'],'no_jobs':True})
