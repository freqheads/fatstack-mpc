#!/usr/bin/env python3
"""Diagnose the research Color coefficient candidate's endpoint pole stability."""
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'measurements/sample-accuracy-2026-12-15/linear-v3'
CPP = r'''
#include "ColorCoefficientCandidate.h"
#include <cmath>
extern "C" void final_coeff(double rate,float before,float after,float*out) {
 fatstackResearch::ColorCoefficientCandidate c; float fs=40,gs=0;
 float decay=std::exp(-1/(.01*rate));
 if(rate==44100)decay=.99773406982421875f;
 if(rate==48000)decay=.997920989990234375f;
 if(rate==96000)decay=.99896240234375f;
 for(unsigned long long n=0;n<(unsigned long long)(rate*.4);++n){
  float color=n<(unsigned long long)(rate*.1)?before:after;
  float ft=c.frequency(color),gt=8*color,old=fs;
  fs=std::fma(decay,fs-ft,ft);if(fs==old)fs=ft;
  old=gs;gs=std::fma(decay,gs-gt,gt);if(gs==old)gs=gt;
  c.beginSample(rate,fs,gs,color,n,n==0);c.endSample();
 }
 for(int k=0;k<5;k++)out[k]=c.coefficients()[k];
}
'''


def main():
    header = OUT/'ColorCoefficientCandidate.h'
    rows = []
    with tempfile.TemporaryDirectory(prefix='fatstack-color-poles-') as temporary:
        temporary = Path(temporary)
        source, library = temporary/'check.cpp', temporary/'check.dylib'
        source.write_text(CPP)
        subprocess.run(['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math',
                        '-shared','-dynamiclib','-isystem',
                        '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
                        '-I',str(OUT),'-I',str(ROOT/'plugins/Fatstack/src'),str(source),
                        '-o',str(library)],check=True)
        function = ctypes.CDLL(str(library)).final_coeff
        function.argtypes = [ctypes.c_double,ctypes.c_float,ctypes.c_float,
                             np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')]
        function.restype = None
        for rate in (44100,48000,96000,192000,384000,768000,1536000,3072000):
            for before, after in ((.04,.04),(.86,.04),(0.,.04)):
                coefficients = np.zeros(5,dtype=np.float32)
                function(rate,before,after,coefficients)
                poles = np.roots([1.,float(coefficients[3]),float(coefficients[4])])
                rows.append({'rate':rate,'history':[before,after],
                             'coefficients':coefficients.astype(float).tolist(),
                             'dc_denominator':1.+float(coefficients[3])+float(coefficients[4]),
                             'maximum_pole_radius':float(max(abs(poles))),
                             'strictly_stable':bool(max(abs(poles))<1)})
    report = {'scope':'Research-only candidate endpoints after0.4s, including raw and oversampled rates. No fitting.',
              'candidate_header_sha256':hashlib.sha256(header.read_bytes()).hexdigest(),
              'helper_sha256':hashlib.sha256(CPP.encode()).hexdigest(),
              'rows':rows,'unstable_or_marginal':sum(not r['strictly_stable'] for r in rows)}
    # A separate reproduction report preserves the original diagnostic's hash.
    (OUT/'candidate-domain-stability-reproduced.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Unstable or marginal candidate endpoints:',report['unstable_or_marginal'],'of',len(rows))
    if report['unstable_or_marginal'] != 4:
        raise RuntimeError('Candidate result changed; inspect the full report before drawing conclusions')


if __name__ == '__main__':
    main()
