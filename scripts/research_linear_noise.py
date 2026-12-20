#!/usr/bin/env python3
"""Fit compact HP filters from warmed, periodic low-level noise recordings."""
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.optimize import least_squares
from scipy.signal import welch

from research_linear import rbj_highpass, transfer


ROOT = Path("measurements/model-v2-2026-12-14")
BASE = np.array([19.529006430839, .648047319293, 29.155478973414, .655063741162,
                 20 * np.log10(1.1219815517)])
EDGES = [20, 31.5, 50, 80, 125, 200, 315, 500, 800, 1250, 2000, 3150, 5000,
         8000, 12500, 16000, 20000]


def model(sr, frequency, parameters):
    z = np.exp(-2j * np.pi * frequency / sr)
    return (transfer(rbj_highpass(sr, parameters[0], parameters[1]), z)
            * transfer(rbj_highpass(sr, parameters[2], parameters[3]), z)
            * 10 ** (parameters[4] / 20))


def band_errors(reference, candidate, sr):
    spectra = []
    for audio in (reference, candidate):
        f, psd = welch(np.pad(audio, ((16384, 16384), (0, 0))), fs=sr,
                       nperseg=32768, noverlap=16384, axis=0, detrend=False)
        spectra.append(np.mean(psd, axis=1))
    errors = []
    for low, high in zip(EDGES[:-1], EDGES[1:]):
        mask = (f >= low) & (f < high)
        errors.append(float(10 * np.log10(np.sum(spectra[1][mask]) / np.sum(spectra[0][mask]))))
    return errors


def main():
    rates = []
    for sr in (44100, 48000, 96000):
        inputs = ROOT / "spectrum" / f"input-{sr}"
        refs = ROOT / "spectrum" / f"reference-{sr}" / "F0_C0_G0"
        _, x = wavfile.read(inputs / "quiet_fullband_noise.wav")
        _, y = wavfile.read(refs / "quiet_fullband_noise.wav")
        x, y = x.astype(float), y.astype(float)
        xf, yf = np.fft.rfft(x, axis=0), np.fft.rfft(y, axis=0)
        frequencies = np.fft.rfftfreq(len(x), 1 / sr)
        input_power = np.sum(abs(xf) ** 2, axis=1)
        response = np.sum(xf.conj() * yf, axis=1) / np.maximum(input_power, 1e-30)
        low = np.flatnonzero((frequencies >= 20) & (frequencies <= 500))
        # High-frequency anchors keep the pass-band gain independently pinned.
        high = np.flatnonzero((frequencies >= 1000) & (frequencies <= 20000))[::128]
        indices = np.r_[low, high]
        f = frequencies[indices]
        h = response[indices]
        weights = np.sqrt(input_power[indices] / np.mean(input_power[indices]))
        # Avoid allowing the dense high-frequency anchors to dominate LF phase.
        weights[len(low):] *= 2

        def residual(parameters):
            error = (model(sr, f, parameters) - h) * weights
            return np.r_[error.real, error.imag]

        bounds = ([10, .3, 15, .3, .95], [40, 1.5, 50, 1.5, 1.05])
        fits = []
        for initial in (BASE, [20, .707, 30, .707, 1], [20, .65, 30, .65, 1]):
            fit = least_squares(residual, initial, bounds=bounds,
                                x_scale=[20, 1, 30, 1, 1], diff_step=1e-4,
                                max_nfev=300, ftol=1e-12, xtol=1e-12, gtol=1e-12)
            fits.append(fit)
        fit = min(fits, key=lambda item: item.cost)
        validation = []
        for probe in ("quiet_fullband_noise.wav", "quiet_logchirp.wav", "moderate_logchirp.wav"):
            _, source = wavfile.read(inputs / probe)
            _, target = wavfile.read(refs / probe)
            source, target = source.astype(float), target.astype(float)
            spectrum = np.fft.rfft(source, axis=0)
            for version, parameters in (("baseline", BASE), ("fitted", fit.x)):
                predicted = np.fft.irfft(spectrum * model(sr, frequencies, parameters)[:, None],
                                          n=len(source), axis=0)
                errors = band_errors(target, predicted, sr)
                validation.append({"probe": probe, "version": version,
                                   "mean_absolute_band_error_db": float(np.mean(abs(np.asarray(errors)))),
                                   "maximum_absolute_band_error_db": float(np.max(abs(np.asarray(errors)))),
                                   "band_signed_errors_db": errors,
                                   "relative_wave_rmse_db": float(20 * np.log10(np.sqrt(np.mean((predicted - target) ** 2)) / np.sqrt(np.mean(target ** 2))))})
        result = {"sample_rate": sr, "parameters": fit.x.tolist(),
                  "parameters_names": ["f1_hz", "q1", "f2_hz", "q2", "gain_db"],
                  "baseline_parameters": BASE.tolist(),
                  "fit_complex_rmse": float(np.sqrt(np.mean(fit.fun ** 2))),
                  "fit_uses": "Periodic FFT transfer from warmed quiet full-band noise,20..500Hz plus high-frequency anchors",
                  "validation": validation,
                  "sections": [{"b": b.tolist(), "a": a.tolist()}
                               for b, a in (rbj_highpass(sr, fit.x[0], fit.x[1]),
                                            rbj_highpass(sr, fit.x[2], fit.x[3]))]}
        rates.append(result)
        print(sr, fit.x.tolist(), "cost", fit.cost, flush=True)
        for case in validation:
            print(case['version'], case['probe'], 'maxband', case['maximum_absolute_band_error_db'],
                  'meanband',case['mean_absolute_band_error_db'],flush=True)
    report = {"method": "Independently fitted I/O LTI approximation;no proprietary code inspection",
              "audible_band_edges_hz": EDGES, "rates": rates}
    (ROOT / "linear/noise_filter_fit.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
