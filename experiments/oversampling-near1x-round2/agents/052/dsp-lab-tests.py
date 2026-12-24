import importlib.util
from pathlib import Path
import numpy as np
p=Path(__file__).parent/'src/dsp_lab/periodic_reference.py';s=importlib.util.spec_from_file_location('p',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
for f in [1,2,4,64]:
 n=1024;t=np.arange(n*f,dtype=float)/(48000*f);x=.3*np.sin(2*np.pi*1500*t);y=m.periodic_lowpass_decimate(x,f);assert np.max(abs(y-.3*np.sin(2*np.pi*1500*np.arange(n)/48000)))<2e-13
for x,f in [(np.zeros(5),2),(np.array([np.nan]),1),(np.zeros((2,2)),1),(np.zeros(8),0)]:
 try:m.periodic_lowpass_decimate(x,f)
 except ValueError:pass
 else:raise AssertionError('invalid accepted')
print('8 periodic reference contracts passed')
