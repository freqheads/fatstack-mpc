#include <cstdint>
static uint64_t work[4]={},unsafeChunks=0;
#include TEST_SOURCE
#include <cstdio>
#include <iostream>
int main(int argc,char**argv){FILE*f=fopen(argv[1],"wb");int cases=0;
for(int rate:{48000,192000})for(int block:{37,511})for(int ceiling:{1,2,3}){
 auto*e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;
 auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));
 e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);s->prepare(rate,block);s->reset();
 e->setParameter(e,3,1.f);e->setParameter(e,4,float(ceiling)/3);
 int onset=(rate/2/block+1)*block+block/2,total=onset+rate/10;
 float l[511],r[511],ol[511],orr[511];float*in[]={l,r};float*out[]={ol,orr};
 for(int t=0;t<total;t+=block){int n=std::min(block,total-t);for(int i=0;i<n;++i){l[i]=(t+i==onset)?1.f:0;r[i]=-l[i];}e->processReplacing(e,in,out,n);for(int i=0;i<n;++i){fwrite(ol+i,4,1,f);fwrite(orr+i,4,1,f);}}
 uint64_t c[7];s->copyIslandCounters(c);std::cerr<<rate<<","<<block<<","<<ceiling<<","<<onset<<","<<total;for(auto v:c)std::cerr<<","<<v;std::cerr<<"\n";
 e->dispatcher(e,effClose,0,0,nullptr,0);++cases;
}fclose(f);std::cout<<"{\"cases\":"<<cases<<",\"unsafe_chunks\":"<<unsafeChunks<<",\"path_frames\":["<<work[0]<<","<<work[1]<<","<<work[2]<<","<<work[3]<<"]}\n";}
