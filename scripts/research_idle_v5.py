#!/usr/bin/env python3
"""Isolate cold subthreshold processing and stage-specific idle transitions."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'measurements/refinement-v5-2026-12-15/idle'
HOST = ROOT / 'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE = Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
CANDIDATE = ROOT / 'dist/0.2.4/FATSTACK.vst3'
RATES = (44100, 96000)
SEED = 2026121515


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')


def generate():
    settings = [('F0', 0., 0., 0.), ('Ftiny', .0001, 0., 0.),
                ('F1', .01, 0., 0.), ('F25', .25, 0., 0.),
                ('F50', .5, 0., 0.), ('F100', 1., 0., 0.),
                ('F0_Gneg12', 0., 0., -12.), ('F0_Gpos12', 0., 0., 12.),
                ('F50_Gneg12', .5, 0., -12.), ('F50_Gpos12', .5, 0., 12.),
                ('F50_C50', .5, .5, 0.)]
    for rate in RATES:
        folder = OUT / f'input-{rate}'
        if (folder / 'manifest.json').exists():
            raise FileExistsError(folder)
        folder.mkdir(parents=True, exist_ok=True)
        count = rate * 3 + 73
        t = np.arange(count) / rate
        base = 3e-6 * np.column_stack((np.cos(2*np.pi*997*t+.23),
                                      np.sin(2*np.pi*431*t+.41)))
        signals = {'cold_carrier': base.copy(), 'silence': np.zeros_like(base)}
        for onset in (17, 8193):
            x = base.copy()
            x[onset] += [.08, -.11]
            signals[f'kick{onset}'] = x
        x = base.copy()
        x[17, 0] += .1
        signals['left_kick17'] = x
        x = base.copy()
        gate = t >= .125
        x[:, 0] = np.where(gate, .05*np.sin(2*np.pi*887*t), base[:, 0])
        signals['left_continuous'] = x
        rng = np.random.default_rng(SEED + rate)
        x = rng.standard_normal((count, 2))
        signals['cold_noise'] = x * (3e-6 / np.max(abs(x)))
        records = []
        for name, x in signals.items():
            p = folder / f'{name}.wav'
            if p.exists():
                raise FileExistsError(p)
            wavfile.write(p, rate, x.astype(np.float32))
            records.append({'file': p.name, 'sha256': sha(p),
                            'frames': count, 'named_silence': name == 'silence'})
        write(folder / 'manifest.json', {'seed': SEED, 'rate': rate, 'files': records})
    for role in ('reference', 'candidate'):
        cases = []
        for name, f, c, g in settings:
            params = ({'0': f, '1': c, '2': .5+g/72} if role == 'reference' else
                      {'Output': .8, 'Fatness': f, 'Color': c, 'Gain': .5+g/48})
            cases.append({'name': name, 'parameters': params})
        write(OUT / f'plan-{role}.json', {'cases': cases})
    write(OUT / 'prepared.json', {
        'seed': SEED, 'rates': RATES,
        'scope': 'Identification only. Never-active and active-then-quiet inputs; no model fitting.',
        'settings': settings,
        'files': {str(p.relative_to(OUT)): sha(p) for p in sorted(OUT.rglob('*'))
                  if p.is_file() and (p.suffix == '.wav' or p.name.startswith('plan-'))}})


def render():
    prepared = json.loads((OUT / 'prepared.json').read_text())
    for name, h in prepared['files'].items():
        assert sha(OUT / name) == h, name
    for role, plugin in [('reference', REFERENCE), ('candidate', CANDIDATE)]:
        for rate in RATES:
            dest = OUT / f'{role}-{rate}'
            if dest.exists():
                raise FileExistsError(dest)
            with (OUT / f'{role}-{rate}.log').open('w') as log:
                subprocess.run([str(HOST), '--plugin', str(plugin), '--input',
                                str(OUT / f'input-{rate}'), '--output', str(dest),
                                '--plan', str(OUT / f'plan-{role}.json'),
                                '--sample-rate', str(rate), '--block-size', '128'],
                               check=True, stdout=log, stderr=subprocess.STDOUT)
    write(OUT / 'rendered-hashes.json', {
        str(p.relative_to(OUT)): sha(p) for p in sorted(OUT.rglob('*')) if p.is_file()
        and p.suffix in ('.wav', '.json') and p.name != 'rendered-hashes.json'})


def analyze():
    rows = []
    diagnostics = []
    for rate in RATES:
        for directory in sorted((OUT / f'reference-{rate}').iterdir()):
            for p in sorted(directory.glob('*.wav')):
                _, x = wavfile.read(OUT / f'input-{rate}' / p.name)
                _, a = wavfile.read(p)
                _, b = wavfile.read(OUT / f'candidate-{rate}' / directory.name / p.name)
                assert a.shape == b.shape == x.shape
                x, a, b = [v.astype(float) for v in (x, a, b)]
                assert np.isfinite(a).all() and np.isfinite(b).all()
                e = b-a
                rows.append({'rate': rate, 'case': directory.name, 'probe': p.name,
                             'named_silence': p.stem == 'silence',
                             'max_abs_error': float(np.max(abs(e))),
                             'rmse': float(np.sqrt(np.mean(e*e))),
                             'pass_1e_6': bool(np.max(abs(e)) <= 1e-6)})
                for start, end in ((.02,.1),(.8,1.),(1.5,1.7),(2.7,2.9)):
                    s = slice(round(start*rate), round(end*rate))
                    for ch in (0,1):
                        xx, yy = x[s,ch], a[s,ch]
                        slope = float(xx @ yy / max(xx @ xx, 1e-60))
                        diagnostics.append({'rate': rate, 'case': directory.name,
                            'probe': p.name, 'channel': ch, 'start': start, 'end': end,
                            'late_fit_diagnostic_only': slope,
                            'residual_after_diagnostic_fit': float(np.max(abs(yy-slope*xx))),
                            'reference_minus_input_max': float(np.max(abs(yy-xx)))})
    audio = [r for r in rows if not r['named_silence']]
    write(OUT/'results.json', {'primary': 'complete raw candidate-reference samples',
        'alignment': False, 'gain_fit_for_acceptance': False, 'rows': rows,
        'summary': {'audio_cases': len(audio), 'passing_1e_6': sum(r['pass_1e_6'] for r in audio),
                    'mean_rmse': float(np.mean([r['rmse'] for r in audio])),
                    'maximum_sample_error': max(r['max_abs_error'] for r in audio)}})
    write(OUT/'diagnostic-slopes.json', {'warning': 'Identification fits only; not accuracy scores.',
                                       'rows': diagnostics})
    print(json.dumps(json.loads((OUT/'results.json').read_text())['summary'], indent=2))
    for r in diagnostics:
        if r['rate'] == 44100 and r['probe'] == 'cold_carrier.wav' and r['channel'] == 0 and r['start'] == 2.7:
            print(r['case'], r['late_fit_diagnostic_only'], r['residual_after_diagnostic_fit'])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=('generate', 'render', 'analyze'))
    args = p.parse_args()
    globals()[args.command]()
