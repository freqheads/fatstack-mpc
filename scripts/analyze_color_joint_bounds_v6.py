#!/usr/bin/env python3
"""Joint RBJ feasibility from the independently validated held C1 bits."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

PROJECT=Path(__file__).resolve().parents[1]
ROOT=PROJECT/'measurements/refinement-v6-2026-12-15/color-target-constraints'
HELD_BITS=[1067434512,3217137456,1054403484,3217137456,1059846624]


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def value(bits):return float(np.array(bits,np.uint32).view(np.float32))


def main():
    assert not(ROOT/'JOINT-RESULTS.json').exists()
    base=json.loads((ROOT/'RESULTS.json').read_text());held=list(map(value,HELD_BITS))
    fresh=PROJECT/'measurements/refinement-v6-2026-12-15/color-isolation/float-kernel/fresh-results.json'
    dump(ROOT/'EXACT-C1-UPDATE.json',{'held_bits':HELD_BITS,'held_coefficients':held,
          'provenance':'Root and exact_linear report independently validated unique C1 b2;98,304 fresh raw left samples exact under chained-FMA DFI.',
          'fresh_results':str(fresh),'fresh_results_sha256':sha(fresh),
          'conditional_history':'Prior-active Color1 held endpoint, not intended target bits or a general Color law.'})
    dump(ROOT/'JOINT-DECLARATION.json',{
          'purpose':'Marginal inverse ranges alone do not establish a coherent target. Intersect all five normalized-real-RBJ coefficient inequalities for fixed surviving amplitude and known frequency targets.',
          'coefficient_radii':[16,17],'A':'sqrt(public_db(8)), the only tested amplitude compatible at a snapped gain8 under the17ULP marginal bound.',
          'frequencies':['nominal6720','public_pow_C1=6720.05078125'],
          'linear_reduction':'For C=A^2-1 and t=a2, b0=1+C*(1-t)/2; b2=t*(1+C/2)-C/2; a1=b1=-cos(w)*(1+t). Every box constraint is linear in t. The interval intersection is exact for the assumed ideal normalized RBJ form.',
          'BW':'Invert alpha=A*(1-t)/(1+t) at the resulting interval endpoints to bound admissible effective standard-sinh BW. This is an algebraic feasible interval, not a fitted replacement constant.',
          'legacy_witness':'Evaluate only the unchanged legacyBW1.893 standard-sinh target with the surviving snapped amplitude at the two named frequencies; report exact target differences in held-coefficient ULP. No new BW optimized or adopted.'})
    A=next(row['A_at_gain8'] for row in base['amplitude_tests'] if row['formula']=='sqrt_public_db_full_gain')
    rows=[]
    for radius in (16,17):
        bounds=[]
        for center in HELD_BITS:
            pair=[value(center-radius),value(center+radius)];bounds.append([min(pair),max(pair)])
        for frequency in (6720.,6720.05078125):
            w=2*math.pi*frequency/96000;cosine=math.cos(w);C=A*A-1
            intervals={'a2':bounds[4],
              'from_b0':[1-2*(bounds[0][1]-1)/C,1-2*(bounds[0][0]-1)/C],
              'from_b2':[(bounds[2][0]+C/2)/(1+C/2),(bounds[2][1]+C/2)/(1+C/2)],
              'from_a1':[-bounds[3][1]/cosine-1,-bounds[3][0]/cosine-1],
              'from_b1':[-bounds[1][1]/cosine-1,-bounds[1][0]/cosine-1]}
            lower=max(x[0] for x in intervals.values());upper=min(x[1] for x in intervals.values());feasible=lower<=upper
            bw=[]
            if feasible:
                for a2 in (lower,upper):
                    alpha=A*(1-a2)/(1+a2)
                    bw.append(2/math.log(2)*math.sin(w)/w*math.asinh(alpha/math.sin(w)))
                bw.sort()
            alpha=math.sin(w)*math.sinh(math.log(2)*.5*1.893*w/math.sin(w));normalization=1/(1+alpha/A)
            target=[(1+alpha*A)*normalization,-2*math.cos(w)*normalization,(1-alpha*A)*normalization,
                    -2*math.cos(w)*normalization,(1-alpha/A)*normalization]
            differences=[(a-b)/abs(float(np.spacing(np.float32(b)))) for a,b in zip(target,held)]
            rows.append({'coefficient_radius_ulps':radius,'frequency_hz':frequency,'A':A,
                         'a2_intervals_by_identity':intervals,'joint_a2_intersection':[lower,upper],
                         'feasible':feasible,'admissible_effective_standard_sinh_BW':bw,
                         'legacy_BW1_893_target_coefficients':target,'legacy_target_minus_held_ulps':differences,
                         'legacy_target_inside_all_coefficient_bounds':all(low<=actual<=high for actual,(low,high) in zip(target,bounds))})
    result={'held_bits':HELD_BITS,'held_coefficients':held,'rows':rows,
            'cautions':['These are conditional normalized-real-RBJ and coefficient-stagnation bounds. A different alpha/A implementation, normalization, interpolation algorithm or larger measured offset requires its own justified analysis.',
                        'No coherent new target generator has been established. No new renders or product changes occurred.']}
    dump(ROOT/'JOINT-RESULTS.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
