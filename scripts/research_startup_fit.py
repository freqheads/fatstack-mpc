#!/usr/bin/env python3
"""Fit a physical coefficient-ramp hypothesis to black-box startup probes."""
import json
from pathlib import Path

import numpy as np
from numba import njit
from scipy.io import wavfile
from scipy.optimize import least_squares


@njit
def hp(f, q):
    w = 2 * np.pi * f / 44100.
    alpha = np.sin(w) / (2 * q)
    cosine = np.cos(w)
    return np.array([(1 + cosine) / 2 / (1 + alpha),
                     - (1 + cosine) / (1 + alpha),
                     (1 + cosine) / 2 / (1 + alpha),
                     -2 * cosine / (1 + alpha), (1 - alpha) / (1 + alpha)])


@njit
def response(p, offset, length):
    # Two independent HP sections initialize near Nyquist and linearly move
    # to their low-cut target coefficients in the first 32 active samples.
    first = hp(22050 - p[0], p[1])
    second = hp(22050 - p[0], p[1])
    targets = np.empty((2, 5))
    targets[0] = hp(p[2], p[3])
    targets[1] = hp(p[4], p[5])
    initial = np.empty((2, 5))
    initial[0] = first
    initial[1] = second
    state = np.zeros((2, 4))
    out = np.empty(length)
    gain = 10 ** (p[6] / 20)
    for n in range(offset + length):
        x = 1. if n == offset else 0.
        weight = min(1., n / 32.)
        for k in range(2):
            b = initial[k] * (1 - weight) + targets[k] * weight
            y = b[0] * x + b[1] * state[k, 0] + b[2] * state[k, 1] - b[3] * state[k, 2] - b[4] * state[k, 3]
            state[k, 1] = state[k, 0]
            state[k, 0] = x
            state[k, 3] = state[k, 2]
            state[k, 2] = y
            x = y
        if n >= offset:
            out[n - offset] = x * gain
    return out


def main():
    root = Path("measurements/model-v2-2026-12-14/nonlinear/startup")
    cases = []
    for offset in (0, 1, 15, 31, 32, 10584):
        _, y = wavfile.read(root / f"reference/F0_C0_G0/impulse_o{offset}_a0.0001.wav")
        target = y[offset:offset + 2048, 0].astype(float) / .0001
        cases.append((offset % 64, target, max(np.sqrt(np.mean(target * target)), .01)))

    def residual(p):
        return np.concatenate([(response(p, offset, len(target)) - target) / scale for offset, target, scale in cases])

    p0 = np.array([100, .707, 19.5, .65, 29.5, .65, 1.])
    print("initial", np.sqrt(np.mean(residual(p0) ** 2)), flush=True)
    fit = least_squares(residual, p0,
                        bounds=([1, .1, 1, .1, 1, .1, .5], [1000, 5, 100, 5, 100, 5, 1.5]),
                        x_scale=[100, 1, 20, 1, 30, 1, 1], diff_step=1e-5,
                        max_nfev=500, verbose=1, ftol=1e-12, xtol=1e-12, gtol=1e-12)
    report = {"parameters": fit.x.tolist(), "parameter_names": ["initial_nyquist_gap_hz", "initial_q", "target_f1", "target_q1", "target_f2", "target_q2", "gain_db"],
              "normalized_rmse": float(np.sqrt(np.mean(fit.fun ** 2))), "success": bool(fit.success), "message": fit.message,
              "cases": [{"offset": offset, "relative_rmse": float(np.sqrt(np.mean((response(fit.x, offset, len(target)) - target) ** 2)) / scale)} for offset, target, scale in cases]}
    (root / "ramp-fit.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
