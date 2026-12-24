// Verify this study adapter's parameter transport and declared wrapper contract.
#define main fatstackStudyEntry
#include "host.cpp"
#undef main
int main(int argc,char**argv){try{
 require(argc==2,"Expected released native plugin");int cases=0;
 for(int rate:{44100,48000,96000})for(int block:{37,128,511})for(int mode=0;mode<4;++mode){
  FatstackRun p(argv[1],rate,block,30,20,-6,mode,false);
  const std::array<float,7> values{{.666666667f,.30f,.20f,30.f/72,float(mode)/3,0,1}};
  // Output default is 0dB, represented by 24/36 in its normalized range.
  for(int i=0;i<7;++i)require(std::abs(p.e->getParameter(p.e,i)-values[i])<1e-6,"Control readback mismatch");
  require(p.e->initialDelay==32,"Latency mismatch");++cases;
 }
 std::cout<<"{\"control_schema_latency_cases\":"<<cases<<",\"status\":\"PASS\"}\n";
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
