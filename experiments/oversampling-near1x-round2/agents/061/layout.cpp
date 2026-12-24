#include <dsp_lab/runtime_ring_columns.hpp>
#include <cassert>
#include <cstdio>
#include <cstring>
struct Frame {double input[2]{};float legacy[2]{};float knee=.9f;double gain=1;bool active=false,post=false;};
using Store=dsp_lab::runtime::RingColumns<128,double,double,float,float,float,double,bool,bool>;
int main(){Store a;std::array<double,128> input;std::size_t checks=0;
for(std::size_t start=0;start<128;++start)for(std::size_t count: {0,1,37,64,128}){a.column<0>().fill(-1);for(int i=0;i<128;++i)input[i]=i+.125;a.write<0>(start,input.data(),count);for(std::size_t i=0;i<count;++i){assert(a.column<0>()[(start+i)%128]==input[i]);++checks;}}
printf("{\"frame_bytes\":%zu,\"aos_history_bytes\":%zu,\"soa_history_bytes\":%zu,\"wrapped_word_checks\":%zu}\n",sizeof(Frame),sizeof(std::array<Frame,128>),sizeof(Store),checks);
}
