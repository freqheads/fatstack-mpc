#!/usr/bin/env python3
"""Identify compact, independently fitted linear filters from reference WAVs.

Reads warmed isolated impulses produced by the ordinary VST3 host. This uses
only the reference input/output recordings, never proprietary implementation.
"""
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.optimize import least_squares


ROOT = Path("measurements/model-v2-2026-12-14/linear")


def rbj_peak(sr, frequency, q, gain_db):
    w = 2 * np.pi * frequency / sr
    a = 10 ** (gain_db / 40)
    alpha = np.sin(w) / (2 * q)
    cosine = np.cos(w)
    numerator = np.array([1 + alpha * a, -2 * cosine, 1 - alpha * a])
    denominator = np.array([1 + alpha / a, -2 * cosine, 1 - alpha / a])
    return numerator / denominator[0], denominator / denominator[0]


def rbj_highpass(sr, frequency, q):
    w = 2 * np.pi * frequency / sr
    alpha = np.sin(w) / (2 * q)
    cosine = np.cos(w)
    numerator = np.array([(1 + cosine) / 2, -1 - cosine, (1 + cosine) / 2])
    denominator = np.array([1 + alpha, -2 * cosine, 1 - alpha])
    return numerator / denominator[0], denominator / denominator[0]


def transfer(coefficients, z):
    b, a = coefficients
    return (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)


def main():
    report = {"method": "Warmed input/output impulse measurements; compact RBJ filters fitted independently", "rates": []}
    for sr in (44100, 48000, 96000):
        frequency = np.geomspace(15, min(21000, sr * .47), 300)
        z = np.exp(-2j * np.pi * frequency / sr)
        origin = sr // 2
        exponent = np.exp(-2j * np.pi * np.outer(frequency, np.arange(sr - origin)) / sr)
        responses = {}
        for color in np.arange(17) * 6.25:
            prefix = "low" if color <= 18.75 else "dense"
            _, input_audio = wavfile.read(ROOT / f"{prefix}-input-{sr}/warm_active_impulse.wav")
            amplitude = float(input_audio[origin, 0])
            _, audio = wavfile.read(ROOT / f"{prefix}-reference-{sr}/F0_C{color:g}_G0/warm_active_impulse.wav")
            impulse = audio[origin:, 0].astype(float) / amplitude
            responses[color] = exponent @ impulse
        base = responses[0]

        def hp_residual(p):
            model = (transfer(rbj_highpass(sr, p[0], p[1]), z)
                     * transfer(rbj_highpass(sr, p[2], p[3]), z) * 10 ** (p[4] / 20))
            error = (model - base) / np.maximum(abs(base), .05)
            return np.r_[error.real, error.imag]

        hp = least_squares(hp_residual, [19.5, .6665, 29.53, .649, 1],
                           bounds=([1, .1, 1, .1, .5], [100, 3, 100, 3, 1.5]),
                           x_scale=[20, 1, 30, 1, 1], diff_step=1e-4,
                           max_nfev=300, xtol=1e-12, ftol=1e-12, gtol=1e-12)
        sections = [rbj_highpass(sr, hp.x[0], hp.x[1]), rbj_highpass(sr, hp.x[2], hp.x[3])]
        rate = {"sample_rate": sr, "highpass_parameters": hp.x.tolist(),
                "highpass_coefficients": [{"b": b.tolist(), "a": a.tolist()} for b, a in sections],
                "highpass_weighted_complex_rmse": float(np.sqrt(np.mean(hp.fun ** 2))), "color": []}
        for color, response in responses.items():
            if color == 0:
                rate["color"].append({"color": 0., "frequency_hz": 0., "q": .707,
                                      "gain_db": 0., "b": [1., 0., 0.], "a": [1., 0., 0.],
                                      "complex_response_rmse": 0.})
                continue
            target = response / base
            gain = 8 * color / 100

            def peak_residual(p):
                model = transfer(rbj_peak(sr, p[0], p[1], gain), z)
                error = model - target
                return np.r_[error.real, error.imag]

            fit = least_squares(peak_residual, [20 + 6700 * (color / 100) ** 3.2, .707],
                                bounds=([1, .1], [sr * .49, 3]), x_scale=[1000, 1],
                                diff_step=1e-5, max_nfev=300,
                                xtol=1e-12, ftol=1e-12, gtol=1e-12)
            b, a = rbj_peak(sr, fit.x[0], fit.x[1], gain)
            rate["color"].append({"color": float(color), "frequency_hz": float(fit.x[0]),
                                  "q": float(fit.x[1]), "gain_db": gain,
                                  "b": b.tolist(), "a": a.tolist(),
                                  "complex_response_rmse": float(np.sqrt(np.mean(fit.fun ** 2)))})
        report["rates"].append(rate)
        print(sr, "HP", hp.x, "HP RMSE", rate["highpass_weighted_complex_rmse"],
              "max Color RMSE", max(v["complex_response_rmse"] for v in rate["color"]), flush=True)
    (ROOT / "dense_filter_fit.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
