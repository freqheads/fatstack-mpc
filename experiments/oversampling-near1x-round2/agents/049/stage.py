from pathlib import Path
import shutil
r=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc');o=Path('/private/tmp/fatstack-r2-049');o.mkdir(exist_ok=True);a=r/'experiments/oversampling-near1x-round2/agents/049';a.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-r2-048/src',o/'src',dirs_exist_ok=True);shutil.copytree('/private/tmp/fatstack-r2-048/dsp-lab',o/'dsp-lab',dirs_exist_ok=True)
shutil.copy('/private/tmp/fatstack-swarm-050/src/Fatstack.cpp',o/'src/Fatstack.cpp')
w=o/'src/Fatstack.cpp';v=w.read_text().replace('void copyIslandCounters(', 'bool routeWithinCeiling()const{return island.routeWithinCeiling();}\n    void copyIslandCounters(');w.write_text(v)
p=o/'src/LimiterIsland.h';s=p.read_text();s=s.replace('void begin(int selected){ceiling=requested=std::clamp(selected,0,3);writeOffset=0;}','''void begin(int selected){const int next=std::clamp(selected,0,3);if(next!=ceiling){ceiling=requested=next;safeFrames=0;warm(next);mode=previous=next;remaining=0;++switches;}writeOffset=0;}
    bool routeWithinCeiling()const{return (mode==0||((mode-1)%3+1)<=ceiling)&&(!remaining||previous==0||((previous-1)%3+1)<=ceiling);}
    int currentRoute()const{return mode;}''');p.write_text(s)
t=(r/'experiments/adaptive-ceiling-swarm/agents/050/test.cpp').read_text().replace('/private/tmp/fatstack-swarm-050/src/Fatstack.cpp',str(o/'src/Fatstack.cpp'))
t=t.replace('std::cerr<<"released_chunk_automation_words="', '''
 // Integrated adaptive routes, actual core processing, explicit ceiling drops.
 FatstackSkin adaptive;adaptive.prepare(48000,128);adaptive.set(1,30);adaptive.set(2,20);adaptive.set(3,-6);adaptive.set(5,0);
 uint64_t routeChecks=0;for(int ceiling:{3,2,1,3,0,2,1}){adaptive.set(4,float(ceiling));mpc::ProcessContext c;c.inputs=const_cast<const float**>(in);c.outputs=b;c.numInputs=c.numOutputs=2;c.numFrames=128;
 for(int block=0;block<110;++block){for(int n=0;n<128;++n){inL[n]=inR[n]=float(.001*std::sin((block*128+n)*.13));}adaptive.process(c);assert(adaptive.routeWithinCeiling());++routeChecks;}
 }
 uint64_t guard[9];for(auto&x:guard)x=0x123456789abcdef0ULL;adaptive.copyIslandCounters(guard+1);assert(guard[0]==0x123456789abcdef0ULL&&guard[8]==0x123456789abcdef0ULL);
 std::cerr<<"route_ceiling_checks="<<routeChecks<<" counter_guard=true\\n";
 std::cerr<<"released_chunk_automation_words="''')
(a/'test.cpp').write_text(t)
