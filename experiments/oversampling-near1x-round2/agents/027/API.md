# Unequal support topology adapter

This Fatstack-specific coefficient/topology experiment reuses pinned DSP Lab FirF64, PolyphaseFirF64 and actual Float softClip without adding a reusable mechanism. No new shared API or parallel generic FIR copy is introduced. The private DSP Lab include snapshot and source hashes are retained locally.

`allocation(double*input,float*knees,double*output,int frames,int factor,int upSupport,int downSupport,double cutoff)` renders mono clipper-observer-domain input; disjoint buffers, positive frames/factor, even base supports, normalized cutoff. Setup allocation occurs inside this offline adapter; this is NOT a real-time callback adapter. All FIR reset states begin zero. Kernel grouping/contraction follows strict caller flags. Knee uses original phase interpolation delayed by upSupport/2. Total group delay=(upSupport+downSupport)/2=32 for16+48. Output casts to Float after decimation. No state/ceiling/SDK integration.
