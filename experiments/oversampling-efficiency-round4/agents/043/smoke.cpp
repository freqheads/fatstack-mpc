#include "PhysicalGuardbandCoefficients.h"
#include <iostream>
int main(){int checks=0;for(int rate:{44100,48000})for(int factor:{2,4,8}){auto v=fatstackPhysicalEdges043::taps(rate,factor);if(v.size()!=std::size_t(32*factor+1))return 1;for(std::size_t i=0;i<v.size();++i)if(v[i]!=v[v.size()-1-i])return 2;++checks;}try{fatstackPhysicalEdges043::taps(8000,8);return 3;}catch(const std::invalid_argument&){}std::cout<<checks<<" symmetric coefficient plans; unsupported rate rejected\n";}
