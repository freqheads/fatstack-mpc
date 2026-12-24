#include <vector>
#include <cmath>
#include <cassert>
extern "C" void render(const float*,float*,float*,float*,float*,float*,int,int,float,double,unsigned long long*);
int main(){int n=8192;std::vector<float>x(n),a(n),b(n),c(n),d(n),e(n);for(int i=512;i<n-1024;++i)x[i]=float(1.5*sin(.13*i));for(int f:{2,4,8}){unsigned long long q[3]={};render(x.data(),a.data(),b.data(),c.data(),d.data(),e.data(),n,f,.9f,4.,q);assert(q[1]==0);assert(q[2]>0);for(auto*p:{&a,&b,&c,&d,&e})for(float v:*p)assert(std::isfinite(v));}}
