#!/usr/bin/env python3
"""Black-box nonlinear measurements; never reads proprietary implementation."""
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile


def main():
    root = Path("measurements/model-v2-2026-12-14/nonlinear").resolve()
    inp = root / "input"
    inp.mkdir(parents=True, exist_ok=True)
    sr = 44100
    levels = list(np.arange(-160, -39, 10)) + list(np.arange(-50, -161, -10))
    segment = sr // 2
    t = np.arange(segment) / sr
    pieces = [np.sin(2 * np.pi * 997 * t) * 10 ** (db / 20) for db in levels]
    staircase = np.concatenate(pieces)
    cold = np.r_[np.zeros(sr // 2), staircase, np.zeros(sr // 2)]
    warm = np.r_[.1 * np.sin(2 * np.pi * 997 * np.arange(sr // 2) / sr), staircase, np.zeros(sr // 2)]
    for name, x in (("cold_staircase", cold), ("warm_staircase", warm)):
        wavfile.write(inp / (name + ".wav"), sr, np.column_stack((x, x)).astype(np.float32))
    plan = {"cases": [{"name": f"F{f}_C{c}_G0", "parameters": {"0": f / 100, "1": c / 100, "2": .5}}
                      for f, c in ((0, 0), (50, 50), (100, 100))]}
    (root / "plan.json").write_text(json.dumps(plan, indent=2))
    host = Path("build-mac/FatstackRender_artefacts/Release/FatstackRender").resolve()
    subprocess.run([str(host), "--plugin", "/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3",
                    "--input", str(inp), "--output", str(root / "reference"), "--plan", str(root / "plan.json")], check=True)
    rows = []
    for setting in (root / "reference").iterdir():
        for name, x in (("cold_staircase", cold), ("warm_staircase", warm)):
            _, y = wavfile.read(setting / (name + ".wav"))
            for index, db in enumerate(levels):
                start = sr // 2 + index * segment
                sl = slice(start + segment // 2, start + segment)
                a, b = x[sl], y[sl, 0].astype(float)
                gain = float(np.dot(a, b) / np.dot(a, a))
                residual = float(np.sqrt(np.mean((b - gain * a) ** 2)))
                rows.append({"setting": setting.name, "probe": name, "index": index,
                             "input_peak_dbfs": int(db), "same_phase_gain": gain,
                             "gain_db": float(20 * np.log10(max(abs(gain), 1e-20))),
                             "residual_rms": residual})
    (root / "activity-threshold.json").write_text(json.dumps({"sample_rate": sr, "segment_seconds": .5, "rows": rows}, indent=2))
    for row in rows:
        if row["index"] <= 12:
            print(row, flush=True)


if __name__ == "__main__":
    main()
