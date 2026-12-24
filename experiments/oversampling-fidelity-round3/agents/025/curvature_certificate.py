"""Private generic bounded interpolation certificate; scalar Float64 contract."""
import math

def support_norms(kernels):
    """Explicit odd/even kernels share aligned support. No allocation contract."""
    defect=[]; adjacent=[]; dc=[]
    for p in (1,3,5,7):
        d=[a-(b+c)*.5 for a,b,c in zip(kernels[p],kernels[p-1],kernels[p+1])]
        e=[a-b for a,b in zip(kernels[p+1],kernels[p-1])]
        defect.append(sum(map(abs,d))); adjacent.append(sum(map(abs,e)))
        dc.append(abs(sum(d))+abs(sum(e)))
    return max(defect),max(adjacent),max(dc)

def bound(radius, center, defect_norm, adjacent_norm, dc_defect, curvature,
          knee_range, gain_range, max_gain, rounding=1e-12):
    """Nonnegative finite explicit arguments; nonfinite returns infinity.

    Caller supplies valid derivative bounds and full interpolation/history support.
    Stateless, no latency, no hidden signal evaluations; allocates no arrays.
    """
    args=(radius,defect_norm,adjacent_norm,dc_defect,curvature,knee_range,gain_range,max_gain,rounding)
    if any(not math.isfinite(v) or v<0 for v in args) or not math.isfinite(center):
        return math.inf
    delta=radius*defect_norm+abs(center)*dc_defect
    step=radius*adjacent_norm+abs(center)*dc_defect
    return max_gain*(delta+curvature*step*step/8+2*knee_range)+gain_range+rounding
