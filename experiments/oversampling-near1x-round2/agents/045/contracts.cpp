#include <vector>
#include <cmath>
#include <cassert>
#include <cstdint>
extern "C" void render(const float*,double*,double*,double*,double*,double*,int,float,double,double,unsigned long long*);
int main(){
  constexpr int n=1024;
  for(int k=0;k<24;++k){
    std::vector<float>x(n);std::vector<double>a(n),b(n),s(n),e(n),neg(n);
    for(int i=63;i<n-96;++i)x[i]=float((.02+k*.11)*std::sin((.002+k*.061)*i));
    if(k%3==0){x[201]=8;x[202]=-8;}
    unsigned long long c[4]={};render(x.data(),a.data(),b.data(),s.data(),e.data(),neg.data(),n,.7f,4.,.001,c);
    assert(c[1]==0);
    for(int i=0;i<n;++i){assert(std::isfinite(a[i])&&std::isfinite(b[i]));assert(std::abs(s[i]-a[i])<=.001000001);}
  }
}
