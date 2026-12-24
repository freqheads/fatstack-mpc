"""Input-only verification for the frozen FATSTACK round-four recipe."""
from pathlib import Path
import json,tempfile,datetime,importlib.metadata
import numpy as np
from dsp_lab import signals,provenance,metrics
from dsp_lab.workspace import audio_workspace
from recipe import workload,RATES,FRAMES,STARTUP,TAIL,HOT_WINDOWS,CONTROLS

HERE=Path(__file__).resolve().parent
STAGE=Path('/private/tmp/fatstack-r4-059')
tempfile.tempdir=str(STAGE)
lock=json.loads((HERE/'LOCK.json').read_text())
for row in lock['files']:
    assert provenance.sha256(row['path'])==row['sha256']
rows=[]
for rate in RATES:
    x,controls=workload(rate)
    repeat,_=workload(rate)
    assert x.shape==(FRAMES,2) and x.dtype==np.dtype('<f4')
    assert np.array_equal(x.view('<u4'),repeat.view('<u4'))
    assert np.isfinite(x).all()
    assert np.count_nonzero(x[:STARTUP].view('<u4'))==0
    assert np.count_nonzero(x[-TAIL:].view('<u4'))==0
    assert controls==CONTROLS
    assert any(np.any(x[start:start+width]!=0) for start,width in HOT_WINDOWS)
    with audio_workspace() as scratch:
        raw=scratch/'input.f32';x.tofile(raw)
        digest=provenance.sha256(raw)
        assert raw.stat().st_size==FRAMES*2*4
        reread=np.fromfile(raw,dtype='<f4').reshape(-1,2)
        assert np.array_equal(x.view('<u4'),reread.view('<u4'))
        workspace_path=str(scratch)
    assert not Path(workspace_path).exists()
    # Input-recipe negative controls only, never plugin/candidate outputs.
    shifted=x.copy();start,width=HOT_WINDOWS[0]
    t=signals.time_axis(rate,FRAMES)
    wrong_phase=signals.stereo(signals.tone(t,.017*rate/2,.22)+signals.tone(t,.371*rate/2,.13)+signals.tone(t,.823*rate/2,.07),signals.tone(t,.029*rate/2,.22)+signals.tone(t,.433*rate/2,.13)+signals.tone(t,.917*rate/2,.07)).astype('<f4')
    shifted[start]=wrong_phase[start]*np.float32(.01)
    shifted[start+1]=wrong_phase[start+1]*np.float32(5)
    shifted_differences=int(np.count_nonzero(x.view('<u4')!=shifted.view('<u4')))
    mono=x.copy();mono[:,1]=mono[:,0]
    mono_differences=int(np.count_nonzero(x.view('<u4')!=mono.view('<u4')))
    assert shifted_differences>0 and mono_differences>0
    rows.append(dict(rate=rate,frames=FRAMES,bytes=FRAMES*2*4,input_sha256=digest,finite_words=int(np.isfinite(x).sum()),peak=float(np.max(np.abs(x))),rms=float(metrics.rms(x,dtype=np.float64)),startup_positive_zero_words=STARTUP*2,tail_positive_zero_words=TAIL*2,repeat_exact=True,raw_roundtrip_exact=True,controls=controls,hot_windows=[dict(start=s,width=w,end_exclusive=s+w) for s,w in HOT_WINDOWS],negative_controls=dict(shift_first_burst_one_sample_word_differences=shifted_differences,collapse_stereo_to_mono_word_differences=mono_differences),temporary_workspace_cleaned=not Path(workspace_path).exists()))
try:workload(32000)
except ValueError:invalid_rate_rejected=True
else:invalid_rate_rejected=False
assert invalid_rate_rejected
provenance.write_json(HERE/'result.json',dict(status='complete_input_lock_only',completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),command='/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/059/verify.py',cases=rows,invalid_rate_rejected=invalid_rate_rejected,prospective=True,candidate_outputs_rendered=0,retained_audio_files=0,controls_readback_performed=False,source_hashes={name:provenance.sha256(HERE/name) for name in ['recipe.py','PLAN.json','LOCK.json','verify.py']},limits=['Input-only package; no candidate or plugin outputs, controls readback, CPU clocks, fidelity, listening or hardware qualification.','Numerical phases are frozen to installed NumPy/DSP Lab implementation and source hashes; another platform may produce different low bits.','Declared callback matrix and controls require a separately verified host.','Earlier 8 kHz Color,44.1 kHz startup and passband failures remain open.']))
print(json.dumps(dict(cases=len(rows),frames_per_case=FRAMES,retained_audio_files=0,sha256=[x['input_sha256'] for x in rows])))
