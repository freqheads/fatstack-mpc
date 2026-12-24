"""Input-only verification; no candidate libraries or host processes are used."""
from pathlib import Path
import json,tempfile,datetime
import numpy as np
from dsp_lab import signals,provenance,metrics
from dsp_lab.workspace import audio_workspace
from recipe import workload,RATES,FRAMES,STARTUP,TAIL,SWITCH,FRACTIONS,AMPLITUDES,DC,CONTROLS
HERE=Path(__file__).resolve().parent
STAGE=Path('/private/tmp/fatstack-r4-060')
tempfile.tempdir=str(STAGE)
for row in json.loads((HERE/'LOCK.json').read_text())['files']:
    assert provenance.sha256(row['path'])==row['sha256']
rows=[]
for rate in RATES:
    x,controls=workload(rate);repeat,_=workload(rate)
    assert x.shape==(FRAMES,2) and x.dtype==np.dtype('<f4')
    assert np.array_equal(x.view('<u4'),repeat.view('<u4'))
    assert np.isfinite(x).all() and controls==CONTROLS
    assert np.count_nonzero(x[:STARTUP].view('<u4'))==0
    assert np.count_nonzero(x[-TAIL:].view('<u4'))==0
    t=signals.time_axis(rate,FRAMES)
    raw=[]
    for fractions,dc in zip(FRACTIONS,DC):
        a=signals.tone(t,fractions[0]*(rate/2),AMPLITUDES[0])
        a=a+signals.tone(t,fractions[1]*(rate/2),AMPLITUDES[1])
        raw.append(a+dc)
    # Independent exact boundary readback before any candidate outputs.
    for c in [0,1]:
        assert x[SWITCH-1,c].view('<u4')==np.float32(raw[c][SWITCH-1]*.02).view('<u4')
        assert x[SWITCH,c].view('<u4')==np.float32(raw[c][SWITCH]*-3.).view('<u4')
    with audio_workspace() as scratch:
        f=scratch/'input.f32';x.tofile(f);digest=provenance.sha256(f)
        assert f.stat().st_size==FRAMES*2*4
        roundtrip=np.fromfile(f,dtype='<f4').reshape(-1,2)
        assert np.array_equal(x.view('<u4'),roundtrip.view('<u4'))
        scratch_path=str(scratch)
    assert not Path(scratch_path).exists()
    wrongscale=np.full(FRAMES,.02,dtype=np.float64);wrongscale[SWITCH+1:]=-3.
    wrong=signals.stereo(raw[0]*wrongscale,raw[1]*wrongscale).astype('<f4',copy=False)
    wrong[:STARTUP]=0;wrong[-TAIL:]=0
    shifted=int(np.count_nonzero(x.view('<u4')!=wrong.view('<u4')))
    wrongdc=x.copy()
    for c,dc in enumerate(DC):
        # Retain exact Float64 prepack formula for negative polarity on tones
        # but positive polarity on DC. It is intentionally the wrong recipe.
        tone=signals.tone(t,FRACTIONS[c][0]*(rate/2),AMPLITUDES[0])
        tone=tone+signals.tone(t,FRACTIONS[c][1]*(rate/2),AMPLITUDES[1])
        wrongdc[SWITCH:FRAMES-TAIL,c]=(-3.*tone[SWITCH:FRAMES-TAIL]+3.*dc).astype('<f4')
    dcpolarity=int(np.count_nonzero(x.view('<u4')!=wrongdc.view('<u4')))
    mono=x.copy();mono[:,1]=mono[:,0]
    monodiff=int(np.count_nonzero(x.view('<u4')!=mono.view('<u4')))
    assert shifted==2 and dcpolarity>0 and monodiff>0
    rows.append(dict(rate=rate,frames=FRAMES,bytes=FRAMES*2*4,input_sha256=digest,finite_words=int(np.isfinite(x).sum()),peak=float(np.max(np.abs(x))),rms=float(metrics.rms(x,dtype=np.float64)),startup_positive_zero_words=STARTUP*2,tail_positive_zero_words=TAIL*2,repeat_exact=True,raw_roundtrip_exact=True,switch_boundary_exact=True,controls=controls,negative_controls=dict(shift_switch_one_sample_word_differences=shifted,omit_dc_polarity_inversion_word_differences=dcpolarity,collapse_stereo_word_differences=monodiff),temporary_workspace_cleaned=True))
try:workload(32000)
except ValueError:invalid_rate_rejected=True
else:invalid_rate_rejected=False
assert invalid_rate_rejected
provenance.write_json(HERE/'result.json',dict(status='complete_input_lock_only',completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),command='/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/060/verify.py',cases=rows,invalid_rate_rejected=invalid_rate_rejected,prospective=True,interpretation_amendment='AMENDMENT.json resolved missing scale timeline before input generation, with coordinator approval.',candidate_outputs_rendered=0,retained_audio_files=0,controls_readback_performed=False,source_hashes={n:provenance.sha256(HERE/n) for n in ['recipe.py','verify.py','PLAN.json','AMENDMENT.json','LOCK.json']},limits=['Input-only recipe. No candidate or plugin outputs, controls readback, CPU clocks, fidelity, listening or hardware qualification.','Early definition underdetermined scale timeline; this explicit prospective interpretation does not rewrite it.','Low bits depend on frozen installed NumPy/DSP Lab implementation; no universal cross-platform byte claim.','Declared control and callback schedules require a separately qualified host.','Earlier 8kHz Color,44.1kHz startup and passband failures remain open.']))
print(json.dumps(dict(cases=len(rows),candidate_outputs=0,retained_audio_files=0,input_sha256=[x['input_sha256'] for x in rows])))
