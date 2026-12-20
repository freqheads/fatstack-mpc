#!/usr/bin/env python3
"""Sample-timed parameter-step probes for reference/candidate regression."""
import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
from scipy.io import wavfile


def generate(root, rates):
    root.mkdir(parents=True, exist_ok=True)
    for rate in rates:
        folder = root / f"input-{rate}"
        folder.mkdir(exist_ok=True)
        rng = np.random.default_rng(20261215)
        n = rate * 3 + 17
        noise = rng.normal(size=(n, 2))
        noise /= np.max(np.abs(noise))
        time = np.arange(n) / rate
        probes = {"quiet_noise": noise * .0001, "noise": noise * .35,
                  "stereo_tones": np.column_stack((.2 * np.sin(2 * np.pi * 997 * time),
                                                    .15 * np.sin(2 * np.pi * 431 * time)))}
        for name, audio in probes.items():
            path = folder / (name + ".wav")
            if path.exists(): raise FileExistsError(path)
            wavfile.write(path, rate, audio.astype(np.float32))
        frames = [int(round(seconds * rate / 64)) * 64 for seconds in (.75, 1.5, 2.25)]
        for role in ("reference", "candidate"):
            def mapping(f=None, c=None, g=None, initial=False):
                result = {"Output": .8} if role == "candidate" and initial else {}
                if f is not None: result["0" if role == "reference" else "Fatness"] = f
                if c is not None: result["1" if role == "reference" else "Color"] = c
                if g is not None: result["2" if role == "reference" else "Gain"] = .5 + g / (72 if role == "reference" else 48)
                return result
            changes = [("fatness", (0, .5, 0), [mapping(f=v) for v in (1, 0, .5)]),
                       ("color", (.5, 0, 0), [mapping(c=v) for v in (1, .25, .75)]),
                       ("gain", (.5, .5, 0), [mapping(g=v) for v in (-18, 18, 0)]),
                       ("combined", (0, 0, 0), [mapping(f=.75, c=1), mapping(f=.25, c=.25), mapping(f=1, c=.5)])]
            cases = [{"name": name, "parameters": mapping(*initial, initial=True),
                      "events": [{"frame": frame, "parameters": values} for frame, values in zip(frames, updates)]}
                     for name, initial, updates in changes]
            (root / f"plan-{role}-{rate}.json").write_text(json.dumps({"cases": cases}, indent=2) + "\n")


def render(root, rates, host, plugin, role, label=None):
    label = label or role
    if not label or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in label):
        raise ValueError("label must contain letters, numbers, hyphens, or underscores")
    for rate in rates:
        command = [str(host.resolve()), "--plugin", str(plugin.resolve()),
                   "--input", str((root / f"input-{rate}").resolve()),
                   "--output", str((root / f"{label}-{rate}").resolve()),
                   "--plan", str((root / f"plan-{role}-{rate}.json").resolve()), "--sample-rate", str(rate)]
        subprocess.run(command, check=True)


def analyze(root, rates, candidate_label):
    rows = []
    for rate in rates:
        plans = json.loads((root / f"plan-reference-{rate}.json").read_text())["cases"]
        for case in plans:
            for path in sorted((root / f"reference-{rate}" / case["name"]).glob("*.wav")):
                sr, reference = wavfile.read(path)
                sc, candidate = wavfile.read(root / f"{candidate_label}-{rate}" / case["name"] / path.name)
                if sr != rate or sc != rate or reference.shape != candidate.shape: raise ValueError(path)
                for event in case["events"]:
                    start = event["frame"]
                    end = min(len(reference), start + int(.25 * rate))
                    a = reference[start:end].astype(float); b = candidate[start:end].astype(float)
                    if not np.isfinite(a).all() or not np.isfinite(b).all(): raise ValueError(path)
                    error = b - a
                    level = lambda x: float(np.sqrt(np.mean(x * x)))
                    rows.append({"rate": rate, "control": case["name"], "probe": path.name,
                                 "event_frame": start, "window_frames": end - start,
                                 "max_abs_error": float(np.max(np.abs(error))),
                                 "relative_rms_error_db": float(20 * np.log10(max(level(error), 1e-15) / max(level(a), 1e-15))),
                                 "signed_level_error_db": float(20 * np.log10(max(level(b), 1e-15) / max(level(a), 1e-15)))})
    report = {"window_seconds": .25, "alignment": False, "gain_normalization": False, "rows": rows}
    (root / f"analysis-{candidate_label}.json").write_text(json.dumps(report, indent=2) + "\n")
    for control in ("fatness", "color", "gain", "combined"):
        values = [row for row in rows if row["control"] == control]
        print(control, "cases", len(values), "max_sample_error", max(v["max_abs_error"] for v in values),
              "median_wave_error_db", float(np.median([v["relative_rms_error_db"] for v in values])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("generate", "render", "analyze"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--rates", type=int, nargs="+", default=[44100, 96000], choices=(44100, 48000, 96000))
    parser.add_argument("--host", type=Path)
    parser.add_argument("--plugin", type=Path)
    parser.add_argument("--role", choices=("reference", "candidate"))
    parser.add_argument("--candidate-label", default="candidate")
    parser.add_argument("--label", help="distinct render output label; parameter plan still uses --role")
    args = parser.parse_args()
    if args.command == "generate": generate(args.root, args.rates)
    elif args.command == "render":
        if not args.host or not args.plugin or not args.role: parser.error("render requires --host, --plugin, and --role")
        render(args.root, args.rates, args.host, args.plugin, args.role, args.label)
    else: analyze(args.root, args.rates, args.candidate_label)


if __name__ == "__main__": main()
