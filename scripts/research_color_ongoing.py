#!/usr/bin/env python3
"""Identify coefficient scheduling after activation with differential impulses."""
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile


def b0(rate, n):
    fraction = 1 - np.exp(-(n + 1) / (.01 * rate))
    frequency = 40 + (6720.05073 - 40) * fraction
    gain = 8 * fraction
    w = 2 * np.pi * frequency / rate
    amplitude = 10 ** (gain / 40)
    alpha = np.sin(w) * np.sinh(np.log(2) / 2 * 1.893 * w / np.sin(w))
    return (1 + alpha * amplitude) / (1 + alpha / amplitude)


def main():
    root = Path("measurements/model-v2-2026-12-14/nonlinear/startup/color-ongoing").resolve()
    root.mkdir(parents=True, exist_ok=True)
    plan = root / "plan.json"
    plan.write_text(json.dumps({"cases": [{"name": f"F0_C{color}_G0", "parameters": {"0": 0, "1": color / 100, "2": .5}}
                                         for color in (0, 100)]}, indent=2))
    host = str(Path("build-mac/FatstackRender_artefacts/Release/FatstackRender").resolve())
    onsets = (32, 48, 64, 96, 128, 160, 192, 256, 320, 512, 1024)
    rows = []
    for rate in (44100, 96000):
        inputs = root / f"input-{rate}"
        inputs.mkdir(exist_ok=True)
        baseline = np.zeros((rate // 4, 2), dtype=np.float32)
        baseline[0] = .0001
        wavfile.write(inputs / "baseline.wav", rate, baseline)
        for onset in onsets:
            x = baseline.copy()
            x[onset] += .0001
            wavfile.write(inputs / f"second{onset}.wav", rate, x)
        output = root / f"reference-{rate}"
        subprocess.run([host, "--plugin", "/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3",
                        "--input", str(inputs), "--output", str(output), "--plan", str(plan),
                        "--sample-rate", str(rate)], check=True)
        _, zero_base = wavfile.read(output / "F0_C0_G0/baseline.wav")
        _, color_base = wavfile.read(output / "F0_C100_G0/baseline.wav")
        for onset in onsets:
            _, zero = wavfile.read(output / f"F0_C0_G0/second{onset}.wav")
            _, color = wavfile.read(output / f"F0_C100_G0/second{onset}.wav")
            denominator = float(zero[onset, 0]) - float(zero_base[onset, 0])
            numerator = float(color[onset, 0]) - float(color_base[onset, 0])
            observed = numerator / denominator
            start = onset // 64 * 64
            phase = onset % 64
            each64 = b0(rate, start) + (b0(rate, start + 32) - b0(rate, start)) * max(0, phase - 32) / 32
            previous = max(0, onset // 32 * 32 - 32)
            current = onset // 32 * 32
            each32 = b0(rate, previous) + (b0(rate, current) - b0(rate, previous)) * (onset % 32) / 32
            rows.append({"sample_rate": rate, "second_onset": onset, "measured_b0": observed,
                         "hypothesis_every64_reset": float(each64),
                         "hypothesis_continuous32_ramp": float(each32),
                         "hypothesis_immediate32": float(b0(rate, current))})
    (root / "results.json").write_text(json.dumps(rows, indent=2))
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
