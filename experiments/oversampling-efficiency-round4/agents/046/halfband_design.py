"""Private explicit windowed halfband design proposal; setup only."""
import numpy as np
from scipy.signal import firwin

def windowed_halfband(length, beta=8.):
    if length<5 or length%4!=1 or not np.isfinite(beta) or beta<0:
        raise ValueError("length must be 4m+1 >=5 and beta finite nonnegative")
    h=firwin(length,.5,window=('kaiser',beta),scale=False);m=length//2
    h[np.arange(length)%2==m%2]=0;h[m]=.5
    non=np.arange(length)!=m;h[non]*=.5/h[non].sum()
    return h.astype(np.float32)
