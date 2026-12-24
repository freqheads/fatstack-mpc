"""Frozen FATSTACK round-four automation_startup_tail input; no renderer."""
import numpy as np
from dsp_lab import signals

RATES=(8000,44100,48000,96000)
CALLBACKS=(1,37,128,511)
FRAMES=16397
STARTUP=1024
TAIL=2048
FRACTIONS=((.0031,.613),(.0043,.717))
AMPLITUDES=(.36,.17)
HOT_START=1024
HOT_END=11024
COLOR_EVENTS=((0,0),(37,100),(1023,0),(8191,100),(14349,60))
CONTROLS=dict(Fatness=65,Color=60,Gain=0,Output=0,Mix=100,AutoGain=False,ceiling=[1,2,4,8])
EVENT_CONTRACT={
    'parameter':'Color', 'unit':'plain percent',
    'application':'Apply before processing the frame at the exact event sample.',
    'initial_override':'Set frozen base controls, then Color=0 at sample0 before any audio.',
    'callback_boundary':'At an event inside a callback, split processing at that sample; do not round to a callback boundary.',
    'same_sample_order':'No simultaneous events in this case.',
    'fresh_reset':'Fresh plugin instance, selected rate and controls, fresh reset for each complete record; no mid-record resets.',
    'readback':'Read back all base controls, selected ceiling, rate, reported latency, and each event after set and before its next process call.',
    'host_status':'Requirements only; no host implementation or parameter readback verified by this package.'
}

def workload(rate):
    if rate not in RATES:
        raise ValueError('Rate outside frozen input cohort')
    t=signals.time_axis(rate,FRAMES)
    scale=np.zeros(FRAMES,dtype=np.float64)
    scale[HOT_START:HOT_END]=3.
    channels=[]
    for fractions in FRACTIONS:
        x=signals.tone(t,fractions[0]*(rate/2),AMPLITUDES[0])
        x=x+signals.tone(t,fractions[1]*(rate/2),AMPLITUDES[1])
        channels.append(x*scale)
    stereo=signals.stereo(*channels).astype('<f4',copy=False)
    stereo[:STARTUP]=0.
    stereo[FRAMES-TAIL:]=0.
    return stereo,dict(CONTROLS),tuple(COLOR_EVENTS)
