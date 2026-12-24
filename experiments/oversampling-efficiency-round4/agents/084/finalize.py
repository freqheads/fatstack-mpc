from pathlib import Path
import json,hashlib,subprocess,sys,difflib
stage=Path('/private/tmp/fatstack-r4-084');out=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc/experiments/oversampling-efficiency-round4/agents/084')
module='''"""Explicit finite directed-graph closure; caller owns state semantics."""
def reachable(edges, initial):
    """Return reachable hashable states. Missing adjacency means terminal.

    Inputs are finite adjacency mappings and an iterable of initial states.
    No mutation, I/O, clocks, DSP execution or numerical policy is introduced.
    Memory/time are O(V+E); malformed/unhashable inputs raise native errors.
    """
    seen=set(initial)
    pending=list(seen)
    while pending:
        for state in edges.get(pending.pop(), ()):
            if state not in seen:
                seen.add(state)
                pending.append(state)
    return seen
'''
p=stage/'dsp-lab/src/dsp_lab/state_graph_audit.py';p.write_text(module)
doc='''# Explicit state-graph audit (private worker 084 proposal)

`reachable(edges, initial) -> set` computes finite directed reachability for
caller-supplied hashable states. The caller must derive and validate the graph;
this API does not parse source, prove source correspondence, model guards, or
infer DSP routes. Missing adjacency is terminal. Inputs remain owned by callers
and are not mutated. It allocates sets/lists; no real-time use or latency claim.
No clocks, signal processing or arithmetic changes. Native TypeError propagates
for unhashable states. Example: `reachable({2: [2, 5], 5: [2, 5]}, [5]) == {2, 5}`.
A synthetic extra edge to 1 must make an exclusivity assertion fail.
'''
(stage/'dsp-lab/docs/STATE_GRAPH_AUDIT.md').write_text(doc)
patch=''
for name,body in [('src/dsp_lab/state_graph_audit.py',module),('docs/STATE_GRAPH_AUDIT.md',doc)]:
    patch+=''.join(difflib.unified_diff([],body.splitlines(keepends=True),fromfile='/dev/null',tofile='b/'+name))
(out/'dsp-lab-extension.patch').write_text(patch)
sys.path.insert(0,str(stage/'dsp-lab/src'))
from dsp_lab.state_graph_audit import reachable
source=(stage/'src/LimiterIsland.h').read_text()
anchors=['?ceiling+3:ceiling','mode=previous=ceiling;remaining=0','mode=requested;remaining=fadeFrames','mode=previous=requested=initial+3','ceiling=requested=next','mode=previous=requested=ceiling']
assert all(a in source for a in anchors)
graph={2:[2,5],5:[2,5]};closure=reachable(graph,[5]);assert closure=={2,5}
bad={2:[2,5],5:[2,5,1]};negative=reachable(bad,[5]);assert 1 in negative
rejected=False
try: assert negative <= {2,5}
except AssertionError: rejected=True
assert rejected
run=subprocess.run([str(stage/'probe')],text=True,capture_output=True,check=True);probe=json.loads(run.stdout)
(out/'route-witness.json').write_text(json.dumps(probe,indent=2)+'\n')
(out/'state-graph.json').write_text(json.dumps({'ceiling_enum':2,'fixed_ceiling_edges':graph,'initial_after_reset':5,'reachable':sorted(closure),'source_anchors':anchors,'native_route_alias':5,'FIR_4x_route':2,'FIR_2x_route':1,'negative_extra_edge':[5,1],'negative_reachable':sorted(negative),'negative_rejected':rejected,'note':'Guard-erased closure overapproximates paths. Source assignments with fixed valid ceiling remain in {2,5}; source-anchor checks are not a C++ parser.'},indent=2)+'\n')
cmd="clang++ -std=c++17 -O2 -ffp-contract=off -fno-fast-math -isystem /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1 -DFATSTACK_ISLAND_AUTO -I/private/tmp/fatstack-r4-084/dsp-lab/src/dsp_lab/include -I'/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP/Include' /private/tmp/fatstack-r4-084/probe.cpp /private/tmp/fatstack-r2-023/objects/arm_fir_init_f32.o /private/tmp/fatstack-r2-023/objects/arm_fir_f32.o /private/tmp/fatstack-r2-023/objects/arm_fir_decimate_init_f32.o /private/tmp/fatstack-r2-023/objects/arm_fir_decimate_f32.o -o /private/tmp/fatstack-r4-084/probe"
hashpaths=[stage/'probe',stage/'probe.cpp',stage/'src/LimiterIsland.h',p,*Path('/private/tmp/fatstack-r2-023/objects').glob('*.o')]
result={'worker':'084','status':'complete','finding':'At selected 4x the corrected controller reaches native route 5 and FIR4x route 2 only. Intermediate FIR2x route 1 is not selected by fixed-ceiling logic. Optimal multifactor selection is unsupported.','actual_probe':probe,'graph_reachable':sorted(closure),'negative_illegal_2x_edge_rejected':rejected,'commands':[cmd,str(stage/'probe'),'python3 /private/tmp/fatstack-r4-084/finalize.py'],'failures':[{'command':'initial compile without explicit C++ system include','exit':1,'message':'cmath file not found'},{'command':'initial run after failed compile','exit':127,'message':'probe absent'}],'limits':['Direct island-source probe, not whole-wrapper/device execution or new fidelity validation.','One callback size and rate; graph/source reasoning covers fixed valid ceiling control assignments, not arbitrary invalid reset arguments.','The built-in selectedFrames merges native route5 with FIR4x route2; counters[2]=13200 does not mean 13200 FIR4x frames.','Route histogram counts mode targets; during 512-frame downshift fades previous FIR4x can also execute.','No CPU clocks, quality, optimality, hardware or universal preservation claims.','Initial source and DSP Lab copied from corrected CMSIS temporary tree; retained patch is proposal, no shared tree modified.','Existing 8kHz Color, 44.1kHz startup, HF response failures remain unaffected.'],'hashes':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in hashpaths},'no_jobs_running':True}
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
(out/'README.md').write_text('''# Worker 084: selected 4× reachability

The corrected CMSIS controller has no intermediate 2× decision at a fixed
selected 4× ceiling. Source requests only `ceiling` or `ceiling+3`: route 2 is
FIR 4× and route 5 is the native alias. Reset, safety upshift, sample-rate change
and ordinary transition assignments preserve that set for valid fixed ceiling.

The actual compiled island probe processed 13,200 frames at 48 kHz using
one-frame callbacks: route 2 appeared 12,179 times, route 5 appeared 1,021 times,
route 1 (FIR 2×) never appeared, and ceiling violations were zero. A 512-frame
fade can execute the previous path as well as the reported target route.
Built-in counters report `[0,0,13200,0,2,64,1]`; native and FIR frames share bin 2,
so those counters alone cannot establish execution-factor occupancy.

`state-graph.json` retains source anchors and guard-erased closure. A synthetic
5→1 edge is detected and rejected by the exclusivity assertion. This illegal
edge means illegal to the established two-route controller graph, although 2×
is numerically below the 4× ceiling: ceiling-bound testing alone cannot detect it.
The reusable closure helper and explicit API contract live only in the private
DSP Lab copy; `dsp-lab-extension.patch` reproduces that optional extension.

See `result.json` for commands, hashes, compile failure/recovery and limitations;
`source-lock.json` and `PLAN.json` were written before execution. This does not
support an optimal multifactor selector, whole-plugin fidelity, CPU savings or
hardware claims. Production and shared sources are untouched. No jobs remain.
''')
