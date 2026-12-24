#define main unusedAdaptiveHostEntry
#include "../adaptive-oversampling/host.cpp"
#undef main
// Actual released/candidate ABI comparisons under identical lifecycle events.
int main(int argc,char** argv){try{
 require(argc==8,"Expected reference candidate rate block initial-mode automate frames");
 const int rate=std::stoi(argv[3]),block=std::stoi(argv[4]),initial=std::stoi(argv[5]),dynamic=std::stoi(argv[6]),frames=std::stoi(argv[7]);
 std::vector<float> input(std::size_t(frames)*2),a(std::size_t(1024)*2),b(std::size_t(1024)*2);
 std::cin.read(reinterpret_cast<char*>(input.data()),std::streamsize(input.size()*sizeof(float)));require(std::cin.gcount()==std::streamsize(input.size()*sizeof(float)),"Short diagnostic source");
 FatstackRun ref(argv[1],rate,block,55,48,0,initial,false),candidate(argv[2],rate,block,55,48,0,initial,false);
 std::array<FatstackRun*,2> runs{{&ref,&candidate}};
 for(auto* r:runs)for(auto& buffer:r->audio)buffer.resize(1024);
 std::uint64_t words=0,unequal=0;double maxError=0;int cursor=0,changes=0;bool finite=true;
 const std::array<int,12> boundaries{{97,211,997,2023,4096,5111,6143,8191,10003,12017,14009,frames}};
 std::size_t edge=0;int currentBlock=block;
 while(cursor<frames){
  if(edge<boundaries.size()&&cursor==boundaries[edge]){
   for(auto* r:runs){auto* e=r->e;
    if(dynamic){const int sequence[]{3,1,2,0,3,2,1,3,0,2,3,1};e->setParameter(e,4,float(sequence[edge%12])/3);}
    e->setParameter(e,0,edge%2?.5f:.9f);
    e->setParameter(e,1,float((edge*17+23)%101)/100);e->setParameter(e,2,float((edge*29+11)%101)/100);e->setParameter(e,3,edge%2?.67f:.41f);
    if(cursor==2023){e->setParameter(e,6,.37f);e->setParameter(e,5,1);}
    if(cursor==4096){e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));}
    if(cursor==5111){e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate==48000?96000:48000));}
    if(cursor==6143){e->dispatcher(e,effSetBlockSize,0,1024,nullptr,0);}
    if(cursor==8191){void* data=nullptr;auto size=e->dispatcher(e,effGetChunk,0,0,&data,0);require(size>0&&data,"No saved state");std::vector<unsigned char> chunk((unsigned char*)data,(unsigned char*)data+size);require(e->dispatcher(e,effSetChunk,0,size,chunk.data(),0)!=0,"State reload rejected");}
   }
   if(cursor==6143)currentBlock=1024;
   ++edge;++changes;
  }
  int n=std::min(currentBlock,frames-cursor);if(edge<boundaries.size())n=std::min(n,boundaries[edge]-cursor);
  require(n>0,"Bad event schedule");
  ref.process(input,cursor,n,a.data());candidate.process(input,cursor,n,b.data());
  for(int j=0;j<2*n;++j){++words;finite=finite&&std::isfinite(a[j])&&std::isfinite(b[j]);if(std::memcmp(&a[j],&b[j],sizeof(float)))++unequal;maxError=std::max(maxError,std::abs(double(a[j])-b[j]));}
  cursor+=n;
 }
 std::cout<<std::setprecision(17)<<"{\"rate\":"<<rate<<",\"initial_block\":"<<block<<",\"initial_mode\":"<<initial<<",\"factor_automation\":"<<dynamic<<",\"words\":"<<words<<",\"unequal\":"<<unequal<<",\"max_error\":"<<maxError<<",\"finite\":"<<(finite?"true":"false")<<",\"event_boundaries\":"<<changes<<"}\n";
 return finite&&unequal==0?0:1;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}}
