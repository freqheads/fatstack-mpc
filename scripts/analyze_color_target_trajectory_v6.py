#!/usr/bin/env python3
"""Compare two declared coefficient-update laws at unchanged literal BW1.893."""
import ast
import ctypes
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

PROJECT=Path(__file__).resolve().parents[1]
ROOT=PROJECT/'measurements/refinement-v6-2026-12-15/color-target-constraints/trajectory-control'
SOURCE=PROJECT/'scripts/trial_color_ramp_v6.py'
HELD=[1067434512,3217137456,1054403484,3217137456,1059846624]


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def main():
    ROOT.mkdir(parents=True,exist_ok=False)
    source=SOURCE.read_text();nodes=ast.parse(source).body
    colour=next(ast.literal_eval(node.value) for node in nodes if isinstance(node,ast.Assign) and
                any(isinstance(target,ast.Name) and target.id=='COLOUR' for target in node.targets))
    assert colour.count('1.893f')==1 and colour.count('(target[k]-current[k])')==1
    dump(ROOT/'DECLARATION.json',{
      'root_authorized_alternative':'A32frame delta may use newTarget minus previousTarget, while current accumulates float additions without resetting to previousTarget. This preserves cumulative rounding drift and invalidates a16ULP held-target bound.',
      'source':str(SOURCE),'source_sha256':sha(SOURCE),'COLOUR_sha256':hashlib.sha256(colour.encode()).hexdigest(),
      'models':['Unchanged provisional target-minus-current correction','Previous-target delta with unchanged literalBW1.893 and all other math identical'],
      'controls':'96k known decay0.99896240234375, floatFMA parameter smoothing with stagnation snap, frequency40+6680*public_pow(Color,3.219), sqrt(public_db(gain)), gain8*Color; reset frequency40/gain0; firstwakeframe0 snaps.',
      'histories':['C1heldfromframe0, inspectframe240000(2.5s)','C1→.04atframe384000, inspectframe408000','C1→0atframe384000, inspectframe408000'],
      'criteria':'Require all5C1heldbits exact. Compare C.04/C0 direct feedthrough and full independently estimated endpoint vectors with status retained; no BW refinement before this control.',
      'no_fitting':'No free constant/trajectory fit, no grid, no new reference renders, no production change. Bandwidth remains literal1.893 in both models.'})
    (ROOT/'SOURCE-trial_color_ramp_v6.py').write_text(source)
    (ROOT/'COLOUR-original.cpp').write_text(colour)
    shutil.copy2(PROJECT/'plugins/Fatstack/src/FastApproxMath.h',ROOT/'FastApproxMath.h')
    modified=colour.replace('struct MeasuredColourRamp {','struct TargetDifferenceColourRamp {\n    std::array<float,5> previousTarget{1,0,0,0,0};')
    modified=modified.replace('(target[k]-current[k])','(target[k]-previousTarget[k])')
    point='            for(size_t k=0;k<5;++k)delta[k]=(target[k]-previousTarget[k])*(1.f/32.f);'
    assert modified.count(point)==1;modified=modified.replace(point,point+'\n            previousTarget=target;')
    (ROOT/'COLOUR-target-difference.cpp').write_text(modified)
    cpp=r'''
#include "FastApproxMath.h"
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
struct Coefficients{double b0,b1,b2,a1,a2;};
#include "COLOUR-original.cpp"
#include "COLOUR-target-difference.cpp"
float smooth(float state,float target){float next=std::fma(.99896240234375f,state-target,target);return next==state?target:next;}
template<class Model>void evaluate(float after,int stepFrame,int inspectFrame,double*output,uint32_t*bitValues,float*states){
 Model model;float frequency=40,gain=0;Coefficients held{};
 for(int frame=0;frame<=inspectFrame;++frame){
  const float color=frame<stepFrame?1.f:after;
  const float targetFrequency=color<=0?40.f:40.f+6680.f*fatstackMath::pow(color,3.219f);
  frequency=smooth(frequency,targetFrequency);gain=smooth(gain,8.f*color);
  held=model.sample(96000,frequency,gain,unsigned(frame&31),frame==0);
 }
 double values[5]={held.b0,held.b1,held.b2,held.a1,held.a2};
 for(int k=0;k<5;++k){output[k]=values[k];float f=static_cast<float>(values[k]);std::memcpy(bitValues+k,&f,4);}
 states[0]=frequency;states[1]=gain;
}
extern "C" __attribute__((visibility("default")))void run(int mode,float after,int stepFrame,int inspectFrame,double*output,uint32_t*bits,float*states){
 if(mode==0)evaluate<MeasuredColourRamp>(after,stepFrame,inspectFrame,output,bits,states);
 else evaluate<TargetDifferenceColourRamp>(after,stepFrame,inspectFrame,output,bits,states);
}
'''
    (ROOT/'bridge.cpp').write_text(cpp);library=ROOT/'libtrajectory.dylib'
    command=['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib','-fvisibility=hidden',
             '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',str(ROOT/'bridge.cpp'),'-o',str(library)]
    subprocess.run(command,check=True);api=ctypes.CDLL(str(library)).run
    api.argtypes=[ctypes.c_int,ctypes.c_float,ctypes.c_int,ctypes.c_int,ctypes.POINTER(ctypes.c_double),ctypes.POINTER(ctypes.c_uint32),ctypes.POINTER(ctypes.c_float)];api.restype=None
    measured=json.loads((PROJECT/'measurements/refinement-v6-2026-12-15/color-isolation/float-kernel/MODEL-LOCK.json').read_text())['selected']
    rows=[]
    for mode,name in enumerate(('target_minus_current','new_target_minus_previous_target')):
        for endpoint,after,inspect in [('C1',1.,240000),('C004',.04,408000),('C0',0.,408000)]:
            values=(ctypes.c_double*5)();bits=(ctypes.c_uint32*5)();states=(ctypes.c_float*2)()
            api(mode,after,384000,inspect,values,bits,states)
            observed=HELD if endpoint=='C1' else measured[endpoint]['bits']
            rows.append({'trajectory':name,'endpoint':endpoint,'coefficients':list(values),'bits':list(bits),
                         'measured_conditional_bits':observed,'all5_bits_equal':list(bits)==observed,
                         'b0_bits_equal':bits[0]==observed[0],
                         'bit_differences':[int(a)-int(b) for a,b in zip(bits,observed)],
                         'frequency_state':float(states[0]),'gain_state':float(states[1]),
                         'comparison_status':'C1heldbits independently validated;C004/C0 nonexact estimate centers only' if endpoint!='C1' else 'ExactC1heldbits'})
    result={'rows':rows,'compile_command':command,'library_sha256':sha(library),
            'literal_BW_unchanged':True,'new_reference_renders':False,'source_snapshot_sha256':sha(ROOT/'SOURCE-trial_color_ramp_v6.py')}
    dump(ROOT/'RESULTS.json',result);print(json.dumps(result,indent=2))


if __name__=='__main__':main()
