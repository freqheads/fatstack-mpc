#!/usr/bin/env python3
"""Measure actual VST3 render agreement and separate host consistency controls."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate, correlation_lags


CROSS_PLUGIN_KINDS = {"grid", "matrix"}


def read_audio(path, expected_rate):
    rate, audio = wavfile.read(path)
    if np.issubdtype(audio.dtype, np.integer):
        info = np.iinfo(audio.dtype)
        if audio.dtype == np.uint8:
            audio = (audio.astype(np.float64) - 128.0) / 128.0
        else:
            audio = audio.astype(np.float64) / max(abs(info.min), info.max)
    else:
        audio = np.asarray(audio, dtype=np.float64)
    if rate != expected_rate or audio.ndim != 2 or audio.shape[1] != 2:
        raise ValueError(f"{path}: expected finite stereo audio at {expected_rate} Hz")
    if len(audio) == 0 or not np.isfinite(audio).all():
        raise ValueError(f"{path}: empty or nonfinite audio")
    return audio


def rms(audio):
    return float(np.sqrt(np.mean(audio * audio)))


def amplitude_db(value):
    return float(20.0 * np.log10(max(float(value), 1e-12)))


def relative_residual_db(reference, candidate):
    error = rms(candidate - reference)
    if error == 0.0:
        return -240.0
    return float(20.0 * np.log10(max(error, 1e-12) / max(rms(reference), 1e-12)))


def align(reference, candidate, max_lag):
    """Return overlapping arrays, with correlation(candidate delayed) convention."""
    lag = 0
    energy = np.sum(reference * reference, axis=0)
    channel = int(np.argmax(energy))
    if max_lag > 0 and energy[channel] > 0 and np.any(candidate[:, channel] != 0):
        correlation = correlate(reference[:, channel], candidate[:, channel], method="fft")
        lags = correlation_lags(len(reference), len(candidate))
        valid = np.abs(lags) <= max_lag
        # Absolute correlation also identifies inverted polarity. Raw agreement
        # remains the acceptance test; this alignment is diagnostic only.
        scores = np.abs(correlation[valid])
        valid_lags = lags[valid]
        best = float(np.max(scores))
        # Prefer the smallest shift if several lags are numerically tied.
        tied = np.flatnonzero(np.isclose(scores, best, rtol=1e-12, atol=0.0))
        lag = int(valid_lags[tied[np.argmin(np.abs(valid_lags[tied]))]])
    a = reference[max(lag, 0):]
    b = candidate[max(-lag, 0):]
    length = min(len(a), len(b))
    if length == 0:
        raise ValueError("No overlap after bounded integer-lag alignment")
    return a[:length], b[:length], lag


def compare_audio(reference, candidate, max_lag, tolerance):
    if reference.shape != candidate.shape:
        raise ValueError(f"Render shape mismatch: {reference.shape} versus {candidate.shape}")
    error = candidate - reference
    maximum = float(np.max(np.abs(error)))
    a, b, lag = align(reference, candidate, max_lag)
    denominator = float(np.sum(b * b))
    gain = float(np.sum(a * b) / denominator) if denominator > 0.0 else 0.0
    signed_level = amplitude_db(rms(candidate)) - amplitude_db(rms(reference))
    return {
        "frames": len(reference),
        "exact_equal": bool(np.array_equal(reference, candidate)),
        "numerical_agreement": bool(maximum <= tolerance),
        "max_abs_error": maximum,
        "raw_error_rms_dbfs": amplitude_db(rms(error)),
        "raw_relative_residual_db": relative_residual_db(reference, candidate),
        "reference_rms_dbfs": amplitude_db(rms(reference)),
        "candidate_rms_dbfs": amplitude_db(rms(candidate)),
        "rms_level_signed_error_db": signed_level,
        "rms_level_abs_error_db": abs(signed_level),
        "reference_peak": float(np.max(np.abs(reference))),
        "candidate_peak": float(np.max(np.abs(candidate))),
        "reference_peak_dbfs": amplitude_db(np.max(np.abs(reference))),
        "candidate_peak_dbfs": amplitude_db(np.max(np.abs(candidate))),
        "diagnostic_lag_samples": lag,
        "diagnostic_aligned_relative_residual_db": relative_residual_db(a, b),
        "diagnostic_optimal_candidate_gain": gain,
        "diagnostic_gain_aligned_relative_residual_db": relative_residual_db(a, b * gain),
    }


def summarize(rows):
    if not rows:
        return {"cases": 0}
    result = {
        "cases": len(rows),
        "exact_equal_cases": sum(row["exact_equal"] for row in rows),
        "numerical_agreement_cases": sum(row["numerical_agreement"] for row in rows),
        "numerical_disagreement_cases": sum(not row["numerical_agreement"] for row in rows),
        "maximum_absolute_sample_error": max(row["max_abs_error"] for row in rows),
    }
    for key in (
        "rms_level_abs_error_db", "raw_relative_residual_db",
        "diagnostic_aligned_relative_residual_db",
        "diagnostic_gain_aligned_relative_residual_db",
    ):
        values = np.asarray([row[key] for row in rows], dtype=float)
        result[key] = {"mean": float(np.mean(values)), "median": float(np.median(values)),
                       "minimum": float(np.min(values)), "maximum": float(np.max(values))}
    return result


def identity(manifest):
    controls = [{key: value.get(key) for key in ("id", "name", "normalized", "text", "label")}
                for value in manifest.get("actual_parameters", [])]
    return {
        "plugin": manifest.get("plugin"),
        "plugin_name": manifest.get("plugin_name"),
        "version": manifest.get("plugin_version"),
        "sample_rate": manifest.get("sample_rate"),
        "block_size": manifest.get("buffer_size"),
        "normalized_parameters": manifest.get("normalized_parameters", {}),
        "controls": controls,
        "reported_latency_samples": sorted({int(item["latency_samples"])
                                            for item in manifest.get("files", [])
                                            if "latency_samples" in item}),
    }


def load_setting(path, sample_rate, block_size, check_block=True):
    manifest_path = path / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if float(manifest.get("sample_rate", -1)) != sample_rate:
        raise ValueError(f"{manifest_path}: sample-rate mismatch")
    # Block-consistency controls intentionally compare different block sizes.
    if check_block and int(manifest.get("buffer_size", -1)) != block_size:
        raise ValueError(f"{manifest_path}: block-size mismatch")
    files = {item.name: item for item in path.glob("*.wav")}
    if not files:
        raise ValueError(f"{path}: no WAV files")
    recorded = {item["file"] for item in manifest.get("files", [])}
    if recorded != set(files):
        raise ValueError(f"{manifest_path}: file manifest differs from render files")
    return manifest, files


def markdown(report):
    comparison = report["cross_plugin"]
    non_silence = report["cross_plugin_non_silence"]
    silence = report["cross_plugin_silence"]
    controls = report["controls"]
    lines = [
        "# Actual VST3 equivalence and consistency tests", "",
        "These tests compare the actual built FATSTACK VST3 with the locally installed Sausage Fattener VST3. " + report["candidate_scope"],
        "",
        f"Across {comparison['cases']} cross-plugin cases, {comparison.get('numerical_agreement_cases', 0)} met the raw maximum absolute sample-error tolerance of {report['maximum_absolute_sample_tolerance']:g}; {comparison.get('exact_equal_cases', 0)} were exactly sample-equal.",
        "",
        f"That total includes {silence['cases']} silence cases. Among the {non_silence['cases']} non-silence cases, {non_silence.get('numerical_agreement_cases', 0)} met the numerical tolerance and {non_silence.get('exact_equal_cases', 0)} were exactly sample-equal. Silence agreement does not establish agreement on audible material.",
    ]
    if not comparison["cases"]:
        lines += ["", "No cross-plugin cases were measured; consistency controls alone cannot establish equivalence."]
    elif comparison.get("numerical_disagreement_cases", 0):
        lines += ["", "**The measured outputs do not establish numerical equivalence. Exact sonic equivalence cannot be claimed.**"]
    else:
        lines += ["", "All measured cases meet the stated numerical criterion. A finite test suite does not prove universal numerical or perceptual identity."]
    lines += ["", "## Silence separated from audio", "",
              "Overall counts are preserved; non-silence errors are reported separately so silence passes do not imply audio equivalence.", "",
              "| Cohort | Cases | Exact / numerical agreement | Mean / median absolute RMS level error (dB) | Median raw relative residual (dB) | Maximum sample error |",
              "|---|---:|---:|---:|---:|---:|"]
    for name, group in (("All cross-plugin", comparison), ("Non-silence", non_silence), ("Silence", silence)):
        if not group["cases"]:
            lines.append(f"| {name} | 0 | 0 / 0 | n/a | n/a | n/a |")
            continue
        level = group["rms_level_abs_error_db"]
        lines.append(f"| {name} | {group['cases']} | {group['exact_equal_cases']} / {group['numerical_agreement_cases']} | {level['mean']:.3f} / {level['median']:.3f} | {group['raw_relative_residual_db']['median']:.3f} | {group['maximum_absolute_sample_error']:.6g} |")
    lines += [
        "", "## Cross-plugin results", "",
        "| Run | Rate / block | Cases | Exact / numerical agreement | Mean absolute RMS level error (dB) | Maximum sample error |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for name, run in report["by_run"].items():
        if run["kind"] not in CROSS_PLUGIN_KINDS:
            continue
        group = run["summary"]
        lines.append(f"| {name} | {run['sample_rate']} / {run['block_size']} | {group['cases']} | {group['exact_equal_cases']} / {group['numerical_agreement_cases']} | {group['rms_level_abs_error_db']['mean']:.3f} | {group['maximum_absolute_sample_error']:.6g} |")
    lines += [
        "", "## Repeatability and block-consistency controls", "",
        f"The {controls['cases']} control cases below compare repeat renders or block-size variants of one plugin. They are excluded from the cross-plugin agreement counts.", "",
        "| Control run | Kind | Cases | Exact / numerical agreement | Maximum sample error |",
        "|---|---|---:|---:|---:|",
    ]
    for name, run in report["by_run"].items():
        if run["kind"] in CROSS_PLUGIN_KINDS:
            continue
        group = run["summary"]
        lines.append(f"| {name} | {run['kind']} | {group['cases']} | {group['exact_equal_cases']} / {group['numerical_agreement_cases']} | {group['maximum_absolute_sample_error']:.6g} |")
    if comparison["cases"]:
        worst = sorted((row for row in report["rows"] if row["cross_plugin"]),
                       key=lambda row: row["rms_level_abs_error_db"], reverse=True)[:8]
        lines += ["", "## Largest measured level differences", "",
                  "| Run | Setting | Probe | Absolute RMS level error (dB) | Raw relative residual (dB) |",
                  "|---|---|---|---:|---:|"]
        for row in worst:
            lines.append(f"| {row['run']} | {row['setting']} | {row['probe']} | {row['rms_level_abs_error_db']:.3f} | {row['raw_relative_residual_db']:.3f} |")
    lines += [
        "", "## Method and interpretation", "",
        f"- Raw sample equality and a maximum absolute sample error of at most {report['maximum_absolute_sample_tolerance']:g} are separate tests. The latter is a numerical comparison tolerance, not an audibility threshold or a definition of exact identity.",
        "- Input sample rate, channel count, render boundaries, finite samples, manifest file sets, and paired output lengths are checked before analysis. Control identities and normalized settings are preserved in results.json.",
        "- Reference Gain remains at its factory normalized midpoint (0.5); FATSTACK input Gain and Output are 0 dB. The reference exposes no calibrated dB text mapping. These are specified knob positions rather than demonstrated matched gain calibration.",
        "- Raw level and residual metrics apply no gain normalization or latency compensation. Residuals are relative to reference RMS; amplitude ratios use a 1e-12 floor. Exactly zero residual is displayed as -240 dB, including pairs of silence.",
        "- Bounded integer-lag alignment and least-squares candidate gain are diagnostics only. They cannot turn a failed raw agreement test into a pass. Periodic probes can have ambiguous lag estimates; gain fitting may also invert polarity or trivially suppress a silent-reference mismatch.",
        f"- Alignment is bounded to ±{report['diagnostic_max_lag_samples']} samples and uses the reference channel with greatest energy. Silence is left unshifted. Signed lags indicate samples removed from the reference for positive lags or candidate for negative lags.",
        "- Repeated-reference renders establish host/plugin repeatability. Block-consistency controls assess one plugin across block sizes. Neither establishes equivalence between different plugins.",
        "- Synthetic and procedurally generated audio are not substitutes for blind listening on representative recorded music. No universal perceptual identity claim follows from this suite.",
        "", "Detailed per-case metrics are in results.json and cases.csv. Aggregates by run, setting, and probe family are available in results.json.", "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--max-lag", type=int, default=64)
    parser.add_argument("--tolerance", type=float, default=1e-6)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if args.max_lag < 0 or not np.isfinite(args.tolerance) or args.tolerance < 0:
        parser.error("max-lag and tolerance must be nonnegative and finite")
    if args.output.exists() and any(args.output.iterdir()) and not args.overwrite:
        raise FileExistsError(f"{args.output}: use a fresh directory or --overwrite")
    plan = json.loads(args.index.read_text())
    if not plan.get("runs"):
        raise ValueError("Index contains no runs")
    rows, identities, by_run = [], {}, {}
    root = args.index.resolve().parent
    for run in plan["runs"]:
        name, kind = run["name"], run["kind"]
        if name in by_run:
            raise ValueError(f"Duplicate run name: {name}")
        rate, block = int(run["sample_rate"]), int(run["block_size"])
        reference, candidate = root / run["reference"], root / run["candidate"]
        ref_settings = {path.name: path for path in reference.iterdir() if path.is_dir()}
        candidate_settings = {path.name: path for path in candidate.iterdir() if path.is_dir()}
        if not ref_settings or set(ref_settings) != set(candidate_settings):
            raise ValueError(f"{name}: setting directories differ or are empty")
        run_rows, run_identities = [], {}
        for setting in sorted(ref_settings):
            check_block = kind in CROSS_PLUGIN_KINDS or kind == "repeat"
            ref_manifest, ref_files = load_setting(ref_settings[setting], rate, block, check_block)
            cand_manifest, cand_files = load_setting(candidate_settings[setting], rate, block, check_block)
            if set(ref_files) != set(cand_files):
                raise ValueError(f"{name}/{setting}: paired probe names differ")
            run_identities[setting] = {"reference": identity(ref_manifest), "candidate": identity(cand_manifest)}
            for probe in sorted(ref_files):
                a, b = read_audio(ref_files[probe], rate), read_audio(cand_files[probe], rate)
                row = {"run": name, "kind": kind, "cross_plugin": kind in CROSS_PLUGIN_KINDS,
                       "sample_rate": rate, "block_size": block, "setting": setting,
                       "probe": probe, "probe_family": Path(probe).stem.split("_")[0]}
                row.update(compare_audio(a, b, args.max_lag, args.tolerance))
                rows.append(row)
                run_rows.append(row)
        identities[name] = run_identities
        by_run[name] = {"kind": kind, "sample_rate": rate, "block_size": block,
                        "summary": summarize(run_rows)}
        print(f"Compared {name}: {len(run_rows)} {'cross-plugin' if kind in CROSS_PLUGIN_KINDS else 'control'} cases", flush=True)
    cross = [row for row in rows if row["cross_plugin"]]
    non_silence = [row for row in cross if row["probe"] != "silence.wav"]
    silence = [row for row in cross if row["probe"] == "silence.wav"]
    controls = [row for row in rows if not row["cross_plugin"]]
    report = {
        "index": str(args.index.resolve()),
        "candidate_scope": plan.get("candidate_identity", "Actual built FATSTACK VST3; fitted Python coefficients remain unapplied"),
        "maximum_absolute_sample_tolerance": args.tolerance,
        "diagnostic_max_lag_samples": args.max_lag,
        "acceptance_uses_raw_outputs": True,
        "cross_plugin": summarize(cross),
        "cross_plugin_non_silence": summarize(non_silence),
        "cross_plugin_silence": summarize(silence),
        "controls": summarize(controls),
        "by_run": by_run,
        "by_setting": {name: summarize([row for row in cross if row["setting"] == name])
                       for name in sorted({row["setting"] for row in cross})},
        "by_probe_family": {name: summarize([row for row in cross if row["probe_family"] == name])
                            for name in sorted({row["probe_family"] for row in cross})},
        "control_identities": identities, "rows": rows,
    }
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    with (args.output / "cases.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (args.output / "REPORT.md").write_text(markdown(report))
    print(json.dumps({"cross_plugin": report["cross_plugin"],
                      "cross_plugin_non_silence": report["cross_plugin_non_silence"],
                      "cross_plugin_silence": report["cross_plugin_silence"], "controls": report["controls"],
                      "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
