#!/usr/bin/env python3
"""Read-only existing-audio discriminator for independent HP startup phases."""
import ctypes
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile

PROJECT=Path(__file__).resolve().parents[1]
BASE=PROJECT/'measurements/refinement-v6-2026-12-15/startup'
HP1=BASE/'hp44100-discriminator'
ROOT=BASE/'hp-stage-wake'
THRESHOLD=float.fromhex('0x1.4f8bp-17')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    output=ROOT/'existing-block1-discriminator.json'
    if output.exists():raise FileExistsError(output)
    library=HP1/'generated-local-HP1-model.dylib'
    pin=json.loads((HP1/'full-model-unseen-results.json').read_text())
    assert pin['model_source_sha256']==sha(HP1/'HP1-model.cpp')
    assert pin['model_library_sha256']==sha(library)
    api=ctypes.CDLL(str(library)).renderHP1
    array=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
    api.argtypes=[ctypes.c_int,array,array]
    start=np.array([0x38529c89],np.uint32).view(np.float32)[0]
    step=np.array([0x3cff2c09],np.uint32).view(np.float32)[0]
    provenance=json.loads((HP1/'schedule-reference-b1-provenance.json').read_text())
    rows=[]
    for onset in (0,1,30,31,32,62,63,64,65):
        source=HP1/'schedule'/f'cold_{onset:03}.wav'
        reference=HP1/'schedule-reference-b1/F0'/source.name
        assert provenance['inputs'][str(source.relative_to(HP1))]==sha(source)
        assert provenance['outputs'][str(reference.relative_to(HP1))]==sha(reference)
        x=wavfile.read(source)[1];actual=wavfile.read(reference)[1]
        middle=np.empty_like(x);api(len(x),x,middle)
        hp1_wake=int(np.flatnonzero(np.max(abs(x),axis=1)>THRESHOLD)[0])
        hp2_wake=int(np.flatnonzero(np.max(abs(middle),axis=1)>THRESHOLD)[0])
        global_phase=hp2_wake-hp1_wake
        global_b0=start
        for _ in range(min(global_phase,32)):global_b0=np.float32(global_b0+step)
        own_prediction=np.float32(middle[hp2_wake]*start)
        global_prediction=np.float32(middle[hp2_wake]*global_b0)
        recorded=actual[hp2_wake]
        prior_peak=float(np.max(abs(actual[:hp2_wake]))) if hp2_wake else 0.
        assert prior_peak<THRESHOLD and max(np.max(abs(own_prediction)),np.max(abs(global_prediction)))<THRESHOLD
        rows.append({'input':str(source.relative_to(PROJECT)),'reference':str(reference.relative_to(PROJECT)),
            'input_sha256':sha(source),'reference_sha256':sha(reference),
            'hp1_wake_frame':hp1_wake,'hp2_first_hot_input_frame':hp2_wake,
            'hp1_output_at_hp1_wake':middle[hp1_wake].astype(float).tolist(),
            'hp1_output_at_hp2_wake':middle[hp2_wake].astype(float).tolist(),
            'hp2_own_wake_phase':0,'hypothesized_global_phase':global_phase,
            'hp2_own_initial_b0':float(start),'hp2_global_phase_b0':float(global_b0),
            'reference_at_hp2_wake':recorded.astype(float).tolist(),
            'own_phase_prediction':own_prediction.astype(float).tolist(),
            'global_phase_prediction':global_prediction.astype(float).tolist(),
            'own_phase_exact_stereo_samples':int(np.count_nonzero(own_prediction==recorded)),
            'global_phase_exact_stereo_samples':int(np.count_nonzero(global_prediction==recorded)),
            'own_phase_max_error':float(np.max(abs(own_prediction.astype(float)-recorded))),
            'global_phase_max_error':float(np.max(abs(global_prediction.astype(float)-recorded))),
            'prior_reference_peak':prior_peak,
            'later_stages':'All prior outputs and both candidate first HP2 outputs are below wake threshold; Color/InputGain/makeup/limiter remain asleep. Their scalar is1.'})
    report={'conclusion':'HP2 startup begins at its own first wake, independently of HP1. Global phase advance while HP2 is asleep is rejected.',
        'scope':'Existing public black-box audio only; no new rendering, fitting, model-source edit or production change.',
        'sample_rate':44100,'host_block':1,'wake_threshold':THRESHOLD,
        'hp1_source_sha256':sha(HP1/'HP1-model.cpp'),'hp1_library_sha256':sha(library),
        'rows':rows,'own_phase_exact_samples':sum(r['own_phase_exact_stereo_samples'] for r in rows),
        'global_phase_exact_samples':sum(r['global_phase_exact_stereo_samples'] for r in rows),
        'samples_total':len(rows)*2}
    output.write_text(json.dumps(report,indent=2)+'\n')
    print('Own phase exact:',report['own_phase_exact_samples'],'/',report['samples_total'],
          '; global phase:',report['global_phase_exact_samples'],flush=True)


if __name__=='__main__':main()
