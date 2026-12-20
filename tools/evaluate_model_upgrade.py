#!/usr/bin/env python3
"""Compare two compiled FATSTACK versions against the same reference audio."""

from dsp_lab.provenance import sha256
import argparse
import csv
import hashlib
import json
from pathlib import Path
import plistlib

import numpy as np
from scipy.io import wavfile


TOLERANCE = 1e-6
TRIM_SECONDS = .5


def read_audio(path, sample_rate):
    rate, audio = wavfile.read(path)
    if rate != sample_rate or audio.ndim != 2 or audio.shape[1] != 2:
        raise ValueError(f"Unexpected rate/channels: {path}")
    if audio.dtype != np.float32 or not np.isfinite(audio).all():
        raise ValueError(f"Expected finite float32 samples: {path}")
    return audio.astype(np.float64)


def db(value):
    return float(20 * np.log10(max(float(value), 1e-12)))


def rms(audio):
    return float(np.sqrt(np.mean(audio * audio)))


def metrics(reference, candidate):
    error = candidate - reference
    peak = float(np.max(abs(error)))
    signed = db(rms(candidate)) - db(rms(reference))
    relative = -240. if not np.any(error) else db(rms(error) / max(rms(reference), 1e-12))
    return {
        "level_signed_error_db": signed,
        "level_abs_error_db": abs(signed),
        "relative_waveform_error_db": relative,
        "absolute_error_rms_dbfs": db(rms(error)),
        "max_abs_sample_error": peak,
        "numerical_agreement": bool(peak <= TOLERANCE),
        "sample_identical": bool(np.array_equal(reference, candidate)),
        "reference_peak": float(np.max(abs(reference))),
        "candidate_peak": float(np.max(abs(candidate))),
        "reference_rms_dbfs": db(rms(reference)),
        "candidate_rms_dbfs": db(rms(candidate)),
    }


def summarize(rows):
    summary = {"cases": len(rows)}
    if not rows:
        return summary
    for window in ("raw", "after_first_0_5_seconds"):
        summary[window] = {}
        for version in ("baseline", "candidate"):
            selected = [row[version][window] for row in rows]
            result = {
                "numerical_agreement_cases": sum(item["numerical_agreement"] for item in selected),
                "sample_identical_cases": sum(item["sample_identical"] for item in selected),
                "maximum_absolute_sample_error": max(item["max_abs_sample_error"] for item in selected),
            }
            for key in ("level_abs_error_db", "level_signed_error_db", "relative_waveform_error_db", "max_abs_sample_error"):
                values = np.array([item[key] for item in selected])
                result[key] = {"mean": float(np.mean(values)), "median": float(np.median(values)),
                               "minimum": float(np.min(values)), "maximum": float(np.max(values))}
            summary[window][version] = result
        before = summary[window]["baseline"]["level_abs_error_db"]["mean"]
        after = summary[window]["candidate"]["level_abs_error_db"]["mean"]
        summary[window]["mean_absolute_level_error_reduction_percent"] = float(100 * (1 - after / before)) if before else None
    return summary


def render_markdown(report):
    before_version = report["binaries"]["baseline"].get("version", "baseline")
    after_version = report["binaries"]["candidate"].get("version", "candidate")
    lines = [
        "# Compiled FATSTACK model upgrade validation", "",
        f"This compares the actual compiled FATSTACK {before_version} baseline and rebuilt {after_version} candidate against exactly the same Sausage Fattener 1.4.1 reference recordings. It does not substitute Python predictions for the rebuilt plugin.", "",
        "Raw, complete renders are the primary result. A separate diagnostic excludes the first 0.5 seconds to describe settled behavior; it does not suppress startup differences from the primary result.", "",
        "## Before and after", "",
        "Named silence probes are excluded from the means and medians below and counted separately.", "",
        "| Cohort | Cases | Raw mean absolute level error, dB (before → after) | Raw median relative waveform error, dB (before → after) | After first 0.5 s: mean level error, dB (before → after) |",
        "|---|---:|---:|---:|---:|",
    ]
    for name in ("all_non_silence", "grid_44100_128_non_silence", "synthetic_music_non_silence"):
        group = report["groups"][name]
        raw, settled = group["raw"], group["after_first_0_5_seconds"]
        level = [raw[v]["level_abs_error_db"]["mean"] for v in ("baseline", "candidate")]
        wave = [raw[v]["relative_waveform_error_db"]["median"] for v in ("baseline", "candidate")]
        tail = [settled[v]["level_abs_error_db"]["mean"] for v in ("baseline", "candidate")]
        lines.append(f"| {name} | {group['cases']} | {level[0]:.5f} → {level[1]:.5f} | {wave[0]:.2f} → {wave[1]:.2f} | {tail[0]:.5f} → {tail[1]:.5f} |")
    group = report["groups"]["all_non_silence"]
    worst_peak = max((row for row in report["rows"] if not row["named_silence"]),
                     key=lambda row: row["candidate"]["raw"]["max_abs_sample_error"])
    lines += [
        "", "## Agreement criterion", "",
        f"The rebuilt candidate meets the raw maximum absolute sample-error tolerance of {TOLERANCE:g} in **{group['raw']['candidate']['numerical_agreement_cases']} of {group['cases']} non-silence cases**; {group['raw']['candidate']['sample_identical_cases']} are sample-identical. A numerical tolerance is not an audibility threshold or a proof of exact sonic identity.",
        f"There are {report['groups']['named_silence']['cases']} named-silence comparisons, reported separately in the JSON. The largest raw non-silence sample error is {group['raw']['candidate']['maximum_absolute_sample_error']:.8g}.",
        f"The largest sample discrepancy occurs at {worst_peak['sample_rate']} Hz, {worst_peak['setting']}, `{worst_peak['probe']}`: {worst_peak['candidate']['raw']['max_abs_sample_error']:.6g} over the complete render, versus {worst_peak['candidate']['after_first_0_5_seconds']['max_abs_sample_error']:.6g} after the first 0.5 seconds. This remaining transient difference is not erased by the small aggregate level error.",
        "", "## Rate breakdown", "",
        "| Sample rate | Cases | Raw mean absolute level error, dB (before → after) | After first 0.5 s, dB (before → after) |",
        "|---:|---:|---:|---:|",
    ]
    for rate, group in report["by_rate"].items():
        raw, settled = group["raw"], group["after_first_0_5_seconds"]
        lines.append(f"| {rate} | {group['cases']} | {raw['baseline']['level_abs_error_db']['mean']:.5f} → {raw['candidate']['level_abs_error_db']['mean']:.5f} | {settled['baseline']['level_abs_error_db']['mean']:.5f} → {settled['candidate']['level_abs_error_db']['mean']:.5f} |")
    lines += [
        "", "## Remaining outliers", "",
        "Small aggregate errors do not remove these remaining discrepancies. Identical rate/setting/probe cases at different block sizes are shown once below.", "",
        "| Rate | Setting | Probe | Raw signed level error (dB) | Raw relative waveform error (dB) | Maximum sample error |",
        "|---:|---|---|---:|---:|---:|",
    ]
    shown = set()
    for row in sorted((row for row in report["rows"] if not row["named_silence"]),
                      key=lambda row: row["candidate"]["raw"]["level_abs_error_db"], reverse=True):
        key = (row["sample_rate"], row["setting"], row["probe"])
        if key in shown:
            continue
        shown.add(key)
        measured = row["candidate"]["raw"]
        lines.append(f"| {row['sample_rate']} | {row['setting']} | {row['probe']} | {measured['level_signed_error_db']:.5f} | {measured['relative_waveform_error_db']:.2f} | {measured['max_abs_sample_error']:.6g} |")
        if len(shown) == 6:
            break
    lines += [
        "", "## Scope and limits", "",
        "- Raw windows include the complete cold-start reference behavior. The settled diagnostic begins at sample floor(0.5 × sample_rate), without alignment or any other trimming.",
        "- There is no waveform alignment, loudness normalization, fitted output gain, or latency correction in either metric window.",
        "- Input rates are 44.1, 48, and 96 kHz; host block sizes are 32, 128, and 512 frames. The 25-setting 44.1 kHz / 128-frame grid is supplemented by a three-setting rate/block matrix. Group means weight render cases equally, so the denser 44.1 kHz grid has more weight in the all-rate aggregate.",
        "- The reference recordings are unchanged between baseline and rebuilt-candidate comparisons; paired file hashes are checked. Output frame counts, float format, channels, rates, and finite samples are also checked.",
        "- These scenarios and settings were available during model identification and iteration. This is regression validation, not a claim that the full suite was held out from development. Independent novel-probe validation is reported separately by the main workflow.",
        "- Reference Gain is fixed at normalized factory midpoint 0.5. Candidate input Gain and Output are 0 dB. The reference does not expose calibrated dB text, so the controls are specified rather than asserted to be gain calibrated.",
        "- Synthetic drum/bass and harmonic-pluck examples are procedural test material. They are not recorded music or evidence from a blind listening study.",
        "- Positive signed level error means the candidate is louder than the reference; negative means quieter. Relative waveform error is RMS(candidate − reference) relative to reference RMS, with a 1e-12 floor and a -240 dB display floor.",
        "- Even a much smaller regression error does not establish an exact numerical or perceptual match. Remaining sample differences and startup/rate/control behavior must be considered separately.",
        "", "Per-case values are in cases.csv and results.json. JSON also includes rate, probe, setting, silence, and synthetic-music groups, plus source/binary hashes.", "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline_index", type=Path)
    parser.add_argument("candidate_index", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--overwrite", action="store_true", help="replace generated report files in the output directory")
    args = parser.parse_args()
    if args.output.exists() and any(args.output.iterdir()) and not args.overwrite:
        raise FileExistsError("Choose a fresh report directory")
    old_index = json.loads(args.baseline_index.read_text())
    new_index = json.loads(args.candidate_index.read_text())
    old_root, new_root = args.baseline_index.resolve().parent, args.candidate_index.resolve().parent
    old_runs = {run["name"]: run for run in old_index["runs"] if run["kind"] in ("grid", "matrix")}
    new_runs = {run["name"]: run for run in new_index["runs"] if run["kind"] in ("grid", "matrix")}
    if old_runs.keys() != new_runs.keys():
        raise ValueError("Baseline/candidate run sets differ")
    rows = []
    for name, run in new_runs.items():
        old = old_runs[name]
        rate, block = int(run["sample_rate"]), int(run["block_size"])
        if (rate, block) != (old["sample_rate"], old["block_size"]):
            raise ValueError("Rate/block mismatch")
        reference = new_root / run["reference"]
        old_reference, old_candidate = old_root / old["reference"], old_root / old["candidate"]
        candidate = new_root / run["candidate"]
        setting_names = {path.name for path in reference.iterdir() if path.is_dir()}
        for path in (old_reference, old_candidate, candidate):
            if {item.name for item in path.iterdir() if item.is_dir()} != setting_names:
                raise ValueError(f"Setting set mismatch: {path}")
        for setting in sorted(setting_names):
            paths = sorted((reference / setting).glob("*.wav"))
            for path in paths:
                if sha256(path) != sha256(old_reference / setting / path.name):
                    raise ValueError("Reference audio changed")
                ref = read_audio(path, rate)
                before = read_audio(old_candidate / setting / path.name, rate)
                after = read_audio(candidate / setting / path.name, rate)
                if before.shape != ref.shape or after.shape != ref.shape:
                    raise ValueError("Paired lengths differ")
                cut = int(TRIM_SECONDS * rate)
                if len(ref) <= cut:
                    raise ValueError("Probe too short for the settled diagnostic")
                row = {"run": name, "kind": run["kind"], "sample_rate": rate,
                       "block_size": block, "setting": setting, "probe": path.name,
                       "named_silence": path.name == "silence.wav", "frames": len(ref)}
                for label, audio in (("baseline", before), ("candidate", after)):
                    row[label] = {"raw": metrics(ref, audio),
                                  "after_first_0_5_seconds": metrics(ref[cut:], audio[cut:])}
                rows.append(row)
        print(f"Compared compiled versions: {name}", flush=True)
    non_silence = [row for row in rows if not row["named_silence"]]
    groups = {
        "all_non_silence": summarize(non_silence),
        "grid_44100_128_non_silence": summarize([row for row in non_silence if row["kind"] == "grid"]),
        "synthetic_music_non_silence": summarize([row for row in non_silence if row["probe"].startswith("synthetic_")]),
        "named_silence": summarize([row for row in rows if row["named_silence"]]),
    }
    source_root = Path(__file__).resolve().parents[1]
    source_hashes = {str(path.relative_to(source_root)): sha256(path)
                     for path in sorted((source_root / "plugins/Fatstack/src").glob("*")) if path.is_file()}
    source_hashes = new_index.get("candidate_source_sha256", source_hashes)
    binaries = {}
    for role, path_text in (("baseline", old_index["candidate_plugin"]), ("candidate", new_index["candidate_plugin"]),
                            ("reference", new_index["reference_plugin"])):
        bundle = Path(path_text)
        info = plistlib.loads((bundle / "Contents/Info.plist").read_bytes())
        binary = bundle / "Contents/MacOS" / info["CFBundleExecutable"]
        binaries[role] = {"bundle": str(bundle), "version": info.get("CFBundleShortVersionString"),
                          "binary_sha256": sha256(binary), "binary_mtime_ns": binary.stat().st_mtime_ns}
        recorded = (old_index if role == "baseline" else new_index).get("candidate_binary_sha256") if role != "reference" else None
        if recorded is not None and recorded != binaries[role]["binary_sha256"]:
            raise ValueError(f"{role} binary changed since its recorded renders")
    report = {
        "comparison": f"Actual compiled FATSTACK {binaries['baseline']['version']} baseline versus actual compiled FATSTACK {binaries['candidate']['version']} candidate, same reference renders",
        "baseline_index": str(args.baseline_index.resolve()), "candidate_index": str(args.candidate_index.resolve()),
        "sample_tolerance": TOLERANCE, "primary_window": "raw complete render",
        "diagnostic_window": "after first0.5seconds", "diagnostic_start_seconds": TRIM_SECONDS,
        "alignment": False, "gain_normalization": False,
        "development_data_overlap": True,
        "overlap_note": "Controls and probes were available during identification; independent novel probes reported separately",
        "source_sha256": source_hashes, "binaries": binaries,
        "hash_capture_note": "New matrices freeze candidate source/binary hashes at render time and verify the binary at analysis; older index hashes are captured at analysis time",
        "groups": groups,
        "by_rate": {str(rate): summarize([row for row in non_silence if row["sample_rate"] == rate]) for rate in (44100, 48000, 96000)},
        "by_probe": {probe: summarize([row for row in non_silence if row["probe"] == probe]) for probe in sorted({row["probe"] for row in non_silence})},
        "by_setting": {setting: summarize([row for row in non_silence if row["setting"] == setting]) for setting in sorted({row["setting"] for row in non_silence})},
        "rows": rows,
    }
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    flattened = []
    for row in rows:
        flat = {key: value for key, value in row.items() if key not in ("baseline", "candidate")}
        for version in ("baseline", "candidate"):
            for window, measured in row[version].items():
                flat.update({f"{version}_{window}_{key}": value for key, value in measured.items()})
        flattened.append(flat)
    with (args.output / "cases.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flattened[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(flattened)
    (args.output / "REPORT.md").write_text(render_markdown(report))
    print(json.dumps(groups, indent=2))


if __name__ == "__main__":
    main()
