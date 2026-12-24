"""Frozen round-four FATSTACK multitone_sparse_edges input, no plugin rendering."""
from pathlib import Path
import numpy as np
from dsp_lab import signals

RATES=(8000,44100,48000,96000)
FRAMES=16397
STARTUP=1024
TAIL=2048
FRACTIONS=((.017,.371,.823),(.029,.433,.917))
AMPLITUDES=(.22,.13,.07)
HOT_WINDOWS=((2047,1),(4093,31),(8191,127),(12287,511))
CONTROLS=dict(Fatness=65,Color=60,Gain=0,Output=0,Mix=100,AutoGain=False,ceiling=[1,2,4,8])

def workload(rate):
    """Complete stereo Float32 input; global zero-phase sine, no fitting or trimming.

    Rate must be one of the frozen rates. Tone frequencies are fractions of
    Nyquist. Double arithmetic forms left-to-right sums, multiplies by the
    quiet/hot scale, then the shared stereo pack casts once to Float32. The
    first STARTUP and last TAIL frames are positive-zero silence. Hot windows
    are half-open sample intervals and never restart oscillator phase.
    """
    if rate not in RATES:
        raise ValueError('Rate outside frozen input cohort')
    t=signals.time_axis(rate,FRAMES)
    channels=[]
    scale=np.full(FRAMES,.01,dtype=np.float64)
    for start,width in HOT_WINDOWS:
        scale[start:start+width]=5.
    for fractions in FRACTIONS:
        x=signals.tone(t,fractions[0]*(rate/2),AMPLITUDES[0])
        x=x+signals.tone(t,fractions[1]*(rate/2),AMPLITUDES[1])
        x=x+signals.tone(t,fractions[2]*(rate/2),AMPLITUDES[2])
        channels.append(x*scale)
    stereo=signals.stereo(*channels).astype('<f4',copy=False)
    stereo[:STARTUP]=0.
    stereo[FRAMES-TAIL:]=0.
    return stereo,dict(CONTROLS)
