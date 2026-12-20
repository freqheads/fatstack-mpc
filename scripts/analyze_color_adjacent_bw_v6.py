#!/usr/bin/env python3
"""Three prebounded adjacent-BW trajectory hypotheses, with an exact-bit gate."""
import ctypes
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np

PROJECT=Path(__file__).resolve().parents[1]
ROOT=PROJECT/'measurements/refinement-v6-2026-12-15/color-target-constraints'
OUT=ROOT/'adjacent-bw'
HELD=[1067434512,3217137456,1054403484,3217137456,1059846624]


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def bits(value):return int(np.array(np.float32(value)).view(np.uint32))
def number(value):return float(np.array(value,np.uint32).view(np.float32))


def main():
    OUT.mkdir(exist_ok=False)
    joint=json.loads((ROOT/'JOINT-RESULTS.json').read_text())
    row=next(row for row in joint['rows'] if row['coefficient_radius_ulps']==17 and row['frequency_hz']==6720.05078125)
    low,high=row['admissible_effective_standard_sinh_BW'];first,last=bits(low),bits(high)
    if number(first)>low:first-=1
    if number(last)<high:last+=1
    candidates=[{'bits':value,'bandwidth':number(value)} for value in range(first,last+1)]
    assert len(candidates)==3
    dump(OUT/'DECLARATION.json',{
      'authorization':'Root requested bounded adjacent-float trajectory tests, after separately testing the literalBW previous-target alternative.',
      'target_family':'Frozen originalCOLOUR target-minus-current32-float-add law, existing public frequency/sqrt-public-dB amplitude/standard float sinh/reciprocal math, known snap controls and firstwake0.',
      'candidate_derivation':'Only float bandwidths in or immediately bracketing the conditional algebraic interval; exactly3, listed before simulation.',
      'algebraic_interval':row['admissible_effective_standard_sinh_BW'],'candidates':candidates,
      'exact_C1_held_bits':HELD,
      'gate':'All5heldC1bits must match; retain down-to.04 and0 predictions too. No widening after failure. Any unique match still requires unused-history/audio prediction and independent validation before adoption.',
      'conditional':'The interval applies only to the target-minus-current family. No exclusion of general target-difference trajectories with other math is implied.',
      'literal_previous_target_control_results_sha256':sha(ROOT/'trajectory-control/RESULTS.json'),
      'no_new_renders':True,'no_production_change':True})
    shutil.copy2(ROOT/'trajectory-control/FastApproxMath.h',OUT/'FastApproxMath.h')
    colour=(ROOT/'trajectory-control/COLOUR-original.cpp').read_text()
    assert colour.count('1.893f')==1
    (OUT/'COLOUR.cpp').write_text(colour.replace('1.893f','researchBandwidth'))
    source=r'''
#include "FastApproxMath.h"
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
struct Coefficients{double b0,b1,b2,a1,a2;};
static float researchBandwidth;
#include "COLOUR.cpp"
float smooth(float state,float target){float next=std::fma(.99896240234375f,state-target,target);return next==state?target:next;}
extern "C" __attribute__((visibility("default")))void run(float bandwidth,float after,int inspectFrame,double*output,uint32_t*bits,uint32_t*targetBits){
 researchBandwidth=bandwidth;MeasuredColourRamp model;float frequency=40,gain=0;Coefficients held{};
 for(int frame=0;frame<=inspectFrame;++frame){
  const float color=frame<384000?1.f:after;
  const float targetFrequency=color<=0?40.f:40.f+6680.f*fatstackMath::pow(color,3.219f);
  frequency=smooth(frequency,targetFrequency);gain=smooth(gain,8.f*color);
  held=model.sample(96000,frequency,gain,unsigned(frame&31),frame==0);
 }
 const auto target=MeasuredColourRamp::calculate(96000,frequency,gain);
 double values[5]={held.b0,held.b1,held.b2,held.a1,held.a2};
 for(int k=0;k<5;++k){output[k]=values[k];float f=static_cast<float>(values[k]);std::memcpy(bits+k,&f,4);std::memcpy(targetBits+k,&target[k],4);}
}
'''
    (OUT/'bridge.cpp').write_text(source);library=OUT/'libadjacent.dylib'
    command=['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib','-fvisibility=hidden',
             '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',str(OUT/'bridge.cpp'),'-o',str(library)]
    subprocess.run(command,check=True);api=ctypes.CDLL(str(library)).run
    api.argtypes=[ctypes.c_float,ctypes.c_float,ctypes.c_int,ctypes.POINTER(ctypes.c_double),ctypes.POINTER(ctypes.c_uint32),ctypes.POINTER(ctypes.c_uint32)];api.restype=None
    rows=[]
    for candidate in candidates:
        histories=[]
        for endpoint,after,inspect in [('C1',1.,240000),('C004',.04,408000),('C0',0.,408000)]:
            coeff=(ctypes.c_double*5)();state=(ctypes.c_uint32*5)();target=(ctypes.c_uint32*5)()
            api(candidate['bandwidth'],after,inspect,coeff,state,target)
            histories.append({'endpoint':endpoint,'coefficients':list(coeff),'held_bits':list(state),'target_bits':list(target),
                              'held_minus_target_bits':[int(a)-int(b) for a,b in zip(state,target)],
                              'C1_held_bit_differences':[] if endpoint!='C1' else [int(a)-b for a,b in zip(state,HELD)],
                              'C1_all5_bits_equal':endpoint=='C1' and list(state)==HELD})
        rows.append({**candidate,'histories':histories,'matches_C1':histories[0]['C1_all5_bits_equal']})
    result={'candidates':rows,'matching_bandwidth_bits':[row['bits'] for row in rows if row['matches_C1']],
            'space_exhausted_without_widening':True,'compile_command':command,'library_sha256':sha(library),
            'no_new_renders':True,'no_production_change':True}
    dump(OUT/'RESULTS.json',result);print(json.dumps(result,indent=2))


if __name__=='__main__':main()
