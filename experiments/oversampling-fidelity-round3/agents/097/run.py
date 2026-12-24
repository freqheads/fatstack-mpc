"""Frozen FATSTACK076 complete-record holdout; no clocks or candidate mutation."""
import json,pathlib,hashlib,sys,importlib.util,subprocess,collections,math
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.waveform import compare
from dsp_lab.metrics import rms,db
H=pathlib.Path(__file__).resolve().parent;P=H.parents[1];T=pathlib.Path('/private/tmp/fatstack-r3-097');RAW=T/'records';RAW.mkdir(exist_ok=True)
L=json.loads((H/'LOCK.json').read_text());HL=json.loads((H/'HOST-LOCK.json').read_text());M=json.loads((P/'agents/076/manifest.json').read_text());PLAN=json.loads((P/'agents/076/plan.json').read_text())
for path,d in {**L['file_sha256'],**HL['files']}.items():
 if sha256(path)!=d:raise RuntimeError('Frozen identity changed: '+path)
assert len(M['cases'])==30 and len(L['candidates'])==24
write_json(H/'EXECUTION.json',{'authorization':'Coordinator explicit GO after parent notified both exact locks','LOCK_sha256':sha256(H/'LOCK.json'),'HOST_LOCK_sha256':sha256(H/'HOST-LOCK.json'),'recipe_sha256':sha256(__file__),'criteria':'Unchanged study engineering gates RMS<=-70dBFS,peak<=-45dBFS,worst nonoverlapping10ms<=-55dBFS,SNR>=60 unless reference RMS<=-80. No fit/normalization/trimming. New response versus old target separate.','quality_acceptance':'Inconclusive without full-chain reference qualified per case. Fixed8 comparisons are consistency diagnostics only.','raw_directory':str(RAW)})
rows=[];failures=[];outputs=[];counts=collections.Counter();commands=T/'commands.jsonl';records=T/'metrics.jsonl';errors=[]
def score(a,b,rate):
 z=compare(a,b,rate);d=b.astype(float)-a.astype(float);width=max(1,round(rate*.01));worst=max(rms(d[i:i+width])for i in range(0,len(a),width));z.update({'residual_peak_dbfs':db(float(np.abs(d).max())),'worst_10ms_residual_rms_dbfs':db(worst),'unequal_float_words':int(np.count_nonzero(a.view(np.uint32)!=b.view(np.uint32))),'channels':[{'rms_error':float(rms(d[:,i])),'peak_error':float(np.abs(d[:,i]).max())}for i in range(2)]});z['screen_pass']=bool(z['residual_rms_dbfs']<=-70 and z['residual_peak_dbfs']<=-45 and z['worst_10ms_residual_rms_dbfs']<=-55 and(z['reference']['rms_dbfs']<=-80 or z['snr_db'] is not None and z['snr_db']>=60));return z
# Existing transport handles dtype/finite/byte-count checks. Plugin argument construction stays local.
spec=importlib.util.spec_from_file_location('locked_hosts','/private/tmp/fatstack-r3-host-errors/dsp-lab/src/dsp_lab/hosts.py');hosts=importlib.util.module_from_spec(spec);spec.loader.exec_module(hosts)
def render(path,c,block,factor,label):
 stem=c['id']+'__'+label+'__b'+str(block)+'__f'+str(factor);dest=RAW/(stem+'.f32');trace=RAW/(stem+'.json');cmd=[str(T/'host'),str(path),str(c['sample_rate']),str(block),str(factor),str(int(c['kind']=='color_controls')),str(c['frames']),str(trace),'0'];
 with commands.open('a')as out:out.write(json.dumps({'id':stem,'command':cmd,'input_sha256':c['file_sha256']})+'\n')
 try:y=hosts.render_float32(cmd,x,capture_stderr=True)
 except Exception as e:
  error={'id':stem,'exception':repr(e),'stderr':getattr(e,'stderr',b'').decode(errors='replace')if getattr(e,'stderr',None) else None};errors.append(error);write_json(H/'errors.json',errors);raise
 dest.write_bytes(y.tobytes());record={'id':stem,'path':str(dest),'sha256':sha256(dest),'trace_path':str(trace),'trace_sha256':sha256(trace),'shape':list(y.shape),'dtype':'<f4'};outputs.append(record);counts['rendered']+=1;return y

def emit(case,name,block,factor,kind,a,b):
 met=score(a,b,case['sample_rate']);r={'case':case['id'],'candidate':name,'callback_frames':block,'factor':2**factor,'comparison':kind,'metrics':met};counts[kind+':records']+=1;counts[kind+':passes']+=met['screen_pass'];
 if not met['screen_pass']:failures.append(r)
 with records.open('a')as out:out.write(json.dumps(r,allow_nan=False)+'\n')

try:
 for ci,c in enumerate(M['cases']):
  x=np.load(c['path']);assert sha256(c['path'])==c['file_sha256']
  for block in PLAN['callback_frames']:
   released=render('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib',c,block,0,'released')
   for name in L['candidate_names']:
    libs={r['mode']:r['binary']for r in L['candidates']if r['candidate']==name};ys={}
    for mode in ['default','fixed','adaptive']:
     for factor in range(4):ys[mode,factor]=render(libs[mode],c,block,factor,name+'-'+mode)
    for factor in range(4):
     emit(c,name,block,factor,'adaptive_vs_kernel_matched_fixed',ys['fixed',factor],ys['adaptive',factor]);emit(c,name,block,factor,'fixed_new_response_vs_legacy_default',ys['default',factor],ys['fixed',factor]);emit(c,name,block,factor,'adaptive_vs_released1x_response_diagnostic',released,ys['adaptive',factor]);emit(c,name,block,factor,'adaptive_vs_kernel_fixed8_consistency_only',ys['fixed',3],ys['adaptive',factor])
    emit(c,name,block,0,'default1x_vs_released1x',released,ys['default',0]);emit(c,name,block,0,'adaptive1x_vs_released1x',released,ys['adaptive',0])
  write_json(H/'progress.json',{'completed_input_cases':ci+1,'total_input_cases':30,'counts':dict(counts),'failures_retained':len(failures),'raw_records':len(outputs)});print(c['id'],dict(counts),flush=True)
except BaseException as e:
 write_json(H/'partial-result.json',{'status':'execution_failed','error':repr(e),'counts':dict(counts),'failures':failures,'errors':errors});raise
finally:
 write_json(T/'output-manifest.json',outputs)
write_json(H/'failures.json',failures)
result={'worker_id':'097','question':'Do immutable final eight candidates pass prospective frozen076 complete stereo holdouts?','kind':'prospective holdout replication after source/binary/input/host locks','status':'complete_with_failures_and_unqualified_fidelity_reference','method':'All30 frozen inputs;8candidates;3native modes;4factors;4callbacks;released1x baseline. Exact physical controls/readback and Color event boundaries; complete startup/stereo/events/silence/tails; fresh instance every record. No fit, delay compensation, normalization or trimming.','commands':str(commands),'source_binary_input_shared_dependency_hashes':{'LOCK':sha256(H/'LOCK.json'),'HOST_LOCK':sha256(H/'HOST-LOCK.json'),'execution_recipe':sha256(__file__),'manifest076':sha256(P/'agents/076/manifest.json'),'plan076':sha256(P/'agents/076/plan.json'),'output_manifest':sha256(T/'output-manifest.json'),'metrics':sha256(records)},'scalar_metrics':dict(counts),'full_failures':'failures.json','raw_metrics':str(records),'raw_records_manifest':str(T/'output-manifest.json'),'conclusion':'All prospective comparisons retained; same-kernel preservation and legacy-target response diagnostics are separate. No per-case qualified full-chain oracle exists, so quality-over1x fidelity acceptance is inconclusive, never passed by proxy.','limitations':['No CPU clocks, listening, actual MPC execution, production or dependency changes.','Existing historical source/compiler-to-binary closure gaps in094 remain.','Arbitrary fullband/noisy/transient cases do not identify passband phase or separate aliased energy from desired harmonics without a qualified nonlinear full-chain reference. These required fidelity dimensions remain unqualified rather than fabricated from FFT bins.','Transient full-record residuals retained; existing screen thresholds unchanged.','No delay fit or analytical compensation used. Reported32-frame delay asserted for each record; phase-derived latency acceptance is separate096 task.'],'artifact':str(T/'output-manifest.json')}
write_json(H/'result.json',result)
(H/'README.md').write_text('# Frozen076 prospective holdout\n\nEight locked candidates were evaluated unchanged on all30 frozen complete stereo input cases, allfour selected factors andfour callback sizes, with allthree native library modes and released1x. Controls and exact sample-index Color steps were read back by the private plugin-specific host. Complete outputs, traces, commands and metrics remain in `/private/tmp/fatstack-r3-097`; their hashes and all failed comparisons are retained.\n\nSame-kernel engineering screens do not establish fidelity over1x. Intentional new-filter responses versus legacy defaults are explicitly labeled separately. The frozen plan assumes no qualified full-chain reference; passband/phase/alias/convergence acceptance and the directional fidelity-over1x criterion therefore remain inconclusive, never passes. No tuning, fitted alignment, normalization, trimming, CPU, listening or hardware claim.\n')
print(json.dumps(result['scalar_metrics']),flush=True)
