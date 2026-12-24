from pathlib import Path
import shutil,difflib
r=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc'); out=r/'experiments/adaptive-ceiling-swarm/agents/052'; p=Path('/private/tmp/fatstack-swarm-052')
shutil.copytree(r/'mpc-skin/plugins/Fatstack/src',p/'src',dirs_exist_ok=True)
s=(p/'src/Fatstack.cpp').read_text(); t=s
# Convert graph-owning compile-time branches to runtime dispatch; allocate both outside process.
start=t.index('    void publicRateNotify(double rate) {',t.index('bool lifecyclePrepared'))
end=t.index('    bool formatValue(',start)
region=t[start:end]
import re
region=re.sub(r'#ifdef FATSTACK_LIMITER_ISLAND\n(.*?)#else\n(.*?)#endif',lambda m:'if(adaptiveGraph) {\n'+m[1]+'} else {\n'+m[2]+'}\n',region,flags=re.S)
# Always prepare/reset both graphs; inactive graph never runs audio.
region=region.replace('if(adaptiveGraph) {\n        commonCore.prepare','{\n        commonCore.prepare').replace('island.prepare(capacity,sampleRate);\n} else {','island.prepare(capacity,sampleRate);\n}\n{')
region=region.replace('    void reset() override {','    void reset() override {\n        adaptiveGraph=pendingAdaptive;')
# rate/capacity update both, necessary after subsequent state graph changes.
region=region.replace('island.rateChanged(sampleRate);\n} else {','island.rateChanged(sampleRate);\n}\n{').replace('island.reserve(requested);\n} else {','island.reserve(requested);\n}\n{')
t=t[:start]+region+t[end:]
t=t.replace('#else\n    std::array<Engine, 4> engines;\n#endif','#endif\n    std::array<Engine, 4> engines;')
needle='    bool lifecyclePrepared() const'
methods='''    bool adaptiveGraph=true, pendingAdaptive=true;
    void saveExtraState(std::vector<uint8_t>& out) override {
        out={'F','S','A','C',1,uint8_t(pendingAdaptive)};
    }
    void loadExtraState(const uint8_t* data,size_t size) override {
        if(size==6 && std::memcmp(data,"FSAC",4)==0 && data[4]==1 && data[5]<=1)
            pendingAdaptive=data[5]!=0;
    }
    // Validate complete framing before SDK mutates parameters. SDK does not call
    // loadExtraState for absent/empty extra bytes, so absence is staged here.
    bool stageChunk(const void* raw,VstIntPtr length) {
        if(!raw || length<12)return false;
        const auto* d=static_cast<const uint8_t*>(raw);size_t n=size_t(length),p=4;
        if(std::memcmp(d,"MPCP",4))return false;
        auto u32=[&](uint32_t& v){if(n-p<4)return false;v=0;for(int i=0;i<4;++i)v|=uint32_t(d[p++])<<(8*i);return true;};
        uint32_t v=0,c=0;if(!u32(v)||v<1||v>2||!u32(c))return false;
        for(uint32_t i=0;i<c;++i){if(p>=n)return false;size_t len=d[p++];size_t bytes=len+(v==2?8:4);if(bytes>n-p)return false;p+=bytes;}
        uint32_t extra=0;if(!u32(extra)||extra!=n-p)return false;
        bool next=false;
        if(extra){if(extra!=6||std::memcmp(d+p,"FSAC",4)||d[p+4]!=1||d[p+5]>1)return false;next=d[p+5]!=0;}
        pendingAdaptive=next;return true;
    }
'''
t=t.replace(needle,methods+needle)
t=t.replace('    const bool validProgram =','    if(skin && opcode==effSetChunk && !skin->stageChunk(data,value))return 0;\n    const bool validProgram =')
(p/'src/Fatstack.cpp').write_text(t)
(out/'dual-graph.patch').write_text(''.join(difflib.unified_diff(s.splitlines(True),t.splitlines(True),fromfile='a/mpc-skin/plugins/Fatstack/src/Fatstack.cpp',tofile='b/mpc-skin/plugins/Fatstack/src/Fatstack.cpp')))
# Stage worker003 ceiling implementation without editing its files.
x=(r/'experiments/adaptive-ceiling-swarm/agents/003/ceiling.patch').read_text();(p/'ceiling.patch').write_text(x)
import subprocess
subprocess.run(['patch',str(p/'src/LimiterIsland.h'),str(p/'ceiling.patch')],check=True,capture_output=True)
