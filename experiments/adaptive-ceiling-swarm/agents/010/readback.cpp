#define main unusedmain
#include "host.cpp"
#undef main
int main(int argc,char** argv){std::cout<<std::setprecision(17)<<'[';bool first=true;for(float gain:{-36.f,0.f,12.f,36.f}){FatstackRun r(argv[1],48000,128,90,95,gain,3,false);if(!first)std::cout<<',';first=false;std::cout<<"{\"requested_gain_db\":"<<gain<<",\"normalized\":[";for(int p=0;p<7;++p){if(p)std::cout<<',';std::cout<<r.e->getParameter(r.e,p);}std::cout<<"],\"display\":[";for(int p=0;p<7;++p){char text[128]={};r.e->dispatcher(r.e,effGetParamDisplay,p,0,text,0);if(p)std::cout<<',';std::cout<<'\"'<<text<<'\"';}std::cout<<"]}";}std::cout<<"]\n";}
