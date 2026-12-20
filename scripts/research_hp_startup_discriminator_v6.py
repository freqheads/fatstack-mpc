#!/usr/bin/env python3
"""Public black-box 44.1 kHz startup diagonal and scheduling discriminator.

This experiment reconstructs observable feedthrough, not physical HP parameters.
The training render must precede inspect; future-onset data is generated only
after the training-derived observable law has been recorded and hashed.
"""
import argparse
import ctypes
import csv
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT / 'measurements/refinement-v6-2026-12-15/startup/hp44100-discriminator'
HOST = PROJECT / 'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE = Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
BASELINE = PROJECT / 'dist/0.2.5/FATSTACK.vst3'
RATE = 44100
AMP = 2.0 ** -12


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')


def inventory(folder):
    return {str(p.relative_to(ROOT)): sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}


def generate():
    if (ROOT / 'DECLARATION.json').exists():
        raise FileExistsError('Training inputs are frozen')
    ROOT.mkdir(parents=True, exist_ok=True)
    rows = []

    def add(folder, name, onsets, guard=False, count=512):
        p = ROOT / folder / (name + '.wav')
        p.parent.mkdir(parents=True, exist_ok=True)
        x = np.zeros((count, 2), np.float32)
        if guard:
            x[:, 1] = np.where(np.arange(count) % 2, -AMP, AMP)
            x[0, 1] = 0  # A literal initial zero distinguishes sample/block activation.
        for onset, sign in onsets:
            x[onset, 0] += sign * AMP
            if not guard:
                x[onset, 1] -= sign * AMP / 2
        wavfile.write(p, RATE, x)
        rows.append({'file': str(p.relative_to(ROOT)), 'sha256': sha(p),
                     'onsets': onsets, 'right_alternating_guard': guard, 'frames': count})

    for onset in range(41):
        add('train-diagonal', f'cold_{onset:03}', [(onset, 1)])
    for onset in (0, 1, 30, 31, 32, 62, 63, 64, 65):
        add('schedule', f'cold_{onset:03}', [(onset, 1)])
        add('schedule', f'guard_{onset:03}', [(onset, 1)], guard=True)
    add('schedule', 'digital_silence', [])
    for role in ('reference', 'baseline'):
        parameters = {'0': 0, '1': 0, '2': .5} if role == 'reference' else {
            'Output': .8, 'Fatness': 0, 'Color': 0, 'Gain': .5}
        write(ROOT / f'plan-{role}.json', {'cases': [{'name': 'F0', 'parameters': parameters}]})
        events = [{'frame': f, 'parameters': {}} for f in (1, 31, 63, 64, 65)]
        write(ROOT / f'plan-{role}-events.json', {'cases': [
            {'name': 'F0', 'parameters': parameters, 'events': events}]})
    write(ROOT / 'DECLARATION.json', {
        'sample_rate': RATE, 'amplitude': AMP, 'signed_stereo_ratio': -2,
        'source_sha256': sha(PROJECT / 'plugins/Fatstack/src/Fatstack.cpp'),
        'host_sha256': sha(HOST), 'reference_binary_sha256': sha(next((REFERENCE / 'Contents/MacOS').iterdir())),
        'scope': 'Audio input/output only; no reference binary/source inspection. No physical retuning.',
        'training': 'cold onsets 0..40 at block64; reconstruct diagonal only, first 33 phases.',
        'bounded_models': ['quadratic observable diagonal for phases0..32',
            'double interpolation', 'float interpolation separate multiply/add',
            'float interpolation fused multiply/add', 'float repeated addition'],
        'diagnostics': 'No-op events split process calls at1/31/63/64/65. Blocks1/31/63/64/65.',
        'heldout_policy': 'Future onsets and reactivation generated after observable law lock; no refitting.',
        'inputs': rows})
    print('Generated', len(rows), 'training/diagnostic WAVs', flush=True)


def render(role, suite, block, events=False):
    plugin = REFERENCE if role == 'reference' else BASELINE
    suffix = f'{suite}-{role}-b{block}' + ('-events' if events else '')
    output = ROOT / suffix
    if output.exists():
        raise FileExistsError(output)
    command = [str(HOST), '--plugin', str(plugin), '--input', str(ROOT / suite),
               '--output', str(output), '--plan', str(ROOT / f'plan-{role}{"-events" if events else ""}.json'),
               '--sample-rate', str(RATE), '--block-size', str(block)]
    with (ROOT / f'{suffix}.log').open('w') as log:
        subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
    write(ROOT / f'{suffix}-provenance.json', {
        'command': command, 'host_sha256': sha(HOST),
        'plugin_binary_sha256': sha(next((plugin / 'Contents/MacOS').iterdir())),
        'inputs': inventory(ROOT / suite), 'outputs': inventory(output)})
    print('Rendered', suffix, flush=True)


def audio(folder, name):
    rate, x = wavfile.read(ROOT / folder / 'F0' / (name + '.wav'))
    assert rate == RATE and x.dtype == np.float32 and np.isfinite(x).all()
    return x


def inspect():
    if (ROOT / 'OBSERVABLE-LAW-LOCK.json').exists():
        raise FileExistsError('Observable law already frozen')
    rows = []
    for onset in range(41):
        ref = audio('train-diagonal-reference-b64', f'cold_{onset:03}')
        base = audio('train-diagonal-baseline-b64', f'cold_{onset:03}')
        rows.append({'onset': onset, 'diagonal': float(ref[onset, 0] / AMP),
            'baseline_diagonal': float(base[onset, 0] / AMP),
            'negative_half_power_pair_max_fs': float(np.max(abs(ref[:, 0].astype(float) + 2 * ref[:, 1]))),
            'reference_peak': float(np.max(abs(ref))),
            'raw_max_error_fs': float(np.max(abs(base.astype(float) - ref))),
            'first_eight_left': (ref[onset:onset+8, 0].astype(float) / AMP).tolist()})
    t = np.arange(33, dtype=float) / 32
    d = np.array([r['diagonal'] for r in rows[:33]])
    # A quadratic is the observable product of two independently linear ramps.
    # Keep raw gain folded into these coefficients; do not infer physical cutoff/Q.
    design = np.column_stack((np.ones_like(t), t, t*t))
    coeff, *_ = np.linalg.lstsq(design, d, rcond=None)
    predicted = design @ coeff
    residual = predicted - d
    gain_hypotheses = {'canonical_linear_gain': 10 ** (.99971431268246802 / 20),
                       'fast_db1_times_limiter_unity': 1.1219635009765625 * .9999858472729102,
                       'unity': 1.0}
    roots = {}
    for name, gain in gain_hypotheses.items():
        a, b, c = coeff / gain
        # Assume equal initial b0; targets can remain distinct.
        initial = np.sqrt(max(0., a))
        slope_sum = b / initial if initial else 0
        discriminant = slope_sum * slope_sum - 4 * c
        roots[name] = {'assumed_total_gain': gain, 'common_initial_b0': float(initial),
            'ramp_slope_sum': float(slope_sum), 'slope_discriminant': float(discriminant),
            'note': 'Negative discriminant demonstrates output quantization/assumption sensitivity; no fabricated real roots.'}
        if discriminant >= 0:
            s = np.sqrt(discriminant)
            roots[name]['target_b0_unordered'] = [float(initial+(slope_sum-s)/2), float(initial+(slope_sum+s)/2)]
    report = {'rows': rows, 'observable_quadratic_coefficients': coeff.tolist(),
        'phase0_to32_quadratic_max_gain_residual': float(max(abs(residual))),
        'phase0_to32_quadratic_rms_gain_residual': float(np.sqrt(np.mean(residual*residual))),
        'phase33_to40_endpoint_spread': float(np.ptp([r['diagonal'] for r in rows[33:]])),
        'gain_factoring': roots,
        'limitations': 'Quadratic LS is an observable diagnostic, not a sample-exact model or acceptance metric. Absolute gain assumptions strongly affect separating HP sections.'}
    write(ROOT / 'diagonal-training.json', report)
    write(ROOT / 'OBSERVABLE-LAW-LOCK.json', {
        'law': 'Coefficients interpolate for32samples from activation process-chunk start; later diagonal equals endpoint unless gate asleep.',
        'observable_quadratic_coefficients': coeff.tolist(),
        'training_sha256': sha(ROOT / 'diagonal-training.json'),
        'source_sha256': sha(PROJECT / 'plugins/Fatstack/src/Fatstack.cpp'),
        'no_model_promoted': True, 'future_onsets': [43, 47, 61, 79, 95, 127, 129, 191, 257]})
    print(json.dumps({k: v for k, v in report.items() if k != 'rows'}, indent=2))


def holdout():
    lock = ROOT / 'OBSERVABLE-LAW-LOCK.json'
    data = json.loads(lock.read_text())
    folder = ROOT / 'future-onsets'
    if folder.exists():
        raise FileExistsError(folder)
    folder.mkdir()
    for onset in data['future_onsets']:
        x = np.zeros((1024, 2), np.float32)
        x[onset] = AMP, -AMP / 2
        wavfile.write(folder / f'cold_{onset:03}.wav', RATE, x)
    for onset in (31, 65):
        count = RATE * 3 + 1024
        x = np.zeros((count, 2), np.float32)
        x[0] = AMP, -AMP / 2
        x[RATE * 3 + onset] = AMP, -AMP / 2
        wavfile.write(folder / f'reactivation_{onset:03}.wav', RATE, x)
    write(ROOT / 'future-onsets-INPUTS.json', {'observable_lock_sha256': sha(lock), 'inputs': inventory(folder)})
    print('Generated future-onset and three-second reactivation probes', flush=True)


def ramp_isolation():
    folder = ROOT / 'ramp-isolation'
    if folder.exists():
        raise FileExistsError(folder)
    folder.mkdir()
    declaration = {
        'rationale': 'Exact linear right ramp awakens HP1 but its second difference vanishes, potentially leaving HP2 and all downstream stages asleep. Left impulse amplitude2^-24 permits direct HP1 measurement if both stage outputs remain below threshold.',
        'sample_rate': RATE, 'frames': 96, 'host_block': 1,
        'guard_amplitude': 2.0 ** -16, 'left_impulse_amplitude': 2.0 ** -24,
        'onsets': list(range(41)),
        'analysis_policy': 'Require no-impulse right output below threshold; verify amplitude scaling at left2^-25 and no left leakage. Infer diagonal then bounded a1/a2 linear equations, no physical-parameter fit.'}
    write(ROOT / 'RAMP-ISOLATION-DECLARATION.json', declaration)
    for onset in range(41):
        x = np.zeros((96, 2), np.float32)
        x[:, 1] = (np.arange(96) + 1) * (2.0 ** -16)
        x[onset, 0] = 2.0 ** -24
        wavfile.write(folder / f'impulse_{onset:03}.wav', RATE, x)
    for name, amplitude in [('guard_only', 0), ('half_impulse_007', 2.0 ** -25), ('negative_impulse_007', -(2.0 ** -24))]:
        x = np.zeros((96, 2), np.float32)
        x[:, 1] = (np.arange(96) + 1) * (2.0 ** -16)
        x[7, 0] = amplitude
        wavfile.write(folder / (name + '.wav'), RATE, x)
    write(ROOT / 'ramp-isolation-INPUTS.json', {'inputs': inventory(folder)})
    print('Generated 44 ramp-isolation probes', flush=True)


def analyze_ramp():
    lock = ROOT / 'HP1-RAMP-LOCK.json'
    if lock.exists():
        raise FileExistsError(lock)
    matrix = np.stack([audio('ramp-isolation-reference-b1', f'impulse_{j:03}')[:, 0].astype(float) * 2**24
                       for j in range(41)], axis=1)
    baseline = np.stack([audio('ramp-isolation-baseline-b1', f'impulse_{j:03}')[:, 0].astype(float) * 2**24
                         for j in range(41)], axis=1)
    guard = audio('ramp-isolation-reference-b1', 'guard_only')
    measured = matrix[np.arange(33), np.arange(33)].astype(np.float32)
    threshold = float.fromhex('0x1.4f8bp-17')
    assert np.max(abs(guard)) < threshold and np.max(abs(matrix)) / 2**24 < threshold
    nominal_step = np.float32(np.float32(measured[32] - measured[0]) / np.float32(32))
    rows = []
    for delta in range(-32, 33):
        step = np.array([int(nominal_step.view(np.uint32)) + delta], np.uint32).view(np.float32)[0]
        value = measured[0]
        curve = []
        for _ in range(33):
            curve.append(value)
            value = np.float32(value + step)
        curve = np.array(curve, np.float32)
        rows.append({'step_bits': f'0x{int(step.view(np.uint32)):08x}', 'step': float(step),
            'step_delta_ulp_from_observed_endpoint': delta,
            'mismatched_phases': int(np.count_nonzero(curve != measured)),
            'max_coefficient_error': float(np.max(abs(curve.astype(float) - measured))),
            'curve': curve.astype(float).tolist()})
    exact = [r for r in rows if r['mismatched_phases'] == 0]
    assert len(exact) == 1
    recurrence = []
    for n in range(4, 41):
        count = n - 2
        design = np.column_stack((-matrix[n-1, :count], -matrix[n-2, :count]))
        fitted, *_ = np.linalg.lstsq(design, matrix[n, :count], rcond=None)
        error = matrix[n, :count] - design @ fitted
        recurrence.append({'phase': n, 'a1_estimate': float(fitted[0]), 'a2_estimate': float(fitted[1]),
            'design_condition_number': float(np.linalg.cond(design)),
            'maximum_equation_residual': float(np.max(abs(error))),
            'scope': 'Diagnostic linear equations only; estimates contain float state/evaluation rounding, not asserted exact coefficient bits.'})
    measured_rows = [{'phase': n, 'b0': float(v), 'bits': f'0x{int(v.view(np.uint32)):08x}'}
                     for n, v in enumerate(measured)]
    report = {'guard_peak': float(np.max(abs(guard))), 'left_peak': float(np.max(abs(matrix)) / 2**24),
        'wake_threshold': threshold, 'b0': measured_rows,
        'best_unique_exact_repeated_addition': exact[0], 'bounded_step_search': rows,
        'recurrence_estimates': recurrence,
        'baseline_max_diagonal_coefficient_error': float(np.max(abs(np.diag(baseline[:41]) - np.diag(matrix[:41])))),
        'gain_correction': {'public_fast_db_1': 1.1219635009765625, 'public_P': .9999858472729102,
            'public_product': 1.1219635009765625 * .9999858472729102,
            'note': 'The preliminary diagonal-training.json public-gain hypothesis used a mistaken db1 literal. This corrected public math is supplemental; preliminary report and lock are preserved.'}}
    write(ROOT / 'ramp-isolation-analysis.json', report)
    write(lock, {'law': 'float32 c starts0x38529c89; add float32 step0x3cff7183 once per startup sample after using current coefficient; hold after32 additions.',
        'start_bits': '0x38529c89', 'step_bits': exact[0]['step_bits'], 'held_endpoint_bits': measured_rows[-1]['bits'],
        'measurement_analysis_sha256': sha(ROOT / 'ramp-isolation-analysis.json'),
        'selection': 'Unique exact curve in the bounded exploratory repeated-float-step search. No physical parameter fitting.',
        'intended_target_inference': '0x3f7f74cd produces this step under float32(target-start)/32; accumulation ends at0x3f7f74cb. Target inference is not uniquely established by audio.',
        'validation_policy': 'Freeze before generating future activation onsets and independent guard amplitudes. No refitting.'})
    print('Locked exact HP1 b0 repeated-addition law', flush=True)


def ramp_future():
    lock = ROOT / 'HP1-RAMP-LOCK.json'
    lock_data = json.loads(lock.read_text())
    folder = ROOT / 'ramp-future'
    if folder.exists():
        raise FileExistsError(folder)
    folder.mkdir()
    rows = []
    for index, (onset, phase) in enumerate(zip((43, 47, 61, 79, 95, 127, 129, 191, 257), (2, 5, 9, 11, 17, 23, 29, 31, 35))):
        length = onset + 96
        x = np.zeros((length, 2), np.float32)
        # A different guard magnitude and alternating impulse signs test the
        # locked coefficient curve without reusing the identification input.
        x[onset:, 1] = (np.arange(96) + 1) * (2.0 ** -15)
        sign = 1 if index % 2 == 0 else -1
        x[onset+phase, 0] = sign * (2.0 ** -25)
        name = f'activation_{onset:03}_phase{phase:02}'
        wavfile.write(folder / (name + '.wav'), RATE, x)
        rows.append({'file': name + '.wav', 'activation': onset, 'probe_phase': phase,
                     'impulse': sign * 2.0 ** -25})
    write(ROOT / 'ramp-future-INPUTS.json', {'model_lock_sha256': sha(lock),
        'model_lock': lock_data, 'cases': rows, 'inputs': inventory(folder)})
    print('Generated 9 future activation probes after lock', flush=True)


def reactivation():
    lock = ROOT / 'HP1-RAMP-LOCK.json'
    folder = ROOT / 'reactivation'
    if folder.exists():
        raise FileExistsError(folder)
    folder.mkdir()
    threshold = np.array([0x3727c580], np.uint32).view(np.float32)[0]
    guard = np.nextafter(threshold, np.float32(np.inf))
    onset = RATE * 3 + 13
    rows = []
    for phase in (0, 1, 17, 31, 32, 65):
        x = np.zeros((onset+128, 2), np.float32)
        x[:96, 1] = (np.arange(96) + 1) * (2.0 ** -16)
        x[onset:, 1] = guard
        x[onset+phase, 0] = 2.0 ** -24
        name = f'reactivation_phase{phase:02}'
        wavfile.write(folder / (name + '.wav'), RATE, x)
        rows.append({'file': name+'.wav', 'activation': onset, 'probe_phase': phase, 'impulse': 2.0 ** -24})
    write(ROOT / 'reactivation-INPUTS.json', {'model_lock_sha256': sha(lock),
        'prediction': 'HP1 holds accumulated b0 endpoint0x3f7f74cb after first activation and three-second inactivity; no second startup ramp.',
        'conditional_guard_requirement': 'All right-channel reactivation output samples must remain below wake threshold to isolate HP1 from HP2/makeup.',
        'constant_guard_bits': f'0x{int(guard.view(np.uint32)):08x}', 'cases': rows, 'inputs': inventory(folder)})
    print('Generated 6 locked reactivation probes', flush=True)


def validate():
    lock = ROOT / 'HP1-RAMP-LOCK.json'
    pinned = json.loads(lock.read_text())
    start = np.array([int(pinned['start_bits'], 16)], np.uint32).view(np.float32)[0]
    step = np.array([int(pinned['step_bits'], 16)], np.uint32).view(np.float32)[0]
    curve = []
    value = start
    for n in range(96):
        curve.append(value)
        if n < 32:
            value = np.float32(value+step)
    rows = []
    for suite in ('ramp-future', 'reactivation'):
        data = json.loads((ROOT / f'{suite}-INPUTS.json').read_text())
        assert data['model_lock_sha256'] == sha(lock)
        for case in data['cases']:
            y = audio(f'{suite}-reference-b1', case['file'][:-4])
            z = audio(f'{suite}-baseline-b1', case['file'][:-4])
            onset, phase = case['activation'], case['probe_phase']
            actual = np.float32(y[onset+phase, 0] / case['impulse'])
            expected = curve[32 if suite == 'reactivation' else phase]
            guard_peak = float(np.max(abs(y[onset:, 1])))
            rows.append({'suite': suite, **case, 'measured_b0': float(actual),
                'expected_b0': float(expected), 'exact_float_coefficient_match': bool(actual == expected),
                'reactivation_segment_guard_peak': guard_peak,
                'guard_below_threshold': guard_peak < float.fromhex('0x1.4f8bp-17'),
                'complete_baseline_raw_max_error': float(np.max(abs(z.astype(float)-y))),
                'complete_baseline_raw_rmse': float(np.sqrt(np.mean((z.astype(float)-y)**2)))})
    write(ROOT / 'locked-validation.json', {'model_lock_sha256': sha(lock), 'rows': rows,
        'matched': sum(r['exact_float_coefficient_match'] for r in rows),
        'all_guards_below_threshold': all(r['guard_below_threshold'] for r in rows),
        'scope': 'Validates observable HP1 feedthrough only. Complete raw baseline metrics retained; no full sample-accuracy claim.'})
    print('Locked matches', sum(r['exact_float_coefficient_match'] for r in rows), '/', len(rows), flush=True)


def full_lock():
    path = ROOT / 'HP1-FULL-MODEL-LOCK.json'
    if path.exists():
        raise FileExistsError(path)
    write(path, {'model_sha256': sha(ROOT / 'HP1-model.cpp'),
        'training': '41 isolated onsets0..40 and the already rendered scheduling diagnostics; earlier b0-only future probes are reused diagnostic data for the full model.',
        'law': '32 repeated float coefficient additions, float DF1 state and chained FMAs. No physical frequency/Q fitting.',
        'a1_start_bits': '0x3ffd47f6', 'a1_step_bits': '0xbdfe5e50', 'a1_held_bits': '0xbfff74aa',
        'a2_start_bits': '0x3f7a9d15', 'a2_curve_bits_increment_per_phase': '0x2266', 'a2_held_bits': '0x3f7ee9d5',
        'a2_step_identifiability': 'Actual hidden step need not equal the representative increment in this model; only rounded coefficient curve is measured.',
        'next_validation_seed': 2026121534,
        'validation_policy': 'New complete guarded input/output after this lock; no fitting, alignment, startup removal, output normalization or coefficients changes.'})
    print('Locked full isolated HP1 model', flush=True)


def full_generate():
    lock = ROOT / 'HP1-FULL-MODEL-LOCK.json'
    data = json.loads(lock.read_text())
    assert data['model_sha256'] == sha(ROOT / 'HP1-model.cpp')
    folder = ROOT / 'full-model-unseen'
    if folder.exists():
        raise FileExistsError(folder)
    folder.mkdir()
    rng = np.random.default_rng(data['next_validation_seed'])
    for index, onset in enumerate((6, 37, 73, 141, 519)):
        x = np.zeros((onset+96, 2), np.float32)
        x[onset:, 1] = (np.arange(96)+1) * 2.0**-15
        x[onset:, 0] = rng.integers(-16, 17, size=96) * 2.0**-30
        if index % 2:
            x[onset::3, 0] = 0
        wavfile.write(folder / f'random_{onset:03}.wav', RATE, x)
    for onset in (11, 89, 263):
        x = np.zeros((onset+96, 2), np.float32)
        x[onset:, 1] = (np.arange(96)+1) * 2.0**-15
        x[onset+np.array([0, 3, 17, 34, 71]), 0] = np.array([1, -2, 4, -8, 16]) * 2.0**-28
        wavfile.write(folder / f'sparse_{onset:03}.wav', RATE, x)
    write(ROOT / 'full-model-unseen-INPUTS.json', {'model_lock_sha256': sha(lock),
        'seed': data['next_validation_seed'], 'inputs': inventory(folder)})
    print('Generated 8 unseen complete-waveform probes', flush=True)


def full_validate():
    lock = ROOT / 'HP1-FULL-MODEL-LOCK.json'
    data = json.loads(lock.read_text())
    assert data['model_sha256'] == sha(ROOT / 'HP1-model.cpp')
    assert json.loads((ROOT / 'full-model-unseen-INPUTS.json').read_text())['model_lock_sha256'] == sha(lock)
    library = ROOT / 'generated-local-HP1-model.dylib'
    command = ['clang++', '-std=c++17', '-O3', '-shared', '-dynamiclib',
        '-isystem', '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
        '-Wl,-exported_symbol,_renderHP1', str(ROOT/'HP1-model.cpp'), '-o', str(library)]
    subprocess.run(command, check=True)
    api = ctypes.CDLL(str(library)).renderHP1
    array = np.ctypeslib.ndpointer(dtype=np.float32, flags='C_CONTIGUOUS')
    api.argtypes = [ctypes.c_int, array, array]
    rows = []
    for path in sorted((ROOT / 'full-model-unseen').glob('*.wav')):
        x = wavfile.read(path)[1]
        y = audio('full-model-unseen-reference-b1', path.stem)
        baseline = audio('full-model-unseen-baseline-b1', path.stem)
        predicted = np.empty_like(x)
        api(len(x), np.ascontiguousarray(x), predicted)
        # The right channel is solely an activity guard. Its complete rendered
        # maximum must remain below HP2 threshold; left is the measured stage.
        guard_peak = float(np.max(abs(y[:, 1])))
        left_peak = float(np.max(abs(y[:, 0])))
        difference = predicted[:, 0].astype(float) - y[:, 0]
        stereo_difference = predicted.astype(float) - y
        baseline_difference = baseline[:, 0].astype(float) - y[:, 0]
        rows.append({'probe': path.name, 'frames': len(x),
            'raw_left_max_error_fs': float(np.max(abs(difference))),
            'raw_left_rmse_fs': float(np.sqrt(np.mean(difference*difference))),
            'baseline_raw_left_max_error_fs': float(np.max(abs(baseline_difference))),
            'baseline_raw_left_rmse_fs': float(np.sqrt(np.mean(baseline_difference*baseline_difference))),
            'exact_left_samples': int(np.count_nonzero(predicted[:, 0] == y[:, 0])),
            'raw_stereo_max_error_fs': float(np.max(abs(stereo_difference))),
            'raw_stereo_rmse_fs': float(np.sqrt(np.mean(stereo_difference*stereo_difference))),
            'active_96_stereo_samples_exact': int(np.count_nonzero(predicted[-96:] == y[-96:])),
            'reference_guard_peak': guard_peak, 'reference_left_peak': left_peak,
            'downstream_asleep_requirement': max(guard_peak, left_peak) < float.fromhex('0x1.4f8bp-17'),
            'input_sha256': sha(path), 'reference_sha256': sha(ROOT/'full-model-unseen-reference-b1/F0'/path.name)})
    write(ROOT / 'full-model-unseen-results.json', {'model_lock_sha256': sha(lock),
        'model_source_sha256': sha(ROOT/'HP1-model.cpp'), 'compile_command': command,
        'model_library_sha256': sha(library), 'rows': rows,
        'worst_raw_left_error_fs': max(r['raw_left_max_error_fs'] for r in rows),
        'worst_complete_raw_stereo_error_fs': max(r['raw_stereo_max_error_fs'] for r in rows),
        'active_stereo_samples_exact': sum(r['active_96_stereo_samples_exact'] for r in rows),
        'active_stereo_samples_total': len(rows)*96*2,
        'mean_raw_left_rmse_fs': float(np.mean([r['raw_left_rmse_fs'] for r in rows])),
        'all_isolation_requirements_pass': all(r['downstream_asleep_requirement'] for r in rows),
        'limitations': 'Isolated HP1 only, not a complete plugin model. Tiny reference additive noise remains. No full product exact-match claim.'})
    print('Fresh complete-waveform worst error', max(r['raw_left_max_error_fs'] for r in rows), flush=True)


def derive_denominator():
    matrix = np.stack([audio('ramp-isolation-reference-b1', f'impulse_{j:03}')[:, 0] * 2**24
                       for j in range(41)], axis=1).astype(np.float32)

    def from_bits(word):
        return np.array([int(word)], np.uint32).view(np.float32)[0]

    def a1_candidates(n, mode):
        b, prev, out = matrix[n, n], matrix[n-1, n-1], matrix[n, n-1]
        guess = np.float32((-2*float(b)-float(out))/float(prev))
        found = []
        for delta in range(-16, 17):
            candidate = from_bits(int(guess.view(np.uint32))+delta)
            prediction = (np.float32(-2*float(b)-float(candidate)*float(prev)) if mode == 'fma'
                          else np.float32(np.float32(-2*b)-np.float32(candidate*prev)))
            if prediction == out:
                found.append(int(candidate.view(np.uint32)))
        return found

    discrimination = [{'phase': n, 'fma_a1_candidate_bits': [f'0x{x:08x}' for x in a1_candidates(n, 'fma')],
                       'separate_a1_candidate_bits': [f'0x{x:08x}' for x in a1_candidates(n, 'separate')]}
                      for n in (30, 31, 32, 33, 40)]
    ends = [a1_candidates(n, 'fma') for n in (31, 32)]
    assert all(len(x) == 1 for x in ends)
    a31, a32 = [from_bits(x[0]) for x in ends]
    step = np.float32(a32-a31)
    initial = np.float32(a32-32*step)
    trials = []
    for di in range(-32, 33):
        for ds in range(-32, 33):
            a, inc = from_bits(int(initial.view(np.uint32))+di), from_bits(int(step.view(np.uint32))+ds)
            curve = []
            for _ in range(33):
                curve.append(a)
                a = np.float32(a+inc)
            ix = np.arange(2, 33)
            predicted = np.float32(-2*matrix[ix, ix].astype(float)-np.array(curve[2:]).astype(float)*matrix[ix-1, ix-1].astype(float))
            observed = matrix[ix, ix-1]
            trials.append({'initial_bits': f'0x{int(from_bits(int(initial.view(np.uint32))+di).view(np.uint32)):08x}',
                'step_bits': f'0x{int(inc.view(np.uint32)):08x}',
                'mismatches': int(np.count_nonzero(predicted != observed)),
                'maximum_scaled_error': float(np.max(abs(predicted-observed))), 'curve': curve})
    exact = [t for t in trials if t['mismatches'] == 0]
    assert len(exact) == 1
    a1 = exact[0]['curve'] + [exact[0]['curve'][-1]]*8

    def two_step(n, a2, mode):
        b = float(matrix[n, n]); p = float(a1[n])*float(matrix[n-1, n-2]); q = float(a2)*float(matrix[n-2, n-2])
        if mode == 'fma_a1_then_a2': return np.float32(float(np.float32(b-p))-q)
        if mode == 'fma_a2_then_a1': return np.float32(float(np.float32(b-q))-p)
        if mode == 'double': return np.float32(b-p-q)
        return np.float32(np.float32(np.float32(b)-np.float32(p))-np.float32(q))

    a2ends = []
    for n in (31, 32):
        guess = np.float32((float(matrix[n,n])-float(a1[n])*float(matrix[n-1,n-2])-float(matrix[n,n-2]))/float(matrix[n-2,n-2]))
        candidates = [int(guess.view(np.uint32))+delta for delta in range(-32, 33)
                      if two_step(n, from_bits(int(guess.view(np.uint32))+delta), 'fma_a1_then_a2') == matrix[n,n-2]]
        assert len(candidates) == 1
        a2ends.append(candidates[0])
    bits_increment = a2ends[1]-a2ends[0]
    a2_initial = a2ends[1]-32*bits_increment
    mode_counts = {}
    for mode in ('fma_a1_then_a2', 'fma_a2_then_a1', 'double', 'separate'):
        mode_counts[mode] = sum(two_step(n, from_bits(a2_initial+min(n,32)*bits_increment), mode) == matrix[n,n-2]
                                for n in range(2,41))
    report = {'a1_adjacent_impulse_arithmetic_discriminator': discrimination,
        'bounded_a1_search': {'start_seed_bits': f'0x{int(initial.view(np.uint32)):08x}',
            'step_seed_bits': f'0x{int(step.view(np.uint32)):08x}', 'each_range_ulp': [-32,32], 'candidates': len(trials),
            'unique_exact_model': {k: v for k,v in exact[0].items() if k!='curve'},
            'top10': [{k:v for k,v in t.items() if k!='curve'} for t in sorted(trials,key=lambda t:(t['mismatches'],t['maximum_scaled_error']))[:10]]},
        'a2_start_bits': f'0x{a2_initial:08x}', 'a2_observed_bit_increment': f'0x{bits_increment:x}',
        'a2_phase31_bits': f'0x{a2ends[0]:08x}', 'a2_phase32_bits': f'0x{a2ends[1]:08x}',
        'two_step_39_samples_exact_by_evaluation_order': {k:int(v) for k,v in mode_counts.items()},
        'limitation': 'Denominator identification conditions on public DF1 numerator shape b1=−2b0,b2=b0 and tested float operation orders. The frozen full model then receives fresh complete-waveform validation.'}
    write(ROOT/'denominator-derivation.json', report)
    print('Derived unique a1 ramp and observable a2 curve', flush=True)


def finalize():
    rows = []
    for folder in sorted(ROOT.glob('*-reference-b*')):
        if not folder.is_dir():
            continue
        baseline_folder = ROOT / folder.name.replace('-reference-', '-baseline-')
        for path in sorted(folder.rglob('*.wav')):
            relative = path.relative_to(folder)
            y = wavfile.read(path)[1].astype(float)
            z = wavfile.read(baseline_folder / relative)[1].astype(float)
            difference = z-y
            rows.append({'render': folder.name, 'file': str(relative),
                'role': 'silence' if path.stem == 'digital_silence' else 'audio',
                'frames': len(y), 'baseline_raw_max_error_fs': float(np.max(abs(difference))),
                'baseline_raw_rmse_fs': float(np.sqrt(np.mean(difference*difference))),
                'reference_peak': float(np.max(abs(y))), 'baseline_peak': float(np.max(abs(z)))})
    write(ROOT / 'all-baseline-raw-metrics.json', {
        'scope': 'All actual baseline/reference pairs; this is diagnostic data, not a promoted full-product candidate comparison.',
        'audio_cases': sum(r['role']=='audio' for r in rows),
        'separate_silence_controls': sum(r['role']=='silence' for r in rows), 'rows': rows})
    schedule = []
    for block in ('1', '31', '63', '64', '65', '64-events'):
        for onset in (0, 1, 30, 31, 32, 62, 63, 64, 65):
            name = f'cold_{onset:03}'
            y = audio(f'schedule-reference-b{block}', name)
            z = audio(f'schedule-baseline-b{block}', name)
            schedule.append({'host_block': block, 'cold_onset': onset,
                'reference_diagonal_gain': float(y[onset,0]/AMP),
                'baseline_diagonal_gain': float(z[onset,0]/AMP),
                'raw_max_baseline_error_fs': float(np.max(abs(z.astype(float)-y)))})
    with (ROOT / 'schedule-diagonal.csv').open('w') as f:
        writer = csv.DictWriter(f, fieldnames=list(schedule[0]))
        writer.writeheader(); writer.writerows(schedule)
    validation = json.loads((ROOT / 'full-model-unseen-results.json').read_text())
    with (ROOT / 'full-model-unseen-results.csv').open('w') as f:
        writer = csv.DictWriter(f, fieldnames=list(validation['rows'][0]))
        writer.writeheader(); writer.writerows(validation['rows'])
    checked, mismatches = 0, []
    for path in sorted(ROOT.glob('*-provenance.json')):
        record = json.loads(path.read_text())
        for category in ('inputs','outputs'):
            for relative, digest in record[category].items():
                checked += 1
                if sha(ROOT / relative) != digest:
                    mismatches.append({'provenance': path.name, 'file': relative})
    model_lock = json.loads((ROOT / 'HP1-FULL-MODEL-LOCK.json').read_text())
    assert model_lock['model_sha256'] == sha(ROOT/'HP1-model.cpp')
    assert not mismatches
    write(ROOT / 'FINAL-HASH-AUDIT.json', {'input_output_hash_checks': checked, 'mismatches': mismatches,
        'reference_binary_matches_declaration': sha(next((REFERENCE/'Contents/MacOS').iterdir())) == json.loads((ROOT/'DECLARATION.json').read_text())['reference_binary_sha256'],
        'full_model_matches_prefresh_lock': True, 'rendered_reference_baseline_pairs': len(rows),
        'recordings_both_versions': len(rows)*2})
    files = {p.name: sha(p) for p in sorted(ROOT.iterdir()) if p.is_file() and
             p.suffix in ('.json','.md','.csv','.log','.cpp') and p.name != 'MANIFEST.json'}
    files['scripts/research_hp_startup_discriminator_v6.py'] = sha(Path(__file__))
    write(ROOT/'MANIFEST.json', {'scope': 'Checkpoint text/research-source inventory; generated WAVs and dylib remain local and are represented by render-provenance hashes.',
        'root': str(ROOT), 'files': files})
    print('Finalized', len(rows), 'actual pairs;', checked, 'hash checks;', len(files), 'checkpoint evidence files', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('generate', 'render', 'inspect', 'holdout', 'ramp-isolation', 'analyze-ramp', 'ramp-future', 'reactivation', 'validate', 'full-lock', 'full-generate', 'full-validate', 'derive-denominator', 'finalize'))
    parser.add_argument('--role', choices=('reference', 'baseline'), default='reference')
    parser.add_argument('--suite', choices=('train-diagonal', 'schedule', 'future-onsets', 'ramp-isolation', 'ramp-future', 'reactivation', 'full-model-unseen'), default='train-diagonal')
    parser.add_argument('--block', type=int, default=64)
    parser.add_argument('--events', action='store_true')
    args = parser.parse_args()
    if args.command == 'generate': generate()
    elif args.command == 'render': render(args.role, args.suite, args.block, args.events)
    elif args.command == 'inspect': inspect()
    elif args.command == 'holdout': holdout()
    elif args.command == 'ramp-isolation': ramp_isolation()
    elif args.command == 'analyze-ramp': analyze_ramp()
    elif args.command == 'ramp-future': ramp_future()
    elif args.command == 'reactivation': reactivation()
    elif args.command == 'validate': validate()
    elif args.command == 'full-lock': full_lock()
    elif args.command == 'full-generate': full_generate()
    elif args.command == 'full-validate': full_validate()
    elif args.command == 'derive-denominator': derive_denominator()
    else: finalize()


if __name__ == '__main__':
    main()
