#include "adapter.cpp"
#include <cassert>
#include <cstring>
int main(){
 for(int f:{2,4,8}){
  double x[512]{},y[512]{},z[512]{};float k[512];std::fill_n(k,512,.7f);x[64]=.01;
  allocation(x,k,y,512,f,16,48,.46);single(x,k,z,512,f,16,48,.46);
  assert(std::memcmp(y,z,sizeof(y))==0);
  assert(std::max_element(y,y+512)-y==96);
  for(double a:y)assert(std::isfinite(a));
 }
}
