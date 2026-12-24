#include <dsp/filtering_functions.h>
#include <stdlib.h>
int main(int argc,char**argv){
 unsigned mode=argc>1?atoi(argv[1]):0;
 float coeff[24]={1};float in[64]={1};float out[64]={0};
 /* Contract requires taps+block-1 state words; allocate only one. */
 float* state=(float*)malloc(sizeof(float));
 arm_fir_instance_f32 f;arm_fir_decimate_instance_f32 d;
 if(mode==0)arm_fir_init_f32(&f,17,coeff,state,64);
 if(mode==1)arm_fir_decimate_init_f32(&d,16,4,coeff,state,64);
 if(mode==2){f.numTaps=17;f.pCoeffs=coeff;f.pState=state;arm_fir_f32(&f,in,out,64);}
 if(mode==3){d.numTaps=16;d.M=4;d.pCoeffs=coeff;d.pState=state;arm_fir_decimate_f32(&d,in,out,64);}
 free(state);return out[0]==123;
}
