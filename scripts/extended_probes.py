#!/usr/bin/env python3
"""Generate deterministic synthetic stereo probes for plugin equivalence checks."""
import argparse
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile


SEED = 20261214
NOISE_RATE = 96000


def generate(sample_rate, seconds):
    # Deliberately exercise the host's short final block without changing the
    # nominal signal duration. The analytic envelopes are zero in this tail.
    frames = int(round(seconds * sample_rate)) + 17
    if frames % 128 == 0:
        frames += 1
    t = np.arange(frames, dtype=np.float64) / sample_rate
    fade = np.clip(np.minimum(t / 0.01, (seconds - t) / 0.02), 0.0, 1.0)

    # All rates use one seeded 96 kHz noise realization resampled to the target
    # clock, so cross-rate tests retain the same physical noise stimulus.
    rng = np.random.default_rng(SEED)
    source = rng.standard_normal((math.ceil((seconds + 0.1) * NOISE_RATE), 2))
    source = signal.sosfilt(signal.butter(6, 18000, fs=NOISE_RATE, output="sos"), source, axis=0)
    ratio = Fraction(sample_rate, NOISE_RATE)
    noise = signal.resample_poly(source, ratio.numerator, ratio.denominator, axis=0)[:frames]
    high_noise = signal.sosfilt(signal.butter(2, 2500, btype="highpass", fs=sample_rate, output="sos"), noise, axis=0)
    probes = {}

    def add(name, samples, description, **metadata):
        audio = np.asarray(samples, dtype=np.float32)
        if audio.shape != (frames, 2) or not np.isfinite(audio).all():
            raise ValueError(f"Invalid generated audio: {name}")
        probes[name] = (audio, {"description": description, **metadata})

    add("silence", np.zeros((frames, 2)), "Digital silence: detects DC, self-noise, and finite-output issues.")

    impulses = np.zeros((frames, 2))
    for channel, fractions in enumerate(((0.08, 0.31, 0.54, 0.77), (0.17, 0.40, 0.63, 0.86))):
        for fraction, amplitude in zip(fractions, (0.25, -0.25, 0.9, -0.9)):
            impulses[int(round(fraction * seconds * sample_rate)), channel] = amplitude
    add("signed_impulses", impulses, "Separated signed, single-target-sample impulses in alternating channels.",
        amplitudes=[0.25, -0.25, 0.9, -0.9], impulse_width_samples=1)

    frequencies = (37, 137, 431, 997, 3109, 8209, 14003)
    quiet = np.column_stack([
        sum(np.sin(2 * np.pi * hz * t + channel * (index + 1) * 0.31)
            for index, hz in enumerate(frequencies)) / len(frequencies)
        for channel in range(2)]) * 0.0316227766 * fade[:, None]
    add("quiet_multitone", quiet, "Quiet inharmonic multitone tests low-level transfer and harmonic generation.",
        frequencies_hz=list(frequencies), analytic_scale=0.0316227766)

    loud = np.column_stack([
        0.25 * np.sin(2 * np.pi * 19000 * t + channel * 0.2)
        + 0.25 * np.sin(2 * np.pi * 20000 * t - channel * 0.3)
        + 0.18 * np.sin(2 * np.pi * 997 * t)
        + 0.12 * np.sin(2 * np.pi * 55 * t)
        for channel in range(2)]) * fade[:, None]
    add("loud_multitone_imd", loud, "Loud 19/20 kHz pair plus 997/55 Hz tests intermodulation and aliasing.",
        frequencies_hz=[55, 997, 19000, 20000])

    add("independent_broadband_noise", 0.18 * noise * fade[:, None],
        "Independent stereo seeded noise, low-pass filtered at 18 kHz before resampling.")

    left_only = np.zeros((frames, 2))
    left_only[:, 0] = (0.15 * noise[:, 0] + 0.18 * np.sin(2 * np.pi * 997 * t)) * fade
    left_only[t >= seconds * 0.72] = 0.0
    add("left_only_excitation", left_only, "Left-only noise/tone excitation followed by silence; right input is exactly zero.",
        excitation_end_seconds=seconds * 0.72)

    base = np.sin(2 * np.pi * 997 * t)
    left_level = np.where((t >= seconds * 0.25) & (t < seconds * 0.65), 0.85, 0.035)
    right_level = np.where((t >= seconds * 0.48) & (t < seconds * 0.82), 0.12, 0.025)
    linked = np.column_stack((left_level * base, right_level * np.sin(2 * np.pi * 431 * t))) * fade[:, None]
    add("unequal_stereo_transients", linked, "Unequal, staggered channel level changes test stereo dynamics linking.",
        left_levels=[0.035, 0.85], right_levels=[0.025, 0.12])

    music = np.zeros((frames, 2))
    bass_notes = (55.0, 55.0, 65.406391, 73.416192, 48.999429, 55.0)
    for beat, onset in enumerate(np.arange(0.0, seconds, 0.5)):
        age = np.maximum(t - onset, 0.0)
        active = t >= onset
        kick_phase = 2 * np.pi * (48 * age + 62 * 0.028 * (1 - np.exp(-age / 0.028)))
        kick = 0.65 * np.sin(kick_phase) * np.exp(-18 * age) * (1 - np.exp(-1000 * age)) * active
        note = bass_notes[beat % len(bass_notes)]
        bass = sum(np.sin(2 * np.pi * note * harmonic * age) / harmonic
                   for harmonic in range(1, 9)) * 0.12 * np.exp(-7 * age) * (1 - np.exp(-500 * age)) * active
        music += np.column_stack((kick + bass, kick + 0.95 * bass))
        if beat % 2:
            snare = 0.22 * high_noise * (np.exp(-30 * age) * active)[:, None]
            music += snare
    for onset in np.arange(0.0, seconds, 0.25):
        age = np.maximum(t - onset, 0.0)
        music += 0.07 * high_noise * (np.exp(-85 * age) * (t >= onset))[:, None]
    add("synthetic_drum_bass_loop", 0.8 * music * fade[:, None],
        "Procedural kick/snare/hi-hat and harmonic bass loop; synthetic test material, not a blind music listening test.",
        tempo_bpm=120, synthetic_music=True, bass_frequencies_hz=list(bass_notes))

    pluck = np.zeros((frames, 2))
    notes = (220.0, 261.625565, 329.627557, 293.664768, 391.995436, 329.627557)
    for index, onset in enumerate(np.arange(0.0, seconds, 0.5)):
        age = np.maximum(t - onset, 0.0)
        envelope = np.exp(-age / 0.18) * (1 - np.exp(-age / 0.002)) * (t >= onset)
        for channel in range(2):
            note = notes[index % len(notes)] * (1.0 + channel * 0.002)
            pluck[:, channel] += 0.22 * sum(np.sin(2 * np.pi * note * harmonic * age) / harmonic ** 1.6
                                           for harmonic in range(1, 13)) * envelope
    pluck += 0.025 * np.column_stack((np.sin(2 * np.pi * 55 * t), np.sin(2 * np.pi * 55.11 * t)))
    add("synthetic_harmonic_pluck", pluck * fade[:, None],
        "Deterministic harmonic pluck/synth sequence with slight stereo detuning; synthetic test material.",
        tempo_bpm=120, synthetic_music=True, note_frequencies_hz=list(notes))

    recovery = np.column_stack((0.025 * np.sin(2 * np.pi * 997 * t), 0.025 * np.sin(2 * np.pi * 431 * t)))
    for fraction, duration_fraction, amplitude in ((0.18, 0.04, 2.5), (0.45, 0.025, -3.0)):
        mask = (t >= seconds * fraction) & (t < seconds * (fraction + duration_fraction))
        recovery[mask, 0] += amplitude
        recovery[mask, 1] += amplitude * 0.55
    recovery *= fade[:, None]
    recovery[t >= seconds * 0.67] = 0.0
    add("overload_recovery", recovery, "Above-full-scale signed transient overloads, quiet carrier recovery, then digital silence.",
        overload_left_amplitudes=[2.5, -3.0], silence_start_seconds=seconds * 0.67)
    return frames, probes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-rate", type=int, choices=(44100, 48000, 96000), default=44100)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seconds", type=float, default=3.0)
    args = parser.parse_args()
    if not np.isfinite(args.seconds) or not 1 <= args.seconds <= 60:
        parser.error("--seconds must be finite and between 1 and 60")
    frames, probes = generate(args.sample_rate, args.seconds)
    args.out.mkdir(parents=True, exist_ok=True)
    if (args.out / "manifest.json").exists() or any((args.out / f"{name}.wav").exists() for name in probes):
        raise FileExistsError("Choose a fresh output directory; generated probes are never overwritten")
    records = []
    for name, (audio, metadata) in probes.items():
        path = args.out / f"{name}.wav"
        wavfile.write(path, args.sample_rate, audio)
        records.append({"file": path.name, **metadata, "peak": float(np.max(np.abs(audio))),
                        "channel_peaks": np.max(np.abs(audio), axis=0).tolist(),
                        "rms": float(np.sqrt(np.mean(audio.astype(np.float64) ** 2))),
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    manifest = {"generator": "scripts/extended_probes.py", "schema_version": 1,
                "sample_rate": args.sample_rate, "channels": 2, "sample_format": "IEEE float32",
                "frames": frames, "frames_mod_128": frames % 128, "nominal_seconds": args.seconds,
                "actual_seconds": frames / args.sample_rate, "seed": SEED,
                "canonical_noise_rate": NOISE_RATE,
                "level_normalization": "none; analytic coefficients only",
                "music_scope": "Procedural synthetic stimuli; no copyrighted/external media or blind-listening evidence.",
                "files": records}
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"Generated {len(probes)} probes at {args.sample_rate} Hz, {frames} frames (mod 128 = {frames % 128}): {args.out}")


if __name__ == "__main__":
    main()
