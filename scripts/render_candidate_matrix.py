#!/usr/bin/env python3
"""Rerender a rebuilt candidate against a saved, repeatability-tested matrix."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import plistlib
import subprocess


def input_directory(index_path, index, run_name, rate, visited=None):
    """Follow saved-index provenance instead of assuming inputs were copied."""
    visited = set() if visited is None else visited
    index_path = index_path.resolve()
    if index_path in visited:
        raise ValueError("Cycle in prior_index provenance")
    visited.add(index_path)
    run = next(item for item in index["runs"] if item["name"] == run_name)
    folder = index_path.parent / run.get("input", f"input-{rate}")
    if folder.is_dir():
        return folder.resolve()
    if "prior_index" in index:
        prior = (index_path.parent / index["prior_index"]).resolve()
        return input_directory(prior, json.loads(prior.read_text()), run_name, rate, visited)
    raise FileNotFoundError(folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior-index", type=Path, required=True)
    parser.add_argument("--host", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    parent = args.prior_index.resolve().parent
    previous = json.loads(args.prior_index.read_text())
    info = plistlib.loads((args.candidate / "Contents/Info.plist").read_bytes())
    binary = args.candidate / "Contents/MacOS" / info["CFBundleExecutable"]
    hash_file = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    binary_hash = hash_file(binary)
    source_root = Path(__file__).resolve().parents[1]
    source_hashes = {str(path.relative_to(source_root)): hash_file(path)
                     for path in sorted((source_root / "plugins/Fatstack/src").glob("*")) if path.is_file()}
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if (output / "run-index.json").exists():
        parser.error("choose a fresh output directory")
    replacements, jobs = {}, []
    for run in previous["runs"]:
        if run["kind"] not in ("grid", "matrix"):
            continue
        old = (parent / run["candidate"]).resolve()
        destination = output / "renders" / run["name"]
        # JUCE's recursive directory creation can race across host processes.
        destination.mkdir(parents=True, exist_ok=True)
        replacements[str(old)] = str(destination)
        cases = [{"name": p.name, "parameters": json.loads((p / "manifest.json").read_text())["normalized_parameters"]}
                 for p in sorted(old.iterdir()) if p.is_dir()]
        plan = output / (run["name"] + "-plan.json")
        plan.write_text(json.dumps({"cases": cases}, indent=2) + "\n")
        inputs = input_directory(args.prior_index, previous, run["name"], run["sample_rate"])
        jobs.append((run, destination, plan, inputs))

    def execute(job):
        run, destination, plan, inputs = job
        command = [str(args.host.resolve()), "--plugin", str(args.candidate.resolve()),
                   "--input", str(inputs), "--output", str(destination),
                   "--plan", str(plan), "--sample-rate", str(run["sample_rate"]), "--block-size", str(run["block_size"])]
        with (output / (run["name"] + ".log")).open("w") as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        return run["name"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        for future in as_completed([pool.submit(execute, job) for job in jobs]):
            print("Rendered", future.result(), flush=True)
    runs = []
    for old in previous["runs"]:
        run = dict(old)
        for key in ("reference", "candidate"):
            absolute = str((parent / run[key]).resolve())
            run[key] = replacements.get(absolute, absolute)
        if run["kind"] in ("grid", "matrix"):
            run["input"] = str(input_directory(args.prior_index, previous, run["name"], run["sample_rate"]))
        runs.append(run)
    index = dict(previous)
    if binary_hash != hash_file(binary):
        raise RuntimeError("Candidate binary changed during rendering")
    version = info.get("CFBundleShortVersionString", "unknown")
    index.update(prior_index=str(args.prior_index.resolve()), candidate_plugin=str(args.candidate.resolve()),
                 candidate_identity=f"Actual rebuilt FATSTACK {version} compiled response-model candidate.",
                 candidate_binary_sha256=binary_hash, candidate_source_sha256=source_hashes,
                 render_host_sha256=hash_file(args.host),
                 runs=runs)
    (output / "run-index.json").write_text(json.dumps(index, indent=2) + "\n")


if __name__ == "__main__":
    main()
