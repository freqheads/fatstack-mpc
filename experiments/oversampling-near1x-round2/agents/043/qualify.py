"""Additional native observed curve and ramp evidence; no clocks."""
exec(compile((__import__('pathlib').Path(__file__).with_name('run.py')).read_text().split('test=shared/')[0],str(__file__),'exec'))
test=shared/'tests/cpp/grid.cpp'
test.write_text(r'''#include <dsp_lab/runtime_softclip_block.hpp>
#include <cstdio>
#include <cassert>
#include <cstring>
int main(){float maxe=0;unsigned neq=0,checks=0;float x[1000],r[1000],ideal[1000];for(float k:{0.f,.1f,.7f,.9f,.999f})for(int j=0;j<2000;++j){for(int i=0;i<1000;++i){x[i]=4.f*float(j*1000+i)/1999999.f-2.f;r[i]=dsp_lab::runtime::softClipWithTanh(x[i],k,dsp_lab::runtime::tanhReducedFloat);ideal[i]=dsp_lab::runtime::softClip(x[i],k);}dsp_lab::runtime::softClipReducedBlock(x,1000,k);for(int i=0;i<1000;++i){neq+=std::memcmp(x+i,r+i,4)!=0;maxe=std::max(maxe,std::abs(x[i]-ideal[i]));++checks;}}printf("%u %u %.12g\n",checks,neq,maxe);assert(neq==0);}
''')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc.parent),'-I/private/tmp/fatstack-r2-composed/dsp-lab/src/dsp_lab/include','-I/private/tmp/fatstack-1.3-release-venv/lib/python3.13/site-packages/dsp_lab/include',str(test),'-o',str(OUT/'grid')]
subprocess.run(cmd,check=True,capture_output=True);grid=subprocess.check_output([str(OUT/'grid')],text=True).split()
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for workload in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=recipe.workload(workload,48000)
 y,t=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'auto.dylib'),x,48000,37,controls,'8x',True)
 r,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=BASE/'auto.dylib'),x,48000,37,controls,'8x',True)
 rows.append({'workload':workload,'metrics':study.score(r,y,48000),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'trace':t})
p=HERE/'result.json';result=json.loads(p.read_text());result['sampled_curve']={'samples':int(grid[0]),'unequal_to_scalar037':int(grid[1]),'max_error_vs_original_softclip':float(grid[2]),'scope':'fiveknees uniformsigned[-2,2], nativeobservednotformalbound'};result['dynamic_cases']=rows;result['scalar_results']['dynamic_screens']=sum(r['metrics']['screen_pass'] for r in rows);result['commands'].append(cmd);result['hashes']['grid_binary']=sha256(OUT/'grid');result['hashes']['qualify_recipe']=sha256(Path(__file__))
(HERE/'dsp-lab.patch').write_text(''.join(''.join(difflib.unified_diff([],f.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(f.relative_to(shared)))) for f in [*inc.glob('*.hpp'),shared/'docs/api/runtime_softclip_block.md',*test.parent.glob('*.cpp')]))
write_json(p,result);print(result['sampled_curve'],'dynamic',result['scalar_results']['dynamic_screens'])
