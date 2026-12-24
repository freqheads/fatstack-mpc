#include "/private/tmp/fatstack-swarm-044/src/Fatstack.cpp"
#include <iostream>
int main(){
 int scalarCases=0, wrapperCases=0; long checked=0; double scalarMax=0,wrapperMax=0;int firstGain=-1,firstTrim=-1;
 for(int factor=1;factor<=3;++factor)for(int chunk:{1,7,37,64}){
 FatstackLimiterIsland base,changed;base.prepare(64,48000);changed.prepare(64,48000);base.reset(factor);changed.reset(factor);
 for(int start=0;start<1024;start+=chunk){int count=std::min(chunk,1024-start);double x[64],g[64],one[64];float knee[64],legacy[64],b[64],c[64];float*bo[]={b,b};float*co[]={c,c};
 for(int i=0;i<count;++i){x[i]=.05;knee[i]=.9;legacy[i]=.05;one[i]=1;g[i]=(start+i>=256)?2:1;}
 base.begin(factor);changed.begin(factor);base.capture(x,x,knee,legacy,legacy,one,true,false,count);changed.capture(x,x,knee,legacy,legacy,g,true,false,count);base.copy(bo,count);changed.copy(co,count);
 for(int i=0;i<count;++i){int n=start+i;float expected=float(double(b[i])*(n>=288?2:1));double e=std::abs(double(c[i])-expected);scalarMax=std::max(scalarMax,e);if(firstGain<0&&b[i]!=c[i])firstGain=n;++checked;}
 }++scalarCases;
 }
 for(int block:{1,37,128,511})for(int mode:{0,1,2,3}){
 auto make=[&](){auto*e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;e->dispatcher(e,effSetSampleRate,0,0,nullptr,48000);e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);e->setParameter(e,4,float(mode)/3);auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));s->prepare(48000,block);s->reset();return e;};auto*a=make();auto*b=make();
 float x[511],al[511],ar[511],bl[511],br[511];float*in[]={x,x};float*ao[]={al,ar};float*bo[]={bl,br};double level=1;double smooth=1-std::exp(-1/(.02*48000));int event=((2048+block-1)/block)*block;int localFirst=-1;
 for(int start=0;start<8192;start+=block){if(start==event)b->setParameter(b,0,1);std::fill(x,x+block,.001f);a->processReplacing(a,in,ao,block);b->processReplacing(b,in,bo,block);
 for(int i=0;i<block;++i){int n=start+i;if(n>=event)level+=smooth*(std::pow(10.,12./20)-level);double expected=double(al[i])*level;wrapperMax=std::max(wrapperMax,std::abs(double(bl[i])-expected));if(localFirst<0&&al[i]!=bl[i])localFirst=n-event;}}
 if(firstTrim<0)firstTrim=localFirst;if(localFirst!=0)return 2; a->dispatcher(a,effClose,0,0,nullptr,0);b->dispatcher(b,effClose,0,0,nullptr,0);++wrapperCases;
 }
 std::cout<<"{\"scalar_cases\":"<<scalarCases<<",\"scalar_words\":"<<checked<<",\"postgain_max_abs_error\":"<<scalarMax<<",\"gain_step_frame\":256,\"first_postgain_output_change\":"<<firstGain<<",\"wrapper_cases\":"<<wrapperCases<<",\"first_output_trim_change_relative_to_event\":"<<firstTrim<<",\"output_trim_model_max_abs_error\":"<<wrapperMax<<"}\n";
 return scalarMax!=0||firstGain!=288||wrapperMax>1e-8;
}
