#include <dsp_lab/runtime_dynamics.hpp>
extern "C" void law(const double*x,double*y,int n,float k){for(int i=0;i<n;++i)y[i]=dsp_lab::runtime::softClip(float(x[i]),k);}
