"""Verify only the frozen case bytes and sample-index event requirements."""
from pathlib import Path
import json,tempfile,datetime
import numpy as np
from dsp_lab import provenance,metrics
from dsp_lab.workspace import audio_workspace
from recipe import *
HERE=Path(__file__).resolve().parent
STAGE=Path('/private/tmp/fatstack-r4-061')
tempfile.tempdir=str(STAGE)
lock=json.loads((HERE/'LOCK.json').read_text())
for row in lock['files']:
    assert provenance.sha256(row['path'])==row['sha256']
rows=[]
for rate in RATES:
    x,controls,events=workload(rate);repeat,_,_=workload(rate)
    assert x.shape==(FRAMES,2) and x.dtype==np.dtype('<f4')
    assert np.array_equal(x.view('<u4'),repeat.view('<u4'))
    assert np.isfinite(x).all() and controls==CONTROLS and events==COLOR_EVENTS
    assert np.count_nonzero(x[:STARTUP].view('<u4'))==0
    assert np.count_nonzero(x[-TAIL:].view('<u4'))==0
    assert np.count_nonzero(x[HOT_START:HOT_END])>0
    assert np.count_nonzero(x[HOT_END:])==0
    assert COLOR_EVENTS[-1][0]==FRAMES-TAIL
    with audio_workspace() as scratch:
        raw=scratch/'input.f32';x.tofile(raw);digest=provenance.sha256(raw)
        reread=np.fromfile(raw,dtype='<f4').reshape(-1,2)
        assert np.array_equal(x.view('<u4'),reread.view('<u4'))
        workspace_path=str(scratch)
    assert not Path(workspace_path).exists()
    # Case-specific negative controls only; never candidate output.
    shifted=x.copy();shifted[HOT_START]=np.float32(0)
    changed_start=int(np.count_nonzero(shifted.view('<u4')!=x.view('<u4')))
    mono=x.copy();mono[:,1]=mono[:,0]
    changed_stereo=int(np.count_nonzero(mono.view('<u4')!=x.view('<u4')))
    assert changed_start>0 and changed_stereo>0
    rows.append(dict(rate=rate,frames=FRAMES,bytes=x.nbytes,input_sha256=digest,finite_words=int(np.isfinite(x).sum()),peak=float(np.max(np.abs(x))),rms=float(metrics.rms(x,dtype=np.float64)),startup_positive_zero_words=STARTUP*2,tail_positive_zero_words=TAIL*2,pre_tail_silent_negative_zero_words=int(np.count_nonzero(x[HOT_END:FRAMES-TAIL].view('<u4')==0x80000000)),repeat_exact=True,roundtrip_exact=True,temporary_workspace_cleaned=True,negative_controls=dict(drop_first_active_frame_differences=changed_start,mono_collapse_differences=changed_stereo)))
# The intended timeline and callback-rounded counterfactuals are simple case
# arrays, not a renderer. They make boundary requirements testable.
color=np.empty(FRAMES,dtype=np.int32)
for j,(start,value) in enumerate(COLOR_EVENTS):
    end=COLOR_EVENTS[j+1][0] if j+1<len(COLOR_EVENTS) else FRAMES
    color[start:end]=value
boundary_checks=[]
for start,value in COLOR_EVENTS:
    assert color[start]==value
    before=int(color[start-1]) if start else None
    boundary_checks.append(dict(sample=start,before=before,at=int(color[start]),after=int(color[start+1])))
callback_negatives=[]
for block in CALLBACKS:
    rounded=np.zeros(FRAMES,dtype=np.int32)
    rounded_events=[((sample+block-1)//block*block,value) for sample,value in COLOR_EVENTS]
    for j,(start,value) in enumerate(rounded_events):
        end=rounded_events[j+1][0] if j+1<len(rounded_events) else FRAMES
        rounded[start:end]=value
    diffs=int(np.count_nonzero(color!=rounded))
    assert (diffs==0)==(block==1)
    callback_negatives.append(dict(callback=block,round_up_to_callback_changes_timeline_frames=diffs,rounded_events=rounded_events))
invalid=False
try:workload(32000)
except ValueError:invalid=True
assert invalid
result=dict(status='complete_input_and_event_lock_only',completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),command='/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/061/verify.py',cases=rows,events=[dict(sample=s,Color_plain_percent=v) for s,v in COLOR_EVENTS],event_contract=EVENT_CONTRACT,boundary_checks=boundary_checks,callback_rounding_negative_controls=callback_negatives,invalid_rate_rejected=invalid,candidate_outputs_rendered=0,retained_audio_files=0,host_semantics_verified=False,control_readback_performed=False,hashes={n:provenance.sha256(HERE/n) for n in ['recipe.py','verify.py','PLAN.json','LOCK.json']},limits=['Input and intended event schedule only; no candidate output, host execution, control readback, fidelity, CPU, listening or hardware qualification.','Callback partitioning must preserve exact event positions and final partial callback; arbitrary-event support is not assumed.','NumPy/DSP Lab source and local numeric implementation are frozen; low bits may differ across platforms.','Known 8 kHz Color and 44.1 kHz startup failures remain open.'])
provenance.write_json(HERE/'result.json',result)
print(json.dumps(dict(cases=len(rows),input_hashes=[r['input_sha256'] for r in rows],candidate_outputs=0,retained_audio=0,callback_negative_counts=[r['round_up_to_callback_changes_timeline_frames'] for r in callback_negatives])))
