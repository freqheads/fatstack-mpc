#define main inherited_study_main
#include "../../../adaptive-oversampling/host.cpp"
#undef main
int main(int argc,char**argv){try{
 require(argc==9,"library rate block factor mix frames event eventframe");
 int rate=std::stoi(argv[2]),block=std::stoi(argv[3]),n=std::stoi(argv[6]),event=std::stoi(argv[7]),at=std::stoi(argv[8]);
 FatstackRun run(argv[1],rate,block,0,0,0,std::stoi(argv[4]),false);
 run.e->setParameter(run.e,6,std::stof(argv[5]));
 std::vector<float>x(n*2),y(n*2);std::cin.read((char*)x.data(),x.size()*4);require(std::cin.gcount()==x.size()*4,"short input");
 int checks=0;
 for(int i=0;i<n;){
  if(i==at&&event){
   if(event==1){run.e->dispatcher(run.e,effMainsChanged,0,0,nullptr,0);run.e->dispatcher(run.e,effMainsChanged,0,1,nullptr,0);}
   if(event==2){run.e->dispatcher(run.e,effSetProgram,0,0,nullptr,0);run.controls();run.e->setParameter(run.e,4,float(std::stoi(argv[4]))/3);run.e->setParameter(run.e,5,0);run.e->setParameter(run.e,6,std::stof(argv[5]));}
  }
  int k=std::min(block,n-i);if(i<at)k=std::min(k,at-i);
  run.process(x,i,k,y.data()+2*i);i+=k;require(run.e->initialDelay==32,"latency changed");++checks;
 }
 for(float v:y)require(std::isfinite(v),"nonfinite output");
 std::cerr<<"{\"reported_delay\":"<<run.e->initialDelay<<",\"callback_delay_checks\":"<<checks<<"}";
 std::cout.write((char*)y.data(),y.size()*4);
 }catch(const std::exception&e){std::cerr<<e.what();return 1;}}
