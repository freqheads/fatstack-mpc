#!/usr/bin/env python3
"""Evaluate baseline/fitted FATSTACK models against reference probes."""
import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from compare import read, SR
from tune import BASE, HI, LO, NAMES, TAPS, features, render


METRICS = (
    "rms_level_abs_error_db",
    "local_envelope_rmse_db",
    "band_spectral_rmse_db",
    "weighted_feature_score",
)
SETTING = re.compile(r"F(\d+(?:\.\d+)?)_C(\d+(?:\.\d+)?)_G([+-]?\d+(?:\.\d+)?)")


def rms_db(x):
    return float(20 * np.log10(max(float(np.sqrt(np.mean(x * x))), 1e-12)))


def metrics(candidate, target, target_features):
    predicted = features(candidate)
    difference = predicted - target_features
    # features() flattens all two-channel RMS windows before the nine bands.
    frames = (len(candidate) - 1024) // 512 + 1
    rms_count = frames * candidate.shape[1]
    if len(predicted) != rms_count * 10:
        raise ValueError("Feature layout differs from the expected RMS + nine bands")
    level_difference = rms_db(candidate) - rms_db(target)
    return {
        "rms_dbfs": rms_db(candidate),
        "rms_level_signed_error_db": level_difference,
        "rms_level_abs_error_db": abs(level_difference),
        "local_envelope_rmse_db": float(np.sqrt(np.mean((20 * difference[:rms_count]) ** 2))),
        # Spectral features carry 0.5 * log10(amplitude), hence factor 40.
        "band_spectral_rmse_db": float(np.sqrt(np.mean((40 * difference[rms_count:]) ** 2))),
        "weighted_feature_score": float(np.sqrt(np.mean((difference / np.sqrt(difference.size)) ** 2))),
        "feature_count": int(difference.size),
    }


def aggregate(rows):
    result = {"cases": len(rows)}
    for metric in METRICS:
        result[metric] = {}
        for version in ("baseline", "tuned"):
            values = np.asarray([row[f"{version}_{metric}"] for row in rows], dtype=float)
            result[metric][version] = {
                "mean": float(np.mean(values)),
                "median": float(np.median(values)),
            }
        before = result[metric]["baseline"]["mean"]
        after = result[metric]["tuned"]["mean"]
        result[metric]["mean_reduction_percent"] = float(100 * (1 - after / before)) if before > 0 else None
    counts = np.asarray([row["feature_count"] for row in rows], dtype=float)
    result["pooled_weighted_feature_score"] = {}
    for version in ("baseline", "tuned"):
        scores = np.asarray([row[f"{version}_weighted_feature_score"] for row in rows])
        # Exactly reproduces tune.score() on concatenated per-case residuals.
        result["pooled_weighted_feature_score"][version] = float(np.sqrt(np.sum(scores * scores * counts) / np.sum(counts)))
    before = result["pooled_weighted_feature_score"]["baseline"]
    after = result["pooled_weighted_feature_score"]["tuned"]
    result["pooled_weighted_feature_score"]["reduction_percent"] = float(100 * (1 - after / before)) if before > 0 else None
    return result


def format_value(value):
    return "n/a" if value is None else f"{value:.3f}"


def markdown(report):
    independent_settings = report.get("settings_fully_held_out", True)
    setting_scope = "fully held-out control settings" if independent_settings else "control settings (including fitting settings, using new probes)"
    lines = [
        "# FATSTACK tuning evaluation",
        "",
        f"Evaluated {report['cases']} reference renders from {len(report['by_setting'])} {setting_scope} at 44.1 kHz.",
        "Reference: locally installed Sausage Fattener, factory normalized Gain = 0.5. Candidate: input Gain = 0 dB and Output = 0 dB. The reference does not expose a gain unit or calibrated dB mapping; these settings are a stated comparison convention, not a demonstrated gain calibration.",
        "",
        "## Held-out results" if independent_settings else "## Additional probe results",
        "",
        "Values below are means of per-probe errors; lower is better. Intermediate settings and boundary stress tests are reported separately.",
        "",
        "| Group | Cases | RMS level error, dB, before → after | Envelope RMSE, dB, before → after | Spectral RMSE, dB, before → after | Weighted feature error reduction |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, group in report["groups"].items():
        values = []
        for metric in METRICS[:3]:
            values.append(f"{group[metric]['baseline']['mean']:.3f} → {group[metric]['tuned']['mean']:.3f}")
        reduction = group["pooled_weighted_feature_score"]["reduction_percent"]
        lines.append(f"| {name} | {group['cases']} | {' | '.join(values)} | {format_value(reduction)}% |")
    lines += [
        "",
        "## Coefficients",
        "",
        "| Coefficient | Baseline | Fitted | Bounds | Bound flag |",
        "|---|---:|---:|---|---|",
    ]
    for name, coefficient in report["coefficients"].items():
        flag = "lower bound" if coefficient["at_lower_bound"] else "upper bound" if coefficient["at_upper_bound"] else "near lower bound" if coefficient["near_lower_bound"] else "near upper bound" if coefficient["near_upper_bound"] else ""
        lines.append(f"| {name} | {coefficient['baseline']:.5g} | {coefficient['value']:.5g} | {coefficient['lower']:.5g}–{coefficient['upper']:.5g} | {flag} |")
    lines += [
        "",
        "## Method and limits",
        "",
        ("- All settings in this evaluation were excluded from coefficient fitting. The intermediate settings test interpolation/extrapolation; Fatness 0/100 are boundary stress tests."
         if independent_settings else
         "- This evaluation includes control settings used during fitting, but uses separately generated probes. It is not a holdout of every control setting. Fatness 0/100 are boundary stress tests."),
        "- RMS level error is the absolute whole-render RMS difference in dB. Envelope error uses 1024-sample windows and 512-sample hops. Spectral error uses the same nine frequency bands as the fitting objective.",
        "- Log-feature amplitude floor: 1e-5 (−100 dB relative amplitude). No reference-energy gate is applied; quiet spectral bands also contribute. Window RMS and spectral errors are computed per probe, then averaged equally across probes.",
        "- The weighted feature score reproduces the tuner's mixed log-RMS / half-weighted log-band objective. Its numeric scale is not dB and does not measure a percentage of sonic similarity. Reduction percentages describe only the measured error reduction.",
        "- No gain normalization, latency compensation, or waveform time alignment was applied. Output boundaries exactly match the supplied input probes. Reference-reported latencies are recorded in evaluation.json.",
        "- Fatness 0 is immutable in this model: output equals the input for every fitted coefficient. The reference processes audio at that setting, so this structural mismatch cannot be corrected by tuning these seven coefficients.",
        "- Synthetic probes at one sample rate and one reference Gain setting do not establish equivalence on music, other sample rates, or other Gain settings. No listening-equivalence claim is made.",
        "- Predictions are produced by the float64 Python model and saved as float32 WAVs. They have not automatically replaced or rebuilt the C++ plugin, and no MPC deployment was performed by this evaluation.",
        "",
        "Detailed per-case results are in evaluation.json and cases.csv. Predicted WAVs are under baseline/ and tuned/.",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("report_fit", type=Path)
    parser.add_argument("outputdir", type=Path)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--mixed-settings", action="store_true", help="label evaluations that reuse fitting control settings")
    args = parser.parse_args()
    fit = json.loads(args.report_fit.read_text())
    coefficients = np.asarray([fit["coefficients"][name] for name in NAMES], dtype=float)
    if not np.isfinite(coefficients).all():
        raise ValueError("Fitted coefficients must be finite")
    if not args.overwrite and args.outputdir.exists() and any(args.outputdir.iterdir()):
        raise FileExistsError(f"{args.outputdir}: choose fresh output or use --overwrite")
    args.outputdir.mkdir(parents=True, exist_ok=True)
    inputs = {path.name: read(path) for path in sorted(args.inputs.glob("*.wav"))}
    if not inputs:
        raise ValueError("No input WAVs")
    rows, settings, latencies = [], {}, set()
    for folder in sorted(args.reference.iterdir()):
        match = SETTING.fullmatch(folder.name)
        if not match or not folder.is_dir():
            continue
        fatness, color, gain = map(float, match.groups())
        if not 0 <= fatness <= 100 or not 0 <= color <= 100:
            raise ValueError(f"Invalid setting: {folder.name}")
        manifest = json.loads((folder / "manifest.json").read_text())
        refs = {path.name: path for path in folder.glob("*.wav")}
        if set(refs) != set(inputs):
            raise ValueError(f"Reference case incomplete or mismatched inputs: {folder}")
        latencies.update(int(item["latency_samples"]) for item in manifest.get("files", []) if "latency_samples" in item)
        settings[folder.name] = {
            "reference_plugin": manifest.get("plugin"),
            "reference_version": manifest.get("plugin_version"),
            "reference_normalized_parameters": manifest.get("normalized_parameters"),
        }
        for name, source in inputs.items():
            target = read(refs[name])
            if source.shape != target.shape or len(source) < 2048:
                raise ValueError(f"Input/reference shape mismatch or too short: {refs[name]}")
            target_features = features(target)
            row = {
                "setting": folder.name,
                "group": "boundary" if fatness in (0, 100) else "intermediate",
                "probe": name,
                "fatness_percent": fatness,
                "color_percent": color,
                "candidate_gain_db": gain,
                "frames": len(source),
                "reference_rms_dbfs": rms_db(target),
            }
            for version, vector in (("baseline", BASE), ("tuned", coefficients)):
                predicted = render(source, fatness / 100, color / 100, gain, vector, TAPS)
                if not np.isfinite(predicted).all():
                    raise ValueError(f"Nonfinite {version} output for {refs[name]}")
                evaluated = metrics(predicted, target, target_features)
                row["feature_count"] = evaluated.pop("feature_count")
                row.update({f"{version}_{key}": value for key, value in evaluated.items()})
                destination = args.outputdir / version / folder.name / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                wavfile.write(destination, SR, predicted.astype(np.float32))
            rows.append(row)
        print(f"Evaluated {folder.name}: {len(inputs)} probes", flush=True)
    if not rows:
        raise ValueError("No reference setting folders found")
    spans = HI - LO
    coefficient_report = {}
    for index, name in enumerate(NAMES):
        value = float(coefficients[index])
        tolerance = max(1e-6, float(spans[index]) * 1e-4)
        coefficient_report[name] = {
            "baseline": float(BASE[index]), "value": value,
            "lower": float(LO[index]), "upper": float(HI[index]),
            "at_lower_bound": bool(abs(value - LO[index]) <= tolerance),
            "at_upper_bound": bool(abs(value - HI[index]) <= tolerance),
            "near_lower_bound": bool(value - LO[index] <= 0.01 * spans[index]),
            "near_upper_bound": bool(HI[index] - value <= 0.01 * spans[index]),
        }
    report = {
        "inputs": str(args.inputs.resolve()), "reference": str(args.reference.resolve()),
        "fit_report": str(args.report_fit.resolve()), "sample_rate": SR,
        "cases": len(rows), "feature_amplitude_floor": 1e-5,
        "settings_fully_held_out": not args.mixed_settings,
        "gain_normalization": False, "time_alignment": False, "energy_gate": None,
        "reference_reported_latencies_samples": sorted(latencies),
        "group_definition": "boundary: Fatness 0 or 100; intermediate: other supplied held-out settings",
        "bound_flag_tolerance_fraction": 1e-4, "near_bound_fraction": 0.01,
        "coefficients": coefficient_report, "fit_converged": fit.get("converged"),
        "fit_message": fit.get("message"), "all": aggregate(rows),
        "groups": {name: aggregate([row for row in rows if row["group"] == name]) for name in ("intermediate", "boundary") if any(row["group"] == name for row in rows)},
        "by_setting": {name: {**settings[name], **aggregate([row for row in rows if row["setting"] == name])} for name in settings},
        "rows": rows,
    }
    (args.outputdir / "evaluation.json").write_text(json.dumps(report, indent=2))
    with (args.outputdir / "cases.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (args.outputdir / "REPORT.md").write_text(markdown(report))
    print(json.dumps({"cases": len(rows), "groups": report["groups"], "output": str(args.outputdir)}, indent=2))


if __name__ == "__main__":
    main()
