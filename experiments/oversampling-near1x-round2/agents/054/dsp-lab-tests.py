from pathlib import Path
import importlib.util
import numpy as np
p=Path(__file__).parent/'src/dsp_lab/periodic_metadata.py'
s=importlib.util.spec_from_file_location('periodic_metadata',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
count=0
for f in [1,2,4,8]:
 a=np.array([0,1,-1,0],dtype=np.float32)
 assert np.array_equal(m.periodic_linear_upsample(a,f)[::f],a);count+=1
 assert np.array_equal(m.periodic_linear_upsample(np.ones(4,dtype=np.float32),f),np.ones(4*f,dtype=np.float32));count+=1
for a,f in [(np.array([]),2),(np.array([np.nan]),2),(np.array([1]),0),(np.array([1]),1.5)]:
 try:m.periodic_linear_upsample(a,f);raise AssertionError('accepted invalid')
 except ValueError:count+=1
assert count==12
print('12 periodic metadata contracts pass')
