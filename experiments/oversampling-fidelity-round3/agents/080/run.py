"""Bounded disagreement witness; the changed-clock whole-chain path is rejected."""
from pathlib import Path
from types import SimpleNamespace
import sys, json, importlib.util, hashlib
import numpy as np
from scipy.signal import firwin, resample_poly
from dsp_lab.provenance import sha256, write_json, toolchain
from dsp_lab.workspace import audio_workspace

A=Path(__file__).resolve().parent; R=A.parents[3]
P=Path('/private/tmp/fatstack-r3-080'); P.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'))
import run_study as study
spec=importlib.util.spec_from_file_location('fixture080',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py')
recipe=importlib.util.module_from_spec(spec); spec.loader.exec_module(recipe)
base=R/'experiments/oversampling-fidelity-round3'
source=Path('/private/tmp/fatstack-r3-final-reference/records.npz')
stored=np.load(source); x,controls=recipe.workload('quiet_bass',48000)
previous=json.loads((base/'coordinator/results/final-reference.json').read_text())
case=next(c for c in previous['cases'] if c['workload']=='quiet_bass')
assert hashlib.sha256(x.tobytes()).hexdigest()==case['input_sha256']
library=Path('/private/tmp/fatstack-r3-071/reference.dylib')
args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=library)
raw={'input':x}; commands=[]; high={}
for factor in (8,16):
    taps=firwin(128*factor+1,.98/factor,window='blackman')
    up=resample_poly(x,factor,1,axis=0,window=taps).astype(np.float32)
    commands.append(study.command(args,'render',48000*factor,128*factor,controls,'1x',False,len(up)))
    y=study.render(args,up,48000*factor,128*factor,controls,'1x')[0]
    raw[f'high{factor}']=y
    raw[f'raw{factor}']=resample_poly(y,1,factor,axis=0,window=taps).astype(np.float32)
    high[factor]=resample_poly(np.pad(y,((32*factor-32,32),(0,0))),1,factor,axis=0,window=taps).astype(np.float32)
    raw[f'analytical32_{factor}']=high[factor]
clip=stored['quiet_bass_reference']; one=stored['quiet_bass_1x']
raw.update(clipper_reference=clip,one=one)
clip_one=study.score(np.pad(clip,((0,96),(0,0))),np.pad(one,((96,0),(0,0))),48000)
rows=[]
for factor in (8,16):
    # Whole-chain references have 32-base delay and 32-base tail; clipper has128.
    whole_one=study.score(high[factor],np.pad(one,((0,32),(0,0))),48000)
    for name in ('guardband','balanced','sparse050'):
        for ceiling in ('2x','4x','8x'):
            y=stored[f'quiet_bass_{name}_{ceiling}']; raw[f'{name}_{ceiling}']=y
            cs=study.score(np.pad(clip,((0,96),(0,0))),np.pad(y,((96,0),(0,0))),48000)
            ws=study.score(high[factor],np.pad(y,((0,32),(0,0))),48000)
            rows.append({'whole_rate_factor':factor,'candidate':name,'ceiling':ceiling,
                         'clipper_score':cs,'whole_chain_score':ws,
                         'clipper_improvement_over1x_db':clip_one['residual_rms_dbfs']-cs['residual_rms_dbfs'],
                         'whole_chain_improvement_over1x_db':whole_one['residual_rms_dbfs']-ws['residual_rms_dbfs']})
    raw[f'whole_vs_clipper_aligned_{factor}']=np.pad(high[factor],((96,0),(0,0)))
convergence=study.score(high[8],high[16],48000)
disagreement={str(f):study.score(np.pad(clip,((0,128),(0,0))),np.pad(high[f],((96,0),(0,0))),48000) for f in (8,16)}
with audio_workspace() as w:
    p=w/'records.npz'; np.savez(p,**raw); (P/'records.npz').write_bytes(p.read_bytes())
sign_disagreements=[v for v in rows if np.sign(v['clipper_improvement_over1x_db'])!=np.sign(v['whole_chain_improvement_over1x_db'])]
result={'worker_id':'080','question':'Do actual current candidate conclusions agree between captured-limiter projection and changed-clock whole-chain rendering?',
 'kind':'bounded_actual_reference_disagreement_falsification','status':'completed_whole_chain_oracle_rejected',
 'method':{'fixture':'Immutable complete quiet_bass stereo record at48k, all startup/events/silence/tails; controls from original fixture; current nine candidate records reused with input hash assertion.',
 'whole_chain':'Existing071 library, ONLY384k wrapper clamps removed; compressor44100-sample and HP/32-active/64chunk clocks remain.8x/16x held controls, callbacks128*factor. No proposed clock correction.',
 'filters':'005/071 Blackman128base support,.98/f cutoff,scipy centered resample_poly. All raw outputs retained.',
 'alignment':'Prospective analytical delay only: wholechain32base, clipper128base, candidates32base. Zero padding retains complete records/tails. No fit,gain,normalization,trimming.',
 'gate':'Existing score gates unchanged: RMS<=-70dBFS,peak<=-45dBFS,worst10ms<=-55dBFS,SNR>=60dB; numerical screens only.'},
 'commands':commands,'hashes':{'script':sha256(A/'run.py'),'raw':sha256(P/'records.npz'),'input':hashlib.sha256(x.tobytes()).hexdigest(),'source_raw':sha256(source),'whole_library':sha256(library),'host':sha256(args.output/'host'),'fixture':sha256(Path(recipe.__file__)),'whole_source':{p.name:sha256(p) for p in sorted((library.parent/'src').glob('*')) if p.is_file()},'candidate_libraries':previous['hashes'],'071_result':sha256(base/'agents/071/result.json'),'070_result':sha256(base/'agents/070/result.json')},
 'shared_dependency':toolchain(),'scalar_metrics':{'candidate_comparisons':len(rows),'improvement_sign_disagreements':len(sign_disagreements),'whole_convergence_screen_pass':convergence['screen_pass'],'whole_convergence_rms_dbfs':convergence['residual_rms_dbfs']},
 'convergence':convergence,'whole_vs_captured_clipper':disagreement,'comparisons':rows,'full_failures':{'convergence':[] if convergence['screen_pass'] else [convergence],'reference_disagreement':{k:v for k,v in disagreement.items() if not v['screen_pass']},'candidate_screens':[v for v in rows if not v['whole_chain_score']['screen_pass'] or not v['clipper_score']['screen_pass']]},
 'conclusion':'Different reference policies give quantitatively different candidate assessments. The whole-chain policy lacks convergence/elapsed-clock qualification and cannot overturn or extend the captured-limiter projection. The projection holds upstream aliases fixed and cannot certify whole-plugin quality. Neither qualifies a universal whole-chain oracle.',
 'limitations':['One complete held-control workload only; not universal ranking evidence.','005 clamp failure and071 remaining clock/cadence failures preserved.070 retimed Double stage pass does not qualify full-chain filters/clocks; Float negative controls failed12 cases.','No new generic mechanism created; installed DSP Lab provenance/workspace reused.','No timing,CPU,listening,hardware,production changes or quality promotion.','Reference filter differences contribute to disagreement; residual is not alias-only.'],
 'artifact_paths':[str(A/'run.py'),str(P/'records.npz')]}
write_json(A/'result.json',result)
print(json.dumps(result['scalar_metrics']))
for v in rows: print(v['whole_rate_factor'],v['candidate'],v['ceiling'],v['clipper_improvement_over1x_db'],v['whole_chain_improvement_over1x_db'])
