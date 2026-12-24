"""Frozen FATSTACK CPU workload proposals. This module never measures time."""
import numpy as np
from dsp_lab import signals

NAMES = ('sustained_quiet', 'sustained_hot', 'fast_half_duty',
         'fast_sparse_duty', 'long_half_duty', 'replay_islands', 'silence_wake')
RATE = 48000
FRAMES = 65549
CONTROLS = [65, 60, 0]

def workload(name, rate=RATE):
    if name not in NAMES or rate != RATE:
        raise ValueError('Frozen cohort only supports its declared 48 kHz rate')
    n = FRAMES
    t = signals.time_axis(rate, n)
    i = np.arange(n)
    # Synthetic engineering probes; independent noise and HF phases per channel.
    left = (signals.tone(t, 113.731, .44) + signals.tone(t, 9973.13, .23)
            + signals.normal_noise(.11, n, seed=93001))
    right = (signals.tone(t, 193.317, .41) + signals.tone(t, 13017.17, .21)
             + signals.normal_noise(.12, n, seed=93002))
    active = (i >= 1536) & (i < n - 8192)
    if name == 'sustained_quiet': hot = np.zeros(n, dtype=bool)
    elif name == 'sustained_hot': hot = np.ones(n, dtype=bool)
    elif name == 'fast_half_duty': hot = ((i - 1536) % 254) < 127
    elif name == 'fast_sparse_duty': hot = ((i - 1536) % 1008) < 63
    elif name == 'long_half_duty': hot = ((i - 1536) % 16384) < 8192
    elif name == 'replay_islands':
        hot = np.zeros(n, dtype=bool)
        for start, width in [(8191, 1), (16383, 31), (24575, 127),
                             (32767, 511), (49151, 128)]:
            hot[start:start + width] = True
    else: hot = (i >= 32767) & (i < 40961)
    scale = np.where(hot, 2.1, .004)
    if name == 'silence_wake': scale = np.where(hot, 2.1, 0.)
    x = signals.stereo(left * scale, right * scale).astype('<f4')
    x[~active] = 0
    return x, list(CONTROLS)
