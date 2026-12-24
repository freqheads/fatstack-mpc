from pathlib import Path
import importlib.util,json,sys,hashlib
import numpy as np
from scipy.signal import freqz
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent; T=Path('/private/tmp/fatstack-r3-020'); api=T/'dsp-lab/src/dsp_lab/fir_feasibility.py'
spec=importlib.util.spec_from_file_location('private_fir',api);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
plan={'pass_hz':20000,'stop_hz':'fs-20000','individual_pass_db':.005,'individual_stop_db':-75,'paired_pass_db':.01,'delay_allocations_base_frames':[[12,20],[16,16],[20,12]],'rates':[44100,48000],'factors':[2,4,8],'LP_grid_per_band':769,'validation_grid_per_band':16385,'filter_family':'odd real symmetric FIR, unity DC; Float64 LP then Float32 coefficient quantization','chronology':'frozen before numeric outputs; every pair sums to 32 base frames'}
write_json(A/'plan.json',plan)
dp=1-10**(-.005/20);ds=10**(-75/20); rows=[];bank={};fails=[]
for fs in plan['rates']:
 for F in plan['factors']:
  for delay in [12,16,20]:
   h,r=mod.design(delay*F,fs*F,20000,fs-20000,dp,ds)
   row={'rate':fs,'factor':F,'delay_base_frames':delay,'tap_count':2*delay*F+1,'solver_status':int(r.status),'solver_message':r.message}
   if h is not None:
    bank[fs,F,delay]=h
    f=np.r_[np.linspace(0,20000,16385),np.linspace(fs-20000,fs*F/2,16385),[24000,fs/2]]
    _,H=freqz(h.astype(float),worN=2*np.pi*f/(fs*F));amp=abs(H);pb=20*np.log10(amp[:16385]);sb=20*np.log10(np.maximum(amp[16385:32770],1e-300))
    row.update(normalized_grid_minimax=float(r.fun),individual_pass_max_abs_db=float(abs(pb).max()),stop_max_db=float(sb.max()),gain_24k_db=float(20*np.log10(amp[-2])),gain_base_nyquist_db=float(20*np.log10(amp[-1])),tap_sha256=hashlib.sha256(h.tobytes()).hexdigest(),dc_error=float(h.sum(dtype=float)-1),l1=float(abs(h).sum()),constraints_pass=bool(abs(pb).max()<=.005 and sb.max()<=-75))
    np.save(T/f'h-{fs}-{F}-{delay}.npy',h)
    if not row['constraints_pass']:fails.append({'kind':'individual','rate':fs,'factor':F,'delay':delay,'pass_db':row['individual_pass_max_abs_db'],'stop_db':row['stop_max_db']})
   else:fails.append({'kind':'solver_failure','rate':fs,'factor':F,'delay':delay,'message':r.message})
   rows.append(row);print(json.dumps(row),flush=True)
pairs=[]
for fs in plan['rates']:
 for F in plan['factors']:
  for du,dd in plan['delay_allocations_base_frames']:
   if (fs,F,du) not in bank or (fs,F,dd) not in bank:continue
   f=np.unique(np.r_[np.linspace(0,fs/2,8193),[20000,24000]])
   H=np.zeros(len(f),complex)
   for k in range(F):
    w=2*np.pi*(f/fs+k)/F
    H+=freqz(bank[fs,F,du].astype(float),worN=w)[1]*freqz(bank[fs,F,dd].astype(float),worN=w)[1]
   db=20*np.log10(np.maximum(abs(H),1e-300));mask=f<=20000
   p={'rate':fs,'factor':F,'up_delay':du,'down_delay':dd,'paired_pass_max_abs_db':float(abs(db[mask]).max()),'paired_phase_after_declared32_max_rad':float(abs(np.angle(H[mask]*np.exp(2j*np.pi*f[mask]/fs*32))).max()),'gain_20k_db':float(db[np.where(f==20000)[0][0]]),'gain_base_nyquist_db':float(np.interp(fs/2,f,db)),'paired_flatness_pass':bool(abs(db[mask]).max()<=.01),'old_24k_flat_fullband_not_claimed':True}
   pairs.append(p)
   if not p['paired_flatness_pass']:fails.append({'kind':'paired_flatness',**p})
result={'worker_id':'020','question':'32-frame FIR feasibility with physical 20 kHz pass / fs−20k alias guard','kind':'finite_grid_linear_program_frontier','status':'complete','method':plan,'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'source':sha256(A/'run.py'),'private_generic_api':sha256(api),'plan':sha256(A/'plan.json'),'shared_provenance':sha256(Path(sys.modules[sha256.__module__].__file__))},'scalar_metrics':{'individual_designs':len(rows),'passing_individuals':sum(r.get('constraints_pass',False)for r in rows),'paired_designs':len(pairs),'passing_pair_flatness':sum(p['paired_flatness_pass']for p in pairs)},'individual_frontier':rows,'delay_allocations':pairs,'full_failures':fails,'conclusion':'See retained individual and paired frontiers. Passing paired linear response does not establish nonlinear alias rejection; individual interpolation and decimation constraints are separately mandatory.','limitations':['Finite sampled LP and denser validation are not continuous proofs. Solver failures are no general impossibility evidence.','Only odd symmetric unity-DC FIR family and 12/16/20 frame individual allocations tested; no arbitrary FIR/topology lower bound.','Float32 taps evaluated with Float64 frequency arithmetic; no actual Float32 processing, nonlinear engine, startup/tails, CPU, hearing or hardware claim.','A 20 kHz passband at 44.1 kHz leaves only 4.1 kHz transition; fullband/Nyquist and old 24 kHz objectives are retained diagnostics, not silently waived.','Linear multirate transfer includes all folded images; upstream compressor and new nonlinear generation are not assessed.'],'artifacts':{'runnable':str(A/'run.py'),'coefficients':str(T),'private_shared_api':str(api)}}
write_json(A/'result.json',result)

# Retained provenance and explicit historical-domain diagnostics.
import scipy
result['hashes'].update({'scipy_version':scipy.__version__,'numpy_version':np.__version__,'input':sha256(A/'plan.json'),'private_patch':sha256(A/'private-dsp-lab.patch'),'worker_contract':sha256(A.parent.parent/'WORKER.md'),'resources':sha256(A.parent.parent/'resources.json'),'prior077_result':sha256(A.parent/'077/result.json')})
result['binary_hashes']={'none':'Offline Python/SciPy design only; no runtime DSP binary built or executed.'}
for row in result['individual_frontier']:
 if 'gain_24k_db' in row:row['old_24k_stop75_pass']=row['gain_24k_db']<=-75
result['scalar_metrics']['old24k_stop_failures']=sum(not row.get('old_24k_stop75_pass',False) for row in rows)
result['conclusion']='48 kHz: all nine tested paired allocations satisfy individual and paired physical20k objectives. 44.1 kHz: all nine fail; balanced16+16 has about0.050–0.052 dB ripple and normalized individual sampled-LP optima about5x target. Since any32-frame allocation has one stage <=16frames, this is numerical evidence against the specified individual constraints within this symmetric FIR family, not a continuous-frequency or general impossibility proof. Different design families or relaxed objectives remain open. Old24k/fullband diagnostics are retained.'
result['hashes']['source']=sha256(A/'run.py')
write_json(A/'result.json',result)

result['hashes']['private_api_docs']=sha256(T/'dsp-lab/docs/FIR_FEASIBILITY.md')
result['artifacts']['shared_patch']=str(A/'private-dsp-lab.patch')
result['artifacts']['report']=str(A/'README.md')
for row in result['individual_frontier']:
 if not row['old_24k_stop75_pass']:result['full_failures'].append({'kind':'retained_legacy_24k_stop75','rate':row['rate'],'factor':row['factor'],'delay_base_frames':row['delay_base_frames'],'gain_24k_db':row['gain_24k_db']})
result['limitations'].append('All18 old24k stop75 diagnostics fail, including48k designs that pass the newly declared20/28k objective. These are intentional changed-band objectives; no fullband compatibility is established.')
result['hashes']['source']=sha256(A/'run.py')
write_json(A/'result.json',result)
