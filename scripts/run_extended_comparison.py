#!/usr/bin/env python3
"""Render a repeatable black-box comparison using the JUCE VST3 host."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import shutil
import subprocess
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--host", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    root = args.root.resolve()
    host = args.host.resolve()
    if not 1 <= args.workers <= 4:
        parser.error("workers must be 1..4")
    root.mkdir(parents=True, exist_ok=True)
    if (root / "run-index.json").exists():
        parser.error("run-index.json already exists; use a fresh root")
    for rate in (44100, 48000, 96000):
        if not list((root / f"input-{rate}").glob("*.wav")):
            parser.error(f"generate input-{rate} with extended_probes.py first")
    plans = root / "plans"
    plans.mkdir(exist_ok=True)
    logs = root / "logs"
    logs.mkdir(exist_ok=True)
    grid = [(f, c) for f in (0, 25, 50, 75, 100) for c in (0, 25, 50, 75, 100)]
    centers = [(0, 0), (50, 50), (100, 100)]
    plan_paths = {}
    for name, settings in (("grid", grid), ("matrix", centers), ("repeat", [(50, 50)])):
        for role in ("reference", "candidate"):
            cases = []
            for fatness, color in settings:
                mapping = ({"0": fatness / 100, "1": color / 100, "2": .5}
                           if role == "reference" else
                           {"Output": .8, "Fatness": fatness / 100, "Color": color / 100, "Gain": .5})
                cases.append({"name": f"F{fatness}_C{color}_G0", "parameters": mapping})
            path = plans / f"{name}-{role}.json"
            path.write_text(json.dumps({"cases": cases}, indent=2) + "\n")
            plan_paths[name, role] = path

    jobs = []
    runs = []
    locations = {}
    for rate in (44100, 48000, 96000):
        for block in (32, 128, 512):
            kind = "grid" if (rate, block) == (44100, 128) else "matrix"
            name = f"{kind}-{rate}-b{block}"
            locations[rate, block] = {}
            for role in ("reference", "candidate"):
                destination = root / "renders" / name / role
                locations[rate, block][role] = destination
                jobs.append((name, role, rate, block, destination, plan_paths[kind, role]))
            runs.append({"name": name, "sample_rate": rate, "block_size": block,
                         "reference": str(locations[rate, block]["reference"].relative_to(root)),
                         "candidate": str(locations[rate, block]["candidate"].relative_to(root)),
                         "kind": kind})

    # Independent fresh-instance reference render, compared with the first run.
    repeat_output = root / "renders" / "repeat-44100-b128" / "reference"
    jobs.append(("repeat-44100-b128", "reference", 44100, 128,
                 repeat_output, plan_paths["repeat", "reference"]))
    started = time.monotonic()

    def execute(job):
        name, role, rate, block, destination, plan = job
        plugin = args.reference if role == "reference" else args.candidate
        command = [str(host), "--plugin", str(plugin.resolve()),
                   "--input", str(root / f"input-{rate}"), "--output", str(destination),
                   "--plan", str(plan), "--sample-rate", str(rate), "--block-size", str(block)]
        log_path = logs / f"{name}-{role}.log"
        with log_path.open("w") as log:
            result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError(f"{name} {role} failed; see {log_path}")
        return name, role

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = [executor.submit(execute, job) for job in jobs]
        for future in as_completed(futures):
            name, role = future.result()
            print(f"Rendered {name} {role}", flush=True)

    baseline = root / "renders" / "repeat-44100-b128" / "baseline"
    shutil.copytree(locations[44100, 128]["reference"] / "F50_C50_G0", baseline / "F50_C50_G0")
    runs.append({"name": "reference-fresh-instance-repeat", "sample_rate": 44100,
                 "block_size": 128, "reference": str(baseline.relative_to(root)),
                 "candidate": str(repeat_output.relative_to(root)), "kind": "repeat"})
    for rate in (44100, 48000, 96000):
        for role in ("reference", "candidate"):
            runs.append({"name": f"{role}-{rate}-block32-vs512", "sample_rate": rate,
                         "block_size": 512,
                         "reference": str(locations[rate, 32][role].relative_to(root)),
                         "candidate": str(locations[rate, 512][role].relative_to(root)),
                         "kind": f"{role}_block_consistency"})
            if rate != 44100:
                runs.append({"name": f"{role}-{rate}-block128-vs32", "sample_rate": rate,
                             "block_size": 32,
                             "reference": str(locations[rate, 128][role].relative_to(root)),
                             "candidate": str(locations[rate, 32][role].relative_to(root)),
                             "kind": f"{role}_block_consistency"})
    index = {"reference_plugin": str(args.reference.resolve()),
             "candidate_plugin": str(args.candidate.resolve()),
             "candidate_identity": "Actual built FATSTACK VST3 0.1.0; fitted coefficients are unapplied",
             "reference_gain": "Factory normalized 0.5; no calibrated dB mapping exposed",
             "candidate_gain_db": 0, "candidate_output_db": 0,
             "sample_rates": [44100, 48000, 96000], "block_sizes": [32, 128, 512],
             "elapsed_seconds": time.monotonic() - started, "runs": runs}
    (root / "run-index.json").write_text(json.dumps(index, indent=2) + "\n")
    print(f"Completed {len(jobs)} render jobs; wrote {root / 'run-index.json'}", flush=True)


if __name__ == "__main__":
    main()
