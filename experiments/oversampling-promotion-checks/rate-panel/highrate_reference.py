"""Fatstack fixed-response recipe, derived from the frozen independent check.
Only the declared continuation changes from1536 to480 frames for this panel.
"""
import numpy as np
from scipy.signal import upfirdn

def highrate_reference(c,factor,post):
 n=len(c)+480;k=np.pad(c[:,2],(0,480),mode='edge');t=np.arange(512*factor+1,dtype=float)-256*factor;fc=.49/factor
 h=2*fc*np.sinc(2*fc*t)*np.exp(-.5*(t/(factor*32))**2);h/=h.sum();y=np.empty((n,2),np.float32)
 for ch in range(2):
  x=np.pad(c[:,ch],(0,480));hi=upfirdn(h*factor,x,up=factor)
  # C++ consumes exactly n*factor interpolated samples. Future FIR tail cannot affect this causal record.
  hi=hi[:n*factor]
  for start in range(0,len(hi),262144):
   end=min(len(hi),start+262144);indices=np.arange(start,end,dtype=np.int64);base=indices//factor-256;phase=(indices%factor)/factor
   ka=k[np.maximum(0,base)];kb=k[np.maximum(0,base+1)];knee=ka+(kb-ka)*phase
   v=hi[start:end];magnitude=np.abs(v);span=1-knee;clipped=np.copysign(knee+span*np.tanh((magnitude-knee)/np.maximum(span,1e-300)),v)
   hard=span<=0;clipped[hard]=np.clip(v[hard],-1,1);v[:]=np.where(magnitude<knee,v,clipped)
  lo=upfirdn(h,hi,down=factor)[:n];y[:,ch]=(lo.astype(np.float32).astype(np.float64)*post).astype(np.float32)
 return y
