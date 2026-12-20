#!/usr/bin/env python3
"""Generate, host, and compare full-band black-box VST3 validation probes."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile
from scipy.signal import chirp, welch


RATES = (44100, 48000, 96000)
SETTINGS = [(f, c) for f in (0, 50, 100) for c in (0, 50, 100)]


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def generate(root):
    for sr in RATES:
        folder = root / f"input-{sr}"
        if folder.exists() and any(folder.iterdir()):
            raise FileExistsError(f"Use a fresh input directory: {folder}")
        folder.mkdir(parents=True, exist_ok=True)
        duration = 4.0
        frames = int(duration * sr)
        time = np.arange(frames) / sr
        fade = np.minimum(1.0, np.minimum(time / .01, (duration - time) / .01))
        rng = np.random.default_rng(2026121407)
        noise = rng.normal(size=(frames, 2)) * fade[:, None]
        noise *= .001 / np.max(np.abs(noise))
        sweep = np.column_stack([chirp(time, 20, duration, .49 * sr,
                                      method="logarithmic", phi=phase)
                                 for phase in (0, 90)]) * fade[:, None]
        probes = {"quiet_fullband_noise": noise,
                  "quiet_logchirp": .001 * sweep,
                  "moderate_logchirp": .2 * sweep}
        records = []
        for name, samples in probes.items():
            samples = np.pad(samples, ((0, 17), (0, 0))).astype(np.float32)
            path = folder / f"{name}.wav"
            wavfile.write(path, sr, samples)
            records.append({"file": path.name, "frames": len(samples),
                            "peak": float(np.max(abs(samples))),
                            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        write_json(folder / "manifest.json", {
            "generator": "scripts/spectrum_validation.py", "sample_rate": sr,
            "duration_seconds": duration, "tail_samples": 17, "channels": 2,
            "chirp_start_hz": 20, "chirp_end_hz": .49 * sr,
            "noise_spectrum": "Independent stereo white noise up to Nyquist",
            "seed": 2026121407, "files": records})
        print(f"Generated 3 full-band probes at {sr} Hz", flush=True)
    for role in ("reference", "candidate"):
        cases = []
        for fatness, color in SETTINGS:
            parameters = ({"0": fatness / 100, "1": color / 100, "2": .5}
                          if role == "reference" else
                          {"Output": .8, "Fatness": fatness / 100,
                           "Color": color / 100, "Gain": .5})
            cases.append({"name": f"F{fatness}_C{color}_G0", "parameters": parameters})
        write_json(root / f"plan-{role}.json", {"cases": cases})


def render(root, host, plugin, role, label=None):
    label = label or role
    if not label or any(character not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for character in label):
        raise ValueError("render label must contain letters, numbers, hyphens, or underscores")
    for sr in RATES:
        command = [str(host.resolve()), "--plugin", str(plugin.resolve()),
                   "--input", str((root / f"input-{sr}").resolve()),
                   "--output", str((root / f"{label}-{sr}").resolve()),
                   "--plan", str((root / f"plan-{role}.json").resolve()),
                   "--sample-rate", str(sr), "--block-size", "128", "--warmup-cycles", "1"]
        log_path = root / f"render-{label}-{sr}.log"
        with log_path.open("w") as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
        checksums = []
        for case in sorted((root / f"{label}-{sr}").iterdir()):
            manifest = json.loads((case / "manifest.json").read_text())
            files = sorted(case.glob("*.wav"))
            if len(files) != 3 or len(manifest["files"]) != 3:
                raise ValueError(f"Incomplete render: {case}")
            if manifest["sample_rate"] != sr or manifest.get("warmup_cycles") != 1:
                raise ValueError(f"Wrong rate or warm-up settings: {case}")
            checksums.extend({"file": str(p.relative_to(root)), "bytes": p.stat().st_size,
                              "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                             for p in files)
        if len(checksums) != 27:
            raise ValueError(f"Expected 27 renders at {sr} Hz")
        write_json(root / f"checksums-{label}-{sr}.json", {
            "plugin": str(plugin.resolve()), "sample_rate": sr, "files": checksums})
        print(f"Rendered and checked {role}: {sr} Hz, 27 WAVs", flush=True)


def read(path, sr):
    rate, audio = wavfile.read(path)
    audio = np.asarray(audio, dtype=np.float64)
    if rate != sr or audio.ndim != 2 or audio.shape[1] != 2 or not np.isfinite(audio).all():
        raise ValueError(f"Expected finite stereo WAV at {sr} Hz: {path}")
    return audio


def power_db(power):
    return float(10 * np.log10(max(float(power), 1e-30)))


def band_metrics(frequencies, reference, candidate, error, low, high,
                 signal_floor_dbfs=-120.0):
    mask = (frequencies >= low) & (frequencies < high)
    if not mask.any():
        raise ValueError(f"Empty spectral band {low}..{high}")
    spacing = frequencies[1] - frequencies[0]
    pr, pc, pe = [float(np.sum(power[mask]) * spacing)
                  for power in (reference, candidate, error)]
    reference_level = power_db(pr)
    candidate_level = power_db(pc)
    eligible = reference_level >= signal_floor_dbfs
    return {"low_hz": low, "high_hz": high, "reference_power": pr,
            "candidate_power": pc, "error_power": pe,
            "reference_power_dbfs": reference_level,
            "candidate_power_dbfs": candidate_level,
            "error_power_dbfs": power_db(pe),
            "reference_signal_above_floor": eligible,
            "candidate_signal_above_floor": candidate_level >= signal_floor_dbfs,
            "candidate_energy_in_low_reference_band": not eligible and candidate_level >= signal_floor_dbfs,
            "level_summary_eligible": eligible,
            "level_error_db": candidate_level - reference_level,
            "absolute_level_error_db": abs(candidate_level - reference_level),
            "relative_wave_mse": pe / max(pr, 1e-30),
            "relative_wave_mse_db": power_db(pe) - power_db(pr)}


def analyze(reference, candidate, output, sr, signal_floor_dbfs=-120.0):
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"Use a fresh analysis directory: {output}")
    output.mkdir(parents=True, exist_ok=True)
    rows, fine_rows, cases = [], [], []
    for fatness, color in SETTINGS:
        name = f"F{fatness}_C{color}_G0"
        a, b = reference / name, candidate / name
        for folder in (a, b):
            manifest = json.loads((folder / "manifest.json").read_text())
            if manifest["sample_rate"] != sr or manifest.get("warmup_cycles") != 1:
                raise ValueError(f"Mismatched rate/warm-up: {folder}")
        left = {p.name: p for p in a.glob("*.wav")}
        right = {p.name: p for p in b.glob("*.wav")}
        if set(left) != set(right) or len(left) != 3:
            raise ValueError(f"Probe set mismatch in {name}")
        for probe in sorted(left):
            x, y = read(left[probe], sr), read(right[probe], sr)
            if x.shape != y.shape:
                raise ValueError("Render boundaries differ")
            spectra = []
            for samples in (x, y, y - x):
                # Center analysis windows over both boundaries. Without this
                # extension, Welch drops a partial final window and can omit
                # the high-frequency end of a logarithmic chirp entirely.
                padded = np.pad(samples, ((16384, 16384), (0, 0)))
                frequencies, power = welch(padded, fs=sr, nperseg=32768,
                                            noverlap=16384, axis=0, detrend=False,
                                            scaling="density")
                spectra.append(np.mean(power, axis=1))
            base = {"setting": name, "probe": probe, "sample_rate": sr}
            edges = [20., 31.5, 50., 80., 125., 200., 315., 500., 800., 1250.,
                     2000., 3150., 5000., 8000., 12500., 16000., 20000., .49 * sr]
            bands = [(f"band-{low:g}-{high:g}", low, high)
                     for low, high in zip(edges[:-1], edges[1:])]
            bands += [("audible", 20., 20000.), ("ultrasonic", 20000., .49 * sr),
                      ("near-nyquist", .45 * sr, .49 * sr)]
            for label, low, high in bands:
                rows.append({**base, "band": label,
                             **band_metrics(frequencies, *spectra, low, high,
                                            signal_floor_dbfs)})
            fine_edges = np.geomspace(20., .49 * sr, 97)
            for low, high in zip(fine_edges[:-1], fine_edges[1:]):
                # At very low frequencies, neighboring narrow log bands may
                # contain no FFT bin; skip them rather than fabricate power.
                if np.any((frequencies >= low) & (frequencies < high)):
                    fine_rows.append({**base, **band_metrics(frequencies, *spectra,
                                                            float(low), float(high),
                                                            signal_floor_dbfs)})
            cases.append({**base, "frames": len(x),
                          "maximum_absolute_sample_error": float(np.max(abs(x - y)))})
    summary = {}
    for label in ("audible", "ultrasonic", "near-nyquist"):
        group = [v for v in rows if v["band"] == label]
        eligible = [v for v in group if v["level_summary_eligible"]]
        summary[label] = {"cases": len(group), "eligible_cases": len(eligible),
                          "excluded_low_reference_cases": len(group) - len(eligible),
                          "candidate_energy_in_low_reference_cases": sum(v["candidate_energy_in_low_reference_band"] for v in group),
                          "mean_absolute_band_level_error_db": float(np.mean([v["absolute_level_error_db"] for v in eligible])) if eligible else None,
                          "median_absolute_band_level_error_db": float(np.median([v["absolute_level_error_db"] for v in eligible])) if eligible else None,
                          "median_relative_wave_mse_db": float(np.median([v["relative_wave_mse_db"] for v in eligible])) if eligible else None}
    report = {"sample_rate": sr, "reference": str(reference.resolve()),
              "candidate": str(candidate.resolve()), "warmup_cycles": 1,
              "welch_nperseg": 32768, "welch_noverlap": 16384,
              "welch_boundary_padding": "16384 zero samples at each boundary before analysis; audio files unchanged",
              "welch_original_sample_coverage": "All original samples occur in nonzero-weight analysis windows",
              "signal_floor_dbfs": signal_floor_dbfs,
              "summary_eligibility": "Reference band power must meet signal floor; all raw metrics remain preserved",
              "power_floor": 1e-30, "gain_normalization": False,
              "latency_compensation": False, "summary": summary,
              "cases": cases, "bands": rows}
    write_json(output / "results.json", report)
    for name, records in (("bands.csv", rows), ("spectra.csv", fine_rows)):
        with (output / name).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    lines = [f"# Full-band comparison at {sr} Hz", "",
             "Nine Fatness/Color settings, three full-band probes, one active warm-up cycle per render.",
             "Quiet white noise reaches Nyquist; logarithmic chirps cover 20 Hz to 49% of sample rate at quiet and moderate levels.", "",
             "| Region | Cases / eligible | Mean absolute band-level error (dB) | Median relative waveform MSE (dB) |",
             "|---|---:|---:|---:|"]
    for label, values in summary.items():
        level = values['mean_absolute_band_level_error_db']
        residual = values['median_relative_wave_mse_db']
        lines.append(f"| {label} | {values['cases']} / {values['eligible_cases']} | {level:.4f} | {residual:.4f} |"
                     if level is not None else
                     f"| {label} | {values['cases']} / 0 | n/a | n/a |")
    lines += ["", "Band levels integrate Welch power spectral density equally over both channels. Relative waveform MSE integrates the spectrum of candidate minus reference, divided by reference power in that band. No alignment or gain fitting is applied. Lower errors and more-negative relative MSE indicate closer agreement.",
              "", "The PSD analysis pads 16384 zeros on both sides before overlapping Hann windows, so the final partial audio block and the end of each frequency sweep contribute. This analysis extension does not alter the rendered audio.",
              "", f"Summary statistics exclude reference band powers below {signal_floor_dbfs:g} dBFS. These low-reference or effectively unexcited bands are flagged in the CSV/JSON, and all their raw levels and residuals are retained. Candidate silence never excludes an otherwise excited reference band. Candidate energy above the floor in a low-reference band is separately flagged; exclusion is not a passing result.",
              "", "Detailed octave-like bands are in bands.csv; 96 logarithmically spaced frequency cells are in spectra.csv (empty low-frequency cells are omitted). Absolute power has a 1e-30 floor. These measurements characterize tested inputs and settings; they do not prove exact or perceptual identity.", ""]
    (output / "REPORT.md").write_text("\n".join(lines))
    print(json.dumps({"sample_rate": sr, "summary": summary, "output": str(output)}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    generator = sub.add_parser("generate")
    generator.add_argument("--root", type=Path, required=True)
    renderer = sub.add_parser("render")
    renderer.add_argument("--root", type=Path, required=True)
    renderer.add_argument("--host", type=Path, required=True)
    renderer.add_argument("--plugin", type=Path, required=True)
    renderer.add_argument("--role", choices=("reference", "candidate"), required=True)
    renderer.add_argument("--label", help="distinct output label for successive candidate builds")
    analysis = sub.add_parser("analyze")
    analysis.add_argument("--reference", type=Path, required=True)
    analysis.add_argument("--candidate", type=Path, required=True)
    analysis.add_argument("--output", type=Path, required=True)
    analysis.add_argument("--sample-rate", type=int, choices=RATES, required=True)
    analysis.add_argument("--signal-floor-dbfs", type=float, default=-120.0)
    args = parser.parse_args()
    if args.command == "generate":
        generate(args.root)
    elif args.command == "render":
        render(args.root, args.host, args.plugin, args.role, args.label)
    else:
        if not np.isfinite(args.signal_floor_dbfs) or not -300 <= args.signal_floor_dbfs <= 0:
            parser.error("signal-floor-dbfs must be finite and between -300 and 0")
        analyze(args.reference, args.candidate, args.output, args.sample_rate,
                args.signal_floor_dbfs)


if __name__ == "__main__":
    main()
