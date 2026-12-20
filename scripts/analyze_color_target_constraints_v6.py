#!/usr/bin/env python3
"""Bound C1 RBJ target identities from directly isolated float coefficients."""
import ctypes
import hashlib
import itertools
import json
import math
from pathlib import Path
import shutil
import subprocess

import numpy as np

PROJECT=Path(__file__).resolve().parents[1]
ROOT=PROJECT/'measurements/refinement-v6-2026-12-15/color-target-constraints'
INPUT=PROJECT/'measurements/refinement-v6-2026-12-15/color-isolation/float-kernel/MODEL-LOCK.json'
RATE=96000
DECAY=.99896240234375


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def bits(value):return int(np.array(np.float32(value)).view(np.uint32))
def number(value):return float(np.array(value,np.uint32).view(np.float32))


def inverse(coefficients):
    b0,b1,b2,a1,a2=coefficients
    cosine=-a1/(1+a2);w=math.acos(cosine)
    amplitude_squared=1+2*(b0-1)/(1-a2);amplitude=math.sqrt(amplitude_squared)
    alpha=amplitude*(1-a2)/(1+a2)
    return {'frequency_hz':w*RATE/(2*math.pi),'w':w,'amplitude_squared':amplitude_squared,
            'amplitude':amplitude,'equivalent_gain_db':20*math.log10(amplitude_squared),
            'alpha':alpha,'effective_standard_sinh_BW':2/math.log(2)*math.sin(w)/w*math.asinh(alpha/math.sin(w)),
            'numerator_normalization_residual':b0+b2-1-a2,'b1_minus_a1':b1-a1}


def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    assert not (ROOT/'RESULTS.json').exists()
    lock=json.loads(INPUT.read_text());selected=lock['selected']['C1'];coefficients=selected['coefficients']
    assert coefficients[0]==1.2481098175048828 and coefficients[3]==-1.5126705169677734 and coefficients[4]==.6717815399169922
    dump(ROOT/'DECLARATION.json',{
      'scope':'No new renders, no waveform/target fitting, no arbitrary bandwidth constant. Algebraic bounds and only newly discriminating public target identities.',
      'input':str(INPUT),'input_sha256':sha(INPUT),'C1_coefficients':coefficients,
      'C1_b2_candidates':[.42367255687713623,.4236725866794586],
      'measurement_status':'C1 nested-FMA impulse hypotheses pinned b0/a1/a2; two adjacent b2 candidates tie before fresh arbitrary-wave validation. They are held endpoints, not intended target bits.',
      'identities':['cos(w)=-a1/(1+a2)','A^2=1+2*(b0-1)/(1-a2)','alpha=A*(1-a2)/(1+a2)','b0+b2=1+a2 in exact normalized RBJ'],
      'stagnation_bound':'Conditional32-step additive coefficient smoother: if rounded delta=(T-held)/32 cannot advance a held float, |T-held|<=16ULP (same binade). Enumerate all coefficient-box corners, using17ULP for conservative normalized-real-RBJ bounds to include1ULP coefficient-generation rounding. Report16 and17 separately. This is a conditional arithmetic bound, not a measured hidden target.',
      'control_states':'At measured96k decay, compare nominal target and deterministic no-snap FMA hold reached from reset. No new control-state fit. Report monotone upward control-stagnation bounds separately.',
      'public_amplitude_tests':['standard10^(gain/40) control','public_db(gain/2)','sqrt(public_db(gain))'],
      'public_hyperbolic_tests':['standard sinh','public fastsinh','public fastersinh'],
      'public_bandwidth':1.9,'legacy_BW1_893':'Report only as old effective fit; never optimize or search a new BW.',
      'frequency_targets':['nominal6720','40+6680*public_pow(1,3.219)'],
      'stopping':'Report excluded/compatible/conditional identities against coefficient-derived ranges. No production change or broad formula cross-product.'})
    shutil.copy2(INPUT,ROOT/'MEASURED-MODEL-LOCK.json')
    public=ROOT/'public';public.mkdir();upstream=PROJECT.parent/'fastapprox/fastapprox/src'
    for name in ('fasthyperbolic.h','fastexp.h','sse.h','cast.h'):shutil.copy2(upstream/name,public/name)
    shutil.copy2(PROJECT/'plugins/Fatstack/src/FastApproxMath.h',public/'FastApproxMath.h')
    shutil.copy2(PROJECT/'measurements/refinement-v5-2026-12-15/hp/public-fastapprox/COPYING',public/'COPYING')
    bridge=r'''
#include "FastApproxMath.h"
#include "fasthyperbolic.h"
#include <cmath>
extern "C" __attribute__((visibility("default"))) double amplitude(float gain,int mode){
 if(mode==0)return std::pow(10.,double(gain)/40.);
 if(mode==1)return fatstackMath::decibels(gain*.5f);
 return std::sqrt(fatstackMath::decibels(gain));
}
extern "C" __attribute__((visibility("default"))) double hyperbolic(float x,int mode){
 if(mode==0)return std::sinh(double(x));
 if(mode==1)return fastsinh(x);
 return fastersinh(x);
}
extern "C" __attribute__((visibility("default"))) float publicFrequency(){return 40.f+6680.f*fatstackMath::pow(1.f,3.219f);}
extern "C" __attribute__((visibility("default"))) float heldControl(float start,float target,float decay){
 for(int i=0;i<200000;++i){float next=std::fma(decay,start-target,target);if(next==start)return start;start=next;}
 return start;
}
'''
    (public/'bridge.cpp').write_text(bridge);library=public/'libpublic.dylib'
    command=['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib','-fvisibility=hidden',
             '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',str(public/'bridge.cpp'),'-o',str(library)]
    subprocess.run(command,check=True);api=ctypes.CDLL(str(library))
    api.amplitude.argtypes=[ctypes.c_float,ctypes.c_int];api.amplitude.restype=ctypes.c_double
    api.hyperbolic.argtypes=[ctypes.c_float,ctypes.c_int];api.hyperbolic.restype=ctypes.c_double
    api.publicFrequency.argtypes=[];api.publicFrequency.restype=ctypes.c_float
    api.heldControl.argtypes=[ctypes.c_float,ctypes.c_float,ctypes.c_float];api.heldControl.restype=ctypes.c_float
    direct=[inverse([coefficients[0],coefficients[1],b2,coefficients[3],coefficients[4]]) for b2 in (.42367255687713623,.4236725866794586)]
    boxes=[]
    for ulps in (0,16,17):
        intervals=[]
        for index,value in enumerate(coefficients):
            centers=[bits(value)] if index!=2 else [bits(.42367255687713623),bits(.4236725866794586)]
            bounds=[number(min(centers)-ulps),number(max(centers)+ulps)]
            intervals.append([min(bounds),max(bounds)])
        corners=[inverse(list(values)) for values in itertools.product(*intervals)]
        ranges={key:[min(value[key] for value in corners),max(value[key] for value in corners)] for key in direct[0]}
        boxes.append({'coefficient_stagnation_ulps':ulps,'coefficient_intervals':intervals,'algebraic_ranges':ranges})
    bounds=boxes[-1]['algebraic_ranges'];gain_held=float(api.heldControl(0,8,DECAY));public_frequency=float(api.publicFrequency())
    frequencies=[]
    for name,target in [('nominal6720',6720.),('public_pow_C1',public_frequency)]:
        held=float(api.heldControl(40,target,DECAY))
        frequencies.append({'formula':name,'nominal_target_hz':target,'no_snap_held_hz':held,
                            'target_in_filter_frequency_box':bounds['frequency_hz'][0]<=target<=bounds['frequency_hz'][1],
                            'held_in_filter_frequency_box':bounds['frequency_hz'][0]<=held<=bounds['frequency_hz'][1],
                            'upward_interval_overlaps_filter_frequency_box':held<=bounds['frequency_hz'][1] and target>=bounds['frequency_hz'][0]})
    gain_values=[number(value) for value in range(bits(gain_held),bits(8.)+1)]
    amplitude_rows=[]
    for mode,name in enumerate(('standard_pow','public_db_half_gain','sqrt_public_db_full_gain')):
        values=[float(api.amplitude(gain,mode)) for gain in gain_values]
        compatible=[gain for gain,value in zip(gain_values,values) if bounds['amplitude'][0]<=value<=bounds['amplitude'][1]]
        amplitude_rows.append({'formula':name,'A_at_gain8':float(api.amplitude(8,mode)),
                               'A_at_no_snap_held_gain':values[0],'A_over_bounded_float_gain_interval':[min(values),max(values)],
                               'fits_amplitude_box_at_gain8':bounds['amplitude'][0]<=float(api.amplitude(8,mode))<=bounds['amplitude'][1],
                               'compatible_gain_state_count':len(compatible),
                               'compatible_gain_state_range':[] if not compatible else [min(compatible),max(compatible)]})
    hyperbolic_rows=[]
    # The argument depends monotonically on w in this narrow sub-pi/2 interval;
    # conservatively inspect endpoints and the direct C1 center. Public float
    # rounding is reported explicitly; no coefficient or bandwidth is adjusted.
    w_values=[bounds['w'][0],direct[0]['w'],bounds['w'][1]]
    for mode,name in enumerate(('standard_sinh','public_fastsinh','public_fastersinh')):
        rows=[]
        for w in w_values:
            sine=math.sin(w);argument=math.log(2)*.5*1.9*w/sine
            value=float(api.hyperbolic(argument,mode));alpha=sine*value
            rows.append({'frequency_hz':w*RATE/(2*math.pi),'argument_float':float(np.float32(argument)),
                         'sinh_value':value,'alpha':alpha,
                         'equivalent_standard_BW':2/math.log(2)*sine/w*math.asinh(value)})
        alpha_range=[min(row['alpha'] for row in rows),max(row['alpha'] for row in rows)]
        hyperbolic_rows.append({'formula':name,'fixed_nominal_BW':1.9,'rows':rows,'alpha_range':alpha_range,
                                'overlaps_coefficient_alpha_box':alpha_range[0]<=bounds['alpha'][1] and alpha_range[1]>=bounds['alpha'][0]})
    result={'direct_C1_RBJ_inversions':direct,'conditional_coefficient_boxes':boxes,
            'gain_state':{'target':8.,'no_snap_FMA_held':gain_held,'float_states_examined':len(gain_values),'decay':DECAY},
            'frequency_tests':frequencies,'amplitude_tests':amplitude_rows,'nominal_BW1_9_hyperbolic_tests':hyperbolic_rows,
            'compile_command':command,'library_sha256':sha(library),
            'input_model_lock_unchanged':sha(INPUT)==json.loads((ROOT/'DECLARATION.json').read_text())['input_sha256']}
    dump(ROOT/'RESULTS.json',result)
    print(json.dumps({'coefficient_bounds17ULP':bounds,'frequency':frequencies,'amplitude':amplitude_rows,'sinh':hyperbolic_rows},indent=2))


if __name__=='__main__':main()
