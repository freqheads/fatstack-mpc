"""Fatstack-specific follow-up to round4/045; retained captures, no new oracle claim."""
from pathlib import Path
import ctypes, datetime, hashlib, json, sys
import numpy as np
from dsp_lab.provenance import sha256, write_json
from dsp_lab.metrics import rms, db

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
OLD = ROOT/'experiments/oversampling-efficiency-round4/agents/045'
LIB = Path('/private/tmp/fatstack-r4-045/reference.dylib')
CAPLIB = Path('/private/tmp/fatstack-r2-085/capture.dylib')
NAMES = ['quiet_bass', 'busy_transients', 'quiet_to_hot', 'silence_wake', 'automated']
INPUTS = {n: Path('/private/tmp/fatstack-r2-085')/(n+'-capture.npy') for n in NAMES}
assert not (HERE/'reference-plan.json').exists(), 'Do not overwrite frozen evidence'
old = json.loads((OLD/'result.json').read_text())
assert sha256(LIB) == old['hashes']['binary']
assert sha256(CAPLIB) == old['hashes']['capture_library']
oldlock = json.loads((OLD/'LOCK.json').read_text())
for n, p in INPUTS.items():
    assert sha256(p) == oldlock['inputs'][n]
plan = dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    objective='Diagnose whether long-FIR reference failures arise only from end padding, then test a defined captured-stream-plus-silence extension.',
    cpu_policy='User accepts roughly 2x released1x total CPU as first-pass budget; closer to1x remains the goal. This run measures no CPU.',
    cases=NAMES, factor=8, supports=[128,256,512], rate=48000,
    pairs=[[128,256],[256,512],[128,512]],
    primary='Reproduce old original-length raw and analytically padded whole-record scores exactly before interpreting diagnostics.',
    diagnostic='Separately score original padded comparisons before and after the original record endpoint. These windows are localization, not acceptance.',
    extension='Append 1024 exactly zero preclip frames, retain the final captured knee, render actual FIR drain for all supports. This is an explicit conditional continuation, not a reconstructed upstream tail.',
    extended_comparison='Add declared support difference as leading zeros to the shorter path and actually render enough continuation for equal complete lengths. No final output padding, fitted gain/delay, normalization or trimming of original input.',
    gates='Unchanged study.score RMS -70/peak -45/worst10ms -55/SNR60 engineering screens. Support convergence alone cannot prove higher quality over1x.',
    failure_policy='Retain every failure. Any remaining convergence failure leaves this reference unqualified; do not tune filters or gates in this run.',
    locks=dict(runner=sha256(Path(__file__)), source=sha256(OLD/'reference.cpp'), binary=sha256(LIB), capture_library=sha256(CAPLIB), score=sha256(Path(study.__file__)), old_result=sha256(OLD/'result.json'), inputs={n:sha256(p) for n,p in INPUTS.items()}),
    limits=['Same Float clip law/shared FIR recipe, conditional captured stage only.', 'No full-chain, MPC, ARM, listening or promotion qualification.', 'Retained screening inputs, not fresh holdouts.'])
write_json(HERE/'reference-plan.json', plan)
lib = ctypes.CDLL(str(LIB))
dp = np.ctypeslib.ndpointer(np.float64, flags='C_CONTIGUOUS')
fp = np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS')
lib.reference.argtypes = [dp,fp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
lib.reference.restype = None
cap = ctypes.CDLL(str(CAPLIB)); cap.postgain.restype = ctypes.c_float
post = np.float32(cap.postgain())
result = dict(status='running', plan_sha256=sha256(HERE/'reference-plan.json'), cases=[])
write_json(HERE/'reference-result.json', result)
def digest(x): return hashlib.sha256(x.tobytes()).hexdigest()
def render(c, support, length):
    k = np.ascontiguousarray(np.pad(c[:,2], (0,length-len(c)), mode='edge'), np.float32)
    y = np.empty((length,2), np.float64)
    for ch in range(2):
        x = np.ascontiguousarray(np.pad(c[:,ch], (0,length-len(c))), np.float64)
        out = np.empty(length, np.float64)
        lib.reference(x,k,out,length,8,support,.49)
        y[:,ch] = out
    return (y*post).astype(np.float32)
def local(x,y):
    d=x.astype(float)-y.astype(float)
    return dict(frames=len(d),rms_dbfs=db(rms(d)),peak_dbfs=db(float(np.abs(d).max())))
try:
    for name,p in INPUTS.items():
        c=np.load(p); assert np.all(c[:,3]==1)
        n=len(c); original={s:render(c,s,n) for s in plan['supports']}
        # Sufficient actual continuation; each pair uses a different explicit length below.
        extended={s:render(c,s,n+1024) for s in plan['supports']}
        row=dict(case=name, original_frames=n,input_sha256=sha256(p),postgain=float(post),comparisons=[])
        for lo,hi in plan['pairs']:
            delta=hi-lo
            a=np.pad(original[hi],((0,delta),(0,0)))
            b=np.pad(original[lo],((delta,0),(0,0)))
            primary=study.score(a,b,48000)
            prior=next(r for r in old['convergence'] if r['case']==name and r['short_support']==lo and r['long_support']==hi)['analytical_declared_delay']
            assert primary==prior, 'Original score not reproduced'
            ea=extended[hi]
            eb=np.pad(extended[lo][:-delta],((delta,0),(0,0)))
            # Only appended known-zero continuation is shortened, never original captured input.
            metric=study.score(ea,eb,48000)
            row['comparisons'].append(dict(short_support=lo,long_support=hi,original_reproduced=True,primary=primary,pre_endpoint=local(a[:n],b[:n]),post_endpoint=local(a[n:],b[n:]),extended_complete=metric,hashes=dict(original_short=digest(original[lo]),original_long=digest(original[hi]),extended_long=digest(ea),delayed_extended_short=digest(eb))))
        result['cases'].append(row)
        write_json(HERE/'reference-result.json',result)
        print(name, [(r['short_support'],r['long_support'],r['extended_complete']['screen_pass'],round(r['extended_complete']['residual_rms_dbfs'],3)) for r in row['comparisons']], flush=True)
    comparisons=[r for row in result['cases'] for r in row['comparisons']]
    result['summary']=dict(original_reproductions=len(comparisons),extended_passes=sum(r['extended_complete']['screen_pass'] for r in comparisons),extended_failures=sum(not r['extended_complete']['screen_pass'] for r in comparisons))
    result['status']='complete_reference_unqualified' if result['summary']['extended_failures'] else 'complete_conditional_support_screen_passes'
except Exception as exc:
    result['status']='failed';result['error']=repr(exc);raise
finally:
    write_json(HERE/'reference-result.json',result)
print(result['summary'],flush=True)
