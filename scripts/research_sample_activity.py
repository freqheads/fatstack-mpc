#!/usr/bin/env python3
"""Measure long subthreshold tails and reactivation without fitting audio."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'measurements/sample-accuracy-2026-12-15/activity'
HOST = ROOT / 'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE = Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
BASELINE = ROOT / 'dist/0.2.2/FATSTACK.vst3'
RATES = (44100, 96000)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def generate():
    for rate in RATES:
        folder = OUT / f'input-{rate}'
        folder.mkdir(parents=True, exist_ok=True)
        n = rate * 8 + 17
        t = np.arange(n) / rate
        records = []
        active = ((t >= .25) & (t < .4)) | ((t >= 6.5) & (t < 6.65))
        carrier = np.column_stack((np.sin(2*np.pi*887*t), np.cos(2*np.pi*431*t+.23)))
        for index, amplitude in enumerate((0., 3e-6, 7.5e-6, 1.25e-5)):
            audio = carrier * np.where(active, .1, np.where(t >= .4, amplitude, 0.))[:, None]
            path = folder / f'tail-{index}.wav'
            if path.exists():
                raise FileExistsError(path)
            wavfile.write(path, rate, audio.astype(np.float32))
            records.append({'file': path.name, 'tail_peak': amplitude,
                            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        write_json(folder/'inputs.json', {'rate': rate, 'files': records, 'active_seconds': [[.25,.4],[6.5,6.65]]})
    for role in ('reference', 'candidate'):
        cases = []
        for fatness, color in ((0.,0.), (1.,0.), (1.,1.)):
            values = ({'0':fatness, '1':color, '2':.5} if role == 'reference' else
                      {'Output':.8, 'Fatness':fatness, 'Color':color, 'Gain':.5})
            cases.append({'name':f'F{int(fatness*100)}_C{int(color*100)}', 'parameters':values})
        write_json(OUT/f'plan-{role}.json', {'cases':cases})


def render():
    for role, plugin in (('reference',REFERENCE), ('candidate',BASELINE)):
        for rate in RATES:
            output = OUT / f'{role}-{rate}'
            if output.exists():
                raise FileExistsError(output)
            with (OUT/f'{role}-{rate}.log').open('w') as log:
                subprocess.run([str(HOST), '--plugin',str(plugin), '--input',str(OUT/f'input-{rate}'),
                                '--output',str(output), '--plan',str(OUT/f'plan-{role}.json'),
                                '--sample-rate',str(rate), '--block-size','128'],
                               check=True, stdout=log, stderr=subprocess.STDOUT)


def analyze():
    rows = []
    for rate in RATES:
        for directory in sorted((OUT/f'reference-{rate}').iterdir()):
            for path in sorted(directory.glob('*.wav')):
                _, x = wavfile.read(OUT/f'input-{rate}'/path.name)
                _, a = wavfile.read(path)
                _, b = wavfile.read(OUT/f'candidate-{rate}'/directory.name/path.name)
                x, a, b = x.astype(float), a.astype(float), b.astype(float)
                for start, stop in ((.8,1.),(1.8,2.),(3.8,4.),(5.8,6.),(6.65,6.75),(7.7,7.9)):
                    sl = slice(round(start*rate), round(stop*rate))
                    rms = lambda v: float(np.sqrt(np.mean(v*v)))
                    rows.append({'rate':rate, 'case':directory.name, 'probe':path.name,
                                 'start_seconds':start, 'stop_seconds':stop,
                                 'reference_input_ratio':rms(a[sl])/max(rms(x[sl]),1e-20),
                                 'candidate_input_ratio':rms(b[sl])/max(rms(x[sl]),1e-20),
                                 'reference_minus_input_max':float(np.max(abs(a[sl]-x[sl]))),
                                 'candidate_minus_reference_max':float(np.max(abs(b[sl]-a[sl]))),
                                 'candidate_minus_reference_rms':rms(b[sl]-a[sl])})
    report = {'scope':'New active burst/subthreshold tail/re-entry probes. Raw samples, no alignment or gain fit.',
              'rows':rows}
    write_json(OUT/'results.json', report)
    for rate in RATES:
        print(rate, [r for r in rows if r['rate']==rate and r['case']=='F100_C0' and
                     r['probe']=='tail-1.wav' and r['start_seconds'] in (.8,5.8,6.65,7.7)])


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('generate','render','analyze'))
    args=parser.parse_args()
    {'generate':generate,'render':render,'analyze':analyze}[args.command]()
