// Fatstack17-ID host-contract double; never used as an audio fidelity reference.
#include "mpc_vst2_abi.h"
#include <array>
struct FatstackControlDouble {
 AEffect effect{};std::array<float,17> parameters{};
 FatstackControlDouble(){
  effect.magic=kEffectMagic;effect.object=this;effect.numParams=17;effect.numPrograms=7;effect.numInputs=effect.numOutputs=2;effect.initialDelay=32;
  effect.flags=effFlagsCanReplacing;effect.dispatcher=dispatch;effect.setParameter=set;effect.getParameter=get;effect.processReplacing=process;
 }
 static FatstackControlDouble& self(AEffect* e){return *static_cast<FatstackControlDouble*>(e->object);}
 static VstIntPtr dispatch(AEffect*e,VstInt32 op,VstInt32,VstIntPtr,void*,float){if(op==effClose)delete &self(e);return 0;}
 static void set(AEffect*e,VstInt32 p,float v){if(p>=0&&p<17)self(e).parameters[p]=v;}
 static float get(AEffect*e,VstInt32 p){if(p<0||p>=17)return 0;
#ifdef FATSTACK_DOUBLE_WRONG_READBACK
  if(p==4)return .123f;
#endif
  return self(e).parameters[p];}
 static void process(AEffect*e,float**,float** out,VstInt32 n){auto&s=self(e);for(int i=0;i<n;++i){out[0][i]=s.parameters[2];out[1][i]=s.parameters[4];}}
};
extern "C" AEffect* VSTPluginMain(audioMasterCallback){return &(new FatstackControlDouble)->effect;}
