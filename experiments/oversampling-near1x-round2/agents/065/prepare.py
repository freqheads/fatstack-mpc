from pathlib import Path
import shutil,difflib
R=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc');H=R/'experiments/oversampling-near1x-round2/agents/065';O=Path('/private/tmp/fatstack-r2-065');D=O/'dsp-lab/src/dsp_lab/include/dsp_lab';D.mkdir(parents=True,exist_ok=True)
patch=''
for f,base in [('runtime_cmsis_fir_f32.hpp',Path('/private/tmp/fatstack-r2-023/dsp-lab/src/dsp_lab/include/dsp_lab')),('runtime_fir_f32.hpp',Path('/private/tmp/fatstack-r2-composed/dsp-lab/src/dsp_lab/include/dsp_lab'))]:
 old=(base/f).read_text()
 if 'cmsis' in f:
  method='''    bool primeHistory(const float* input,std::size_t count) noexcept {
        if(reversed_.empty() || (count && !input))return false;
        const std::size_t history=(stride_==1?fir_.numTaps:decimator_.numTaps)-1;
        const std::size_t keep=std::min(history,count);
        reset(); if(keep)std::copy_n(input+count-keep,keep,state_.data()+history-keep);
        return true;
    }
'''
  new=old.replace('    void reset() noexcept',method+'    void reset() noexcept')
 else:
  needle='    void reset() noexcept {for(auto& phase:phases_)'
  method='''    bool primeHistory(const float* input,std::size_t count) noexcept {
        if(phases_.empty() || (count && !input))return false;
        for(auto& phase:phases_)if(!phase.primeHistory(input,count))return false;
        return true;
    }
'''
  new=old.replace(needle,method+needle)
 (D/f).write_text(new);patch+=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/'+f,tofile='b/src/dsp_lab/include/dsp_lab/'+f))
doc=(H/'API.md').read_text();patch+=''.join(difflib.unified_diff([],doc.splitlines(True),fromfile='/dev/null',tofile='b/docs/api/runtime_fir_prime_history.md'))
(H/'dsp-lab.patch').write_text(patch)
# Adapt existing full-wrapper experiment, keep the exact same panels.
s=(R/'experiments/oversampling-near1x-round2/agents/064/run.py').read_text().replace('fatstack-r2-064','fatstack-r2-065').replace("worker_id='064'","worker_id='065'")
a=s.index(' p=dest/');b=s.index(' cmd=[',a)
replacement=''' p=dest/'src/LimiterIsland.h';old=p.read_text()
 new=old.replace('previous=mode;mode=requested;remaining=fadeFrames;','previous=mode;mode=requested;remaining=0;')
 start=new.index('        void render(')
 end=new.index('    };',start)
 render=new[start:end]
 prime=render.replace('void render(', 'void prime(')
 prime=prime.replace('if(linearOnly){fused[c].process(in.data(),output[c].data(),std::size_t(count));continue;}', 'if(linearOnly){fused[c].primeHistory(in.data(),std::size_t(count));continue;}')
 prime=prime.replace('up[c].process(in.data(),hi.data(),std::size_t(count));', 'const int skip=std::max(0,count-32); up[c].primeHistory(in.data(),std::size_t(skip)); up[c].process(in.data()+skip,hi.data(),std::size_t(count-skip)); start+=skip; count-=skip;')
 prime=prime.replace('down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));', 'down[c].primeHistory(hi.data(),std::size_t(count*factor)); start-=skip; count+=skip;')
 new=new[:start]+prime+new[start:]
 new=new.replace('path.render(history,first,int(cursor-first))','path.prime(history,first,int(cursor-first))')
 p.write_text(new);(HERE/(name+'.patch')).write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
'''
s=s[:a]+replacement+s[b:]
s=s.replace('commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)','cmd.insert(1,"-I/private/tmp/fatstack-r2-065/dsp-lab/src/dsp_lab/include");commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)',1)
s=s.replace("libs[name]=(base/'auto.dylib',dest/'auto.dylib')","libs[name]=(Path('/private/tmp/fatstack-r2-064')/name/'auto.dylib',dest/'auto.dylib')")
# Report rewritten after results; inherited descriptions removed there.
(H/'run.py').write_text(s)
