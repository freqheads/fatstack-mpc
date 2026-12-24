"""Prospectively frozen FATSTACK biased-HF/polarity engineering input only."""
import numpy as np
from dsp_lab import signals

RATES=(8000,44100,48000,96000)
FRAMES=16397
STARTUP=1024
TAIL=2048
SWITCH=8191
FRACTIONS=((.761,.947),(.733,.923))
AMPLITUDES=(.21,.11)
DC=(.27,-.19)
CONTROLS=dict(Fatness=65,Color=60,Gain=0,Output=0,Mix=100,AutoGain=False,ceiling=[1,2,4,8])

def workload(rate):
    """Return complete (16397,2) little-endian Float32 plus frozen controls.

    Use global zero-phase DSP Lab sine timestamps. Left-to-right Float64 tone
    sums receive DC, then positive .02 scale before SWITCH and negative 3.0
    scale from SWITCH. Polarity applies to DC too. Pack once through shared
    stereo Float32 assembly, then force startup/tail to positive zero. This
    timeline is an explicit prospective clarification of the early definition,
    which supplied scale values and polarity switch but no scale timeline.
    """
    if rate not in RATES:
        raise ValueError('Rate outside frozen input cohort')
    t=signals.time_axis(rate,FRAMES)
    scale=np.full(FRAMES,.02,dtype=np.float64)
    scale[SWITCH:]=-3.
    channels=[]
    for fractions,dc in zip(FRACTIONS,DC):
        x=signals.tone(t,fractions[0]*(rate/2),AMPLITUDES[0])
        x=x+signals.tone(t,fractions[1]*(rate/2),AMPLITUDES[1])
        x=x+dc
        channels.append(x*scale)
    stereo=signals.stereo(*channels).astype('<f4',copy=False)
    stereo[:STARTUP]=0.
    stereo[FRAMES-TAIL:]=0.
    return stereo,dict(CONTROLS)
