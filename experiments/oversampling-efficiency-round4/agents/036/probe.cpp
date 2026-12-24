#include <dsp_lab/runtime_linear_crossfade_clock.hpp>
#include <dsp_lab/runtime_delay.hpp>
#include <array>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <limits>
using dsp_lab::runtime::LinearCrossfadeClock;
static std::uint32_t bits(float x){std::uint32_t v;std::memcpy(&v,&x,4);return v;}
static float word(std::uint32_t x){float f;std::memcpy(&f,&x,4);return f;}
static float source(int frame,int channel,int route){
 std::uint32_t h=(std::uint32_t(frame)+19u)*1664525u+(channel+route*3)*1013904223u;
 if(frame%137==0)return word(0x80000000u);
 if(frame%211==0)return word(0x00000001u);
 if(frame%499==0)return word(channel?0x7fc01234u:0x7f800000u);
 return float(int(h%200003)-100001)*float(route+1)*0.000013f;
}
struct Original {int remaining=0;void begin(){if(!remaining)remaining=512;}void reset(){remaining=0;}
 float mix(float previous,float current)const {const double fade=remaining?1-double(remaining)/512:1;return remaining?float(previous*(1-fade)+current*fade):current;}
 void next(){if(remaining)--remaining;}
};
int main(){
 std::uint64_t checks=0,words=0,mismatches=0,transfers=0,rejections=0,firstFrames=0,lastFrames=0,idleFrames=0,nonfiniteWords=0;
 std::uint64_t negativePre=0,negativeChannel=0,negativeFirst=0,hash=1469598103934665603ull;
 const int blocks[]={1,37,128,511};
 for(int block:blocks){
  Original ref;LinearCrossfadeClock clock,transport;
  std::array<std::array<std::array<float,32>,2>,2> rings{};
  std::array<std::array<std::array<float,32>,2>,2> negatives{};
  for(int pos=0;pos<20011;){
   int count=block<20011-pos?block:20011-pos;
   for(int n=0;n<count;++n){int t=pos+n;
    const bool reset=t==0||t==711||t==8191||t==15000;
    const bool interrupt=t==4095||t==12287;
    if(reset||interrupt){ref.reset();clock.reset();if(reset){rings={};negatives={};}}
    if(t%613==17||t==21||t==530||t==8192||t==15512){ref.begin();clock.begin();}
    if(t%97==0){auto state=clock.state();bool ok=transport.restore(state);++checks;if(!ok)++mismatches;clock=transport;++transfers;}
    if(t%311==0){auto saved=clock.state();bool a=clock.restore({511,saved.remaining});bool b=clock.restore({512,513});checks+=3;if(!a&&!b&&clock.state().remaining==saved.remaining)rejections+=2;else++mismatches;}
    ++checks;if(clock.remaining()!=unsigned(ref.remaining))++mismatches;
    if(ref.remaining==512)++firstFrames;else if(ref.remaining==1)++lastFrames;else if(ref.remaining==0)++idleFrames;
    // Actual caller-owned rings retain independent route/channel state.
    float old[2],cur[2];
    for(int c=0;c<2;++c){old[c]=dsp_lab::runtime::exchangeDelay(rings[0][c],std::size_t(t&31),source(t,c,0));cur[c]=dsp_lab::runtime::exchangeDelay(rings[1][c],std::size_t(t&31),source(t,c,1));}
    auto wrongPre=clock;wrongPre.advanceFrame();auto wrongChannels=clock;
    for(int c=0;c<2;++c){float expected=ref.mix(old[c],cur[c]);float got=clock.mix(old[c],cur[c]);++words;++checks;
     auto b=bits(got);if(b!=bits(expected))++mismatches;hash=(hash^b)*1099511628211ull;
     if((b&0x7f800000u)==0x7f800000u)++nonfiniteWords;
     if(bits(wrongPre.mix(old[c],cur[c]))!=bits(expected))++negativePre;
     if(bits(wrongChannels.mix(old[c],cur[c]))!=bits(expected))++negativeChannel;
     wrongChannels.advanceFrame();
     float shortcut=clock.remaining()==512?old[c]:clock.mix(old[c],cur[c]);
     if(bits(shortcut)!=bits(expected))++negativeFirst;
    }
    ref.next();clock.advanceFrame();
   }
   pos+=count;
  }
 }
 // Explicit first endpoint has weight0 but must preserve original 0*Inf/NaN evaluation.
 {Original ref;LinearCrossfadeClock clock;ref.begin();clock.begin();float previous=word(0x80000000u),current=std::numeric_limits<float>::infinity();
  float got=clock.mix(previous,current);++checks;++words;if(bits(got)!=bits(ref.mix(previous,current)))++mismatches;if(bits(got)!=bits(previous))++negativeFirst;}
 char text[2048];std::snprintf(text,sizeof(text),"{\"checks\":%llu,\"words\":%llu,\"mismatches\":%llu,\"snapshot_transfers\":%llu,\"invalid_restore_rejections\":%llu,\"first_active_frames\":%llu,\"last_active_frames\":%llu,\"idle_frames\":%llu,\"nonfinite_words\":%llu,\"predecrement_negative\":%llu,\"perchannel_advance_negative\":%llu,\"first_endpoint_shortcut_negative\":%llu,\"output_word_fnv64\":\"%016llx\"}\n",checks,words,mismatches,transfers,rejections,firstFrames,lastFrames,idleFrames,nonfiniteWords,negativePre,negativeChannel,negativeFirst,hash);
 std::fputs(text,stdout);std::fputs(text,stderr);
 return mismatches||!negativePre||!negativeChannel||!negativeFirst||!lastFrames;
}
