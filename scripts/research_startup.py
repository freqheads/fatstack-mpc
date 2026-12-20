#!/usr/bin/env python3
"""Measure reference activation timing using clean low-amplitude impulses."""
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile


def main():
    root = Path("measurements/model-v2-2026-12-14/nonlinear/startup").resolve()
    inputs = root / "input"
    inputs.mkdir(parents=True, exist_ok=True)
    sr = 44100
    offsets = (0, 1, 15, 31, 32, 63, 64, 65, 127, 128, 10584)
    specs = []
    for amplitude in (.0001, .01):
        for offset in offsets:
            x = np.zeros((sr * 2, 2), dtype=np.float32)
            x[offset] = amplitude
            second = offset + sr // 2
            x[second] = -amplitude
            name = f"impulse_o{offset}_a{amplitude:g}.wav"
            wavfile.write(inputs / name, sr, x)
            specs.append({"file": name, "first": offset, "second": second, "amplitude": amplitude})
    plan = {"cases": [{"name": f"F{f}_C{c}_G0", "parameters": {"0": f / 100, "1": c / 100, "2": .5}}
                      for f, c in ((0, 0), (50, 50))]}
    (root / "plan.json").write_text(json.dumps(plan, indent=2))
    subprocess.run([str(Path("build-mac/FatstackRender_artefacts/Release/FatstackRender").resolve()),
                    "--plugin", "/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3",
                    "--input", str(inputs), "--output", str(root / "reference"),
                    "--plan", str(root / "plan.json")], check=True)
    rows = []
    responses = {}
    for setting in (root / "reference").iterdir():
        for spec in specs:
            _, y = wavfile.read(setting / spec["file"])
            first = y[spec["first"]:spec["first"] + 8192, 0].astype(float) / spec["amplitude"]
            second = -y[spec["second"]:spec["second"] + 8192, 0].astype(float) / spec["amplitude"]
            responses[setting.name, spec["first"], spec["amplitude"]] = first
            rows.append({**spec, "setting": setting.name,
                         "first_response_peak": float(np.max(abs(first))),
                         "first_response_energy": float(np.sum(first * first)),
                         "second_response_peak": float(np.max(abs(second))),
                         "first_16": first[:16].tolist(), "second_16": second[:16].tolist()})
    for row in rows:
        own = responses[row["setting"], row["first"], row["amplitude"]]
        origin = responses[row["setting"], 0, row["amplitude"]]
        same_phase = responses[row["setting"], row["first"] % 64, row["amplitude"]] if row["first"] % 64 in offsets else None
        row["difference_from_offset0_max"] = float(np.max(abs(own - origin)))
        row["difference_from_same_mod64_max"] = float(np.max(abs(own - same_phase))) if same_phase is not None else None
    (root / "analysis.json").write_text(json.dumps(rows, indent=2))
    for row in rows:
        if row["amplitude"] == .0001:
            print(row["setting"], row["first"], "peak", row["first_response_peak"], "energy", row["first_response_energy"],
                  "vs0", row["difference_from_offset0_max"], "mod64", row["difference_from_same_mod64_max"], flush=True)


if __name__ == "__main__":
    main()
