#include <cstdint>
static int snapshotRemaining=0,snapshotPrevious=0,snapshotMode=0;
#include "/private/tmp/fatstack-swarm-048/src/Fatstack.cpp"
#include <iostream>
#include <cstring>
#include <cmath>
int main(){uint64_t words=0,unequal=0,nonfinite=0;int cases=0,fades=0,growths=0;
for(int rate:{8000,44100,48000,96000,192000})for(int block:{1,37,511,1024}){
 AEffect* fx[2];FatstackSkin* skin[2];
 for(int j=0;j<2;++j){fx[j]=mpc::detail::createEffect(new FatstackSkin(),nullptr);fx[j]->dispatcher=&fatstackSkinDispatcher;skin[j]=static_cast<FatstackSkin*>(mpc::detail::self(fx[j]));fx[j]->dispatcher(fx[j],effSetSampleRate,0,0,nullptr,float(rate));fx[j]->dispatcher(fx[j],effSetBlockSize,0,j?2048:1,nullptr,0);skin[j]->prepare(rate,j?2048:1);fx[j]->setParameter(fx[j],4,1.f);skin[j]->reset();}
 float x[2048]={},l[2][2048],r[2][2048];float* in[]={x,x};float* out[2][2]={{l[0],r[0]},{l[1],r[1]}};
 bool found=false;
 for(int k=0;k<rate/4/37+30;++k){for(int j=0;j<2;++j)fx[j]->processReplacing(fx[j],in,out[j],37);if(snapshotRemaining>0&&snapshotPrevious==3&&snapshotMode==1){found=true;break;}}
 fades+=found;
 // Grow actual SDK capacity outside processing while live fade remains pending.
 fx[0]->dispatcher(fx[0],effSetBlockSize,0,2048,nullptr,0);++growths;
 for(int k=0;k<12;++k){if(k==3)for(auto* e:fx)e->setParameter(e,4,1.f/3.f);if(k==6)for(auto* e:fx)e->setParameter(e,4,1.f);
 for(int n=0;n<block;++n)x[n]=k<4?0.f:float(.6*std::sin((k*block+n)*.131));
 for(int j=0;j<2;++j)fx[j]->processReplacing(fx[j],in,out[j],block);
 for(int n=0;n<block;++n){words+=2;unequal+=std::memcmp(l[0]+n,l[1]+n,4)!=0;unequal+=std::memcmp(r[0]+n,r[1]+n,4)!=0;nonfinite+=!std::isfinite(l[0][n]);nonfinite+=!std::isfinite(r[0][n]);}}
 for(auto* e:fx)e->dispatcher(e,effClose,0,0,nullptr,0);++cases;}
 std::cout<<"{\"cases\":"<<cases<<",\"confirmed_fades\":"<<fades<<",\"sdk_capacity_growths\":"<<growths<<",\"compared_float_words\":"<<words<<",\"unequal_words\":"<<unequal<<",\"nonfinite_words\":"<<nonfinite<<"}\n";return unequal||nonfinite||fades!=cases;}
