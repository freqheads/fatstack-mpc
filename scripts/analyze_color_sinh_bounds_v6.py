#!/usr/bin/env python3
"""Exhaust all float sinh arguments in the coefficient-implied C1 interval."""
import ctypes
import json
import math
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1]/'measurements/refinement-v6-2026-12-15/color-target-constraints'


def main():
    destination=ROOT/'EXHAUSTIVE-SINH-BOUNDS.json';assert not destination.exists()
    source=json.loads((ROOT/'RESULTS.json').read_text())
    bounds=source['conditional_coefficient_boxes'][-1]['algebraic_ranges'];low,high=bounds['w']
    argument=lambda w:math.log(2)*.5*1.9*w/math.sin(w)
    bit=lambda value:int(np.array(np.float32(value)).view(np.uint32))
    number=lambda value:float(np.array(value,np.uint32).view(np.float32))
    first,last=bit(argument(low))-8,bit(argument(high))+8
    (ROOT/'EXHAUSTIVE-SINH-DECLARATION.json').write_text(json.dumps({
        'scope':'Strengthen the previous endpoint/midpoint scalar check to a complete float argument enclosure; no new formula family or data.',
        'fixed_BW':1.9,'argument_bits':[first,last],
        'slack':'Expand ideal argument endpoints by8floatULP to cover ordinary float expression rounding; expand sin(w) enclosure by1e-7 absolute. This deliberately weakens the exclusion test.',
        'formulas':['standard sinh','public fastsinh','public fastersinh'],
        'coefficient_alpha_range':bounds['alpha']},indent=2)+'\n')
    library=ctypes.CDLL(str(ROOT/'public/libpublic.dylib'))
    api=library.hyperbolic;api.argtypes=[ctypes.c_float,ctypes.c_int];api.restype=ctypes.c_double
    sine=[math.sin(low)-1e-7,math.sin(high)+1e-7];rows=[]
    for mode,name in enumerate(('standard_sinh','public_fastsinh','public_fastersinh')):
        values=[float(api(number(value),mode)) for value in range(first,last+1)]
        alpha=[sine[0]*min(values),sine[1]*max(values)]
        rows.append({'formula':name,'argument_float_values_examined':len(values),
                     'sinh_value_range':[min(values),max(values)],'conservative_alpha_range':alpha,
                     'overlaps_coefficient_alpha_range':alpha[0]<=bounds['alpha'][1] and alpha[1]>=bounds['alpha'][0]})
    result={'rows':rows,'coefficient_alpha_range':bounds['alpha'],
            'all_three_excluded_under_declared_bounds':all(not row['overlaps_coefficient_alpha_range'] for row in rows)}
    destination.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))


if __name__=='__main__':main()
