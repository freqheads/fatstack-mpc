#include "/private/tmp/fatstack-r4-070/src/Fatstack.cpp"
#include <iostream>
#include <fstream>
struct FX {AEffect* e;FatstackSkin* s;FX(){e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;s=static_cast<FatstackSkin*>(mpc::detail::self(e));}~FX(){e->dispatcher(e,effClose,0,0,nullptr,0);}};
using Bytes=std::vector<uint8_t>;
uint32_t u32(const Bytes&b,size_t p){uint32_t v=0;for(int i=0;i<4;++i)v|=uint32_t(b.at(p+i))<<(8*i);return v;}
void put32(Bytes&b,uint32_t v){for(int i=0;i<4;++i)b.push_back(uint8_t(v>>(8*i)));}
struct Entry{std::string id;float plain,norm;};
Bytes encode(const Bytes& original,const std::vector<Entry>&entries,const Bytes&tail){Bytes b(original.begin(),original.begin()+8);put32(b,entries.size());for(auto&e:entries){b.push_back(e.id.size());b.insert(b.end(),e.id.begin(),e.id.end());for(float f:{e.plain,e.norm}){uint32_t v;std::memcpy(&v,&f,4);put32(b,v);}}b.insert(b.end(),tail.begin(),tail.end());return b;}
int main(){FX donor;auto original=donor.s->internalSaveState();if(u32(original,4)!=2||donor.s->numParams()!=17)return 2;std::vector<Entry> base;size_t p=12;for(unsigned i=0;i<u32(original,8);++i){unsigned n=original.at(p++);std::string id((char*)original.data()+p,n);p+=n;float a,z;std::memcpy(&a,original.data()+p,4);std::memcpy(&z,original.data()+p+4,4);p+=8;base.push_back({id,a,z});}Bytes tail(original.begin()+p,original.end());auto spec=donor.s->param(0);auto out=[&](float f){return Entry{spec.id,f,spec.toNormalised(f)};};unsigned failures=0,cases=0;
for(int ci=0;ci<7;++ci){auto entries=base;entries[0]=out(-7.f);float want=-7.f;const char*name="valid_control";bool knownUnique=true;
if(ci==1){name="duplicate_minus7_then_minus5";entries.push_back(out(-5.f));want=-5;knownUnique=false;}
if(ci==2){name="duplicate_minus5_then_minus7";entries[0]=out(-5.f);entries.push_back(out(-7.f));knownUnique=false;}
if(ci==3){name="unknown_replaces_output";entries[0].id="unknown_output";want=-3;knownUnique=false;}
if(ci==4){name="unknown_appended";auto e=out(-5.f);e.id="unknown_output";entries.push_back(e);knownUnique=false;}
if(ci==5){name="unknown_prepended";auto e=out(-5.f);e.id="unknown_output";entries.insert(entries.begin(),e);knownUnique=false;}
if(ci==6){name="unknown_between_duplicates";auto e=out(-11.f);e.id="unknown_output";entries.push_back(e);entries.push_back(out(-5.f));want=-5;knownUnique=false;}
auto b=encode(original,entries,tail);std::string path="/private/tmp/fatstack-r4-070/"+std::string(name)+".bin";std::ofstream file(path,std::ios::binary);file.write((char*)b.data(),b.size());file.close();
for(int index:{0,1}){FX x;x.s->set(0,-3.f);bool framing=x.s->stageChunk(b.data(),b.size());bool ok=x.e->dispatcher(x.e,effSetChunk,index,b.size(),b.data(),0)!=0;float got=x.s->get(0);bool pass=framing&&ok&&got==want;failures+=!pass;++cases;std::cout<<"{\"case\":\""<<name<<"\",\"chunk_index\":"<<index<<",\"bytes\":"<<b.size()<<",\"input_path\":\""<<path<<"\",\"known_unique_ids\":"<<knownUnique<<",\"framing_success\":"<<framing<<",\"restore_success\":"<<ok<<",\"output_readback\":"<<got<<",\"expected_output\":"<<want<<",\"pass\":"<<pass<<"}\n";}
// Each proper prefix is sent only to the wrapped dispatcher: no audio, raw loader or stage side effects.
unsigned rejected=0,unchanged=0;for(size_t n=0;n<b.size();++n){FX x;x.s->set(0,-3.f);bool ok=x.e->dispatcher(x.e,effSetChunk,0,n,b.data(),0)!=0;rejected+=!ok;unchanged+=x.s->get(0)==-3.f;}
bool pass=rejected==b.size()&&unchanged==b.size();failures+=!pass;std::cout<<"{\"case\":\""<<name<<"_truncations\",\"prefixes\":"<<b.size()<<",\"rejected\":"<<rejected<<",\"output_unchanged\":"<<unchanged<<",\"pass\":"<<pass<<"}\n";
}return failures?1:cases==14?0:3;}
