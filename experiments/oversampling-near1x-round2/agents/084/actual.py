from pathlib import Path
import ctypes,json,sys,hashlib
import numpy as np
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;ROOT=A.parents[3];P=Path('/private/tmp/fatstack-r2-084');sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
lib=Path('/private/tmp/fatstack-r2-003/reference.dylib');dll=ctypes.CDLL(str(lib));dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dll.reference.argtypes=[dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
def render(x,k,f,s=128,c=.49):
 y=np.empty_like(x);dll.reference(np.ascontiguousarray(x,np.float64),np.ascontiguousarray(k,np.float32),y,len(x),f,s,c);return y.astype(np.float32)
def score(a,b):return study.score(np.ascontiguousarray(a,np.float32),np.ascontiguousarray(b,np.float32),48000)
rows=[];outputs={}
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake','automated']:
 path=Path('/private/tmp/fatstack-r2-085')/(name+'-capture.npy');capture=np.load(path);k=capture[:,2].astype(np.float32);a=[];b=[];old=[]
 for ch in range(2):
  a.append(render(capture[:,ch],k,64));b.append(render(capture[:,ch],k,128));old.append(render(capture[:,ch],k,64,32,.46))
 a=np.column_stack(a);b=np.column_stack(b);old=np.column_stack(old);gain=np.r_[np.full(128,capture[0,3]),capture[:-128,3]].astype(np.float32)
 rows.append({'name':name,'capture_path':str(path),'capture_sha256':sha256(path),'frames':len(capture),'limiter_input_peak':float(np.max(np.abs(capture[:,:2]))),'knee_min':float(k.min()),'knee_max':float(k.max()),'knee_changes':int(np.count_nonzero(k[1:]!=k[:-1])),'long64_vs128':score(b,a),'weighted_by_analytically_delayed_original_output_gain':score((b*gain[:,None]).astype(np.float32),(a*gain[:,None]).astype(np.float32)),'raw_old32_vs_long128':score(b,old),'analytical96frame_old_vs_long':score(np.pad(b,((0,96),(0,0))),np.pad(old,((96,0),(0,0))))})
 outputs[name+'_long64']=a;outputs[name+'_long128']=b;outputs[name+'_old32']=old
np.savez(P/'actual-complete-records.npz',**outputs)
r=json.loads((A/'result.json').read_text());r['actual_limiter_capture_results']=rows;r['commands'].append('/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'actual.py'));r['hashes'].update(actual_recipe=sha256(A/'actual.py'),actual_records=sha256(P/'actual-complete-records.npz'),capture_source=sha256(ROOT/'experiments/oversampling-near1x-round2/agents/085/capture.cpp'));r['actual_raw_records']=str(P/'actual-complete-records.npz');r['limits']=[q for q in r['limits'] if 'not available' not in q];r['limits'].append('Actual085commoncoreobserver streams used, but this qualification compares clipper-level reference convergence only. Upstream compressor alias remains in both; changing gain/activity/post handling is not independently qualified. Weighted gain diagnostic is secondary; it does not replace full wrapper output.');r['conclusion']=f"{sum(q['long64_vs128']['screen_pass'] for q in rows)}/{len(rows)} actual captured complete-record long64/128 convergence screens pass, plus4/4 independent fresh dynamic cases. Retain every raw and analytical96frame old/new mismatch; self-consistency does not independently prove dynamicmetadata phase convention or ideal wholeplugin fidelity.";write_json(A/'result.json',r)
print(json.dumps({'actual_passes':sum(q['long64_vs128']['screen_pass'] for q in rows),'cases':len(rows),'rows':[(q['name'],q['long64_vs128']['residual_rms_dbfs'],q['long64_vs128']['residual_peak_dbfs'],q['long64_vs128']['screen_pass'],q['knee_changes']) for q in rows]}))
