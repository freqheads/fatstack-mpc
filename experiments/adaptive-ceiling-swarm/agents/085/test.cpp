#include <cstdlib>
#include <new>
#include <cstdio>
#include <cassert>
#include <malloc/malloc.h>
struct Allocation {void* p;size_t n;};
static Allocation slots[16384];
static size_t liveBytes=0,peakBytes=0,allocCount=0;
void* operator new(size_t n){void* p=std::malloc(n?n:1);if(!p)throw std::bad_alloc();for(auto& s:slots)if(!s.p){s={p,n};liveBytes+=n;if(liveBytes>peakBytes)peakBytes=liveBytes;++allocCount;return p;}std::abort();}
void operator delete(void* p) noexcept {if(!p)return;for(auto& s:slots)if(s.p==p){liveBytes-=s.n;s={};break;}std::free(p);}
void* operator new[](size_t n){return ::operator new(n);}void operator delete[](void* p) noexcept{::operator delete(p);}
#include "/private/tmp/fatstack-swarm-085/src/Fatstack.cpp"
int main(){
 puts("[");bool comma=false;
 for(double rate:{8000.,48000.,192000.})for(int frames:{1,128,512,2048}){
 const auto baseline=liveBytes;peakBytes=liveBytes;const auto startCount=allocCount;
 auto* s=new FatstackSkin();const auto constructed=liveBytes-baseline;
 s->prepare(rate,frames);const auto prepared=liveBytes-baseline;const auto peak=peakBytes-baseline;
 size_t legacyScratch=0,taps=0,wet=0;for(const auto& e:s->engines){for(const auto& v:e.upsampled)legacyScratch+=v.capacity()*sizeof(float);taps+=e.taps.capacity()*sizeof(double);}for(auto* bank:{&s->wet,&s->oldWet})for(const auto& v:*bank)wet+=v.capacity()*sizeof(float);
 const auto islandPrepared=s->island.storageBytes();const auto preparedCapacity=s->capacity; const auto allocations=allocCount-startCount;const auto pre=liveBytes;const auto before=allocCount;s->prepare(rate,frames);assert(pre==liveBytes&&before==allocCount);
 const auto growthStart=allocCount; s->reserveBlock(4096);const auto grown=liveBytes-baseline;const auto growthAllocations=allocCount-growthStart;
 const auto growPre=allocCount;s->reserveBlock(128);assert(allocCount==growPre);const auto cap=s->capacity;
 printf("%s{\"rate\":%.0f,\"requested_frames\":%d,\"sizeof_wrapper\":%zu,\"constructed_live_requested_bytes\":%zu,\"prepared_live_requested_bytes\":%zu,\"prepare_peak_requested_bytes\":%zu,\"allocations_constructor_and_prepare\":%zu,\"legacy_upsampled_capacity_bytes\":%zu,\"legacy_taps_capacity_bytes\":%zu,\"wet_oldwet_capacity_bytes\":%zu,\"island_storageBytes\":%zu,\"bounded_history_bytes\":%zu,\"grown4096_live_requested_bytes\":%zu,\"growth_allocations\":%zu,\"capacity_after_smaller_reserve\":%d}",comma?",\n":"",rate,frames,sizeof(*s),constructed,prepared,peak,allocations,legacyScratch,taps,wet,islandPrepared,sizeof(s->island.history),grown,growthAllocations,cap);comma=true;
 delete s;assert(liveBytes==baseline);
 } puts("\n]");
}
