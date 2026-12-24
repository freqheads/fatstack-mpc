#define main inherited_study_main
#include "../../../adaptive-oversampling/host.cpp"
#undef main
int main(int argc,char**argv){try{
 require(argc==10,"library rate block fat color gain factor mix frames");
 int rate=std::stoi(argv[2]),block=std::stoi(argv[3]),n=std::stoi(argv[9]);
 FatstackRun run(argv[1],rate,block,std::stof(argv[4]),std::stof(argv[5]),std::stof(argv[6]),std::stoi(argv[7]),false);
 run.e->setParameter(run.e,6,std::stof(argv[8]));
 std::vector<float>x(n*2),y(n*2);std::cin.read((char*)x.data(),x.size()*4);require(std::cin.gcount()==x.size()*4,"short input");
 for(int i=0;i<n;){int k=std::min(block,n-i);run.process(x,i,k,y.data()+2*i);i+=k;}
 for(float v:y)require(std::isfinite(v),"nonfinite output");
 std::cout.write((char*)y.data(),y.size()*4);
 }catch(const std::exception&e){std::cerr<<e.what();return 1;}}
