#include "DynamicsMath.h"
extern "C" void envelope(const float*x,float*e,int n,int warm){double state=0.;for(int w=0;w<warm;++w)for(int i=0;i<n;++i)state=fatstackDynamics::envelope(state,std::abs(x[i]));for(int i=0;i<n;++i){state=fatstackDynamics::envelope(state,std::abs(x[i]));e[i]=static_cast<float>(state);}}
extern "C" void gain(const float*x,const float*e,float*y,int n,float threshold){for(int i=0;i<n;++i)y[i]=x[i]*fatstackDynamics::reduction(e[i],threshold);}
extern "C" void multiply(const float*x,const float*g,float*y,int n){for(int i=0;i<n;++i)y[i]=x[i]*g[i];}
