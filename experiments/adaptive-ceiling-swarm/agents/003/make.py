from pathlib import Path
import shutil,difflib
r=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc'); p=Path('/private/tmp/fatstack-swarm-003')
for name in ('DynamicsMath.h','FastApproxMath.h'):shutil.copy(r/'mpc-skin/plugins/Fatstack/src'/name,p/name)
s=(r/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h').read_text(); t=s.replace('int mode=0,previous=0,requested=0,remaining=0,writeOffset=0;','int mode=0,previous=0,requested=0,remaining=0,writeOffset=0,ceiling=0;')
t=t.replace('if(requested==0){safeFrames=0;return;}','if(ceiling==0){safeFrames=0;requested=0;return;}')
t=t.replace('requested=linear&&safeFrames>=std::uint64_t(sampleRate*.25)?1:3;','requested=linear&&safeFrames>=std::uint64_t(sampleRate*.25)?1:ceiling;')
t=t.replace('if(!linear&&(mode==1||mode==2)){','if(!linear&&mode<ceiling){').replace('remaining&&previous==3','remaining&&previous==ceiling').replace('warm(3);','warm(ceiling);').replace('mode=previous=3;remaining=0;','mode=previous=ceiling;remaining=0;')
t=t.replace('mode=previous=requested=initial;','mode=previous=requested=ceiling=std::clamp(initial,0,3);').replace('if(initial)mode=previous=3;','if(initial)mode=previous=ceiling;')
t=t.replace('void begin(int selected){requested=std::clamp(selected,0,3);writeOffset=0;}','''void begin(int selected){
        ceiling=std::clamp(selected,0,3);requested=ceiling;writeOffset=0;
        // A lower ceiling cannot retain an above-ceiling crossfade branch.
        // Hard handover is explicit: click/quality acceptance remains unproven.
        if(mode>ceiling || (remaining && previous>ceiling)) {
            warm(ceiling); mode=previous=ceiling; remaining=0; safeFrames=0; ++switches;
        }
    }
    int selectedMode()const{return mode;}
    int livePrevious()const{return remaining?previous:mode;}''')
(p/'LimiterIsland.h').write_text(t)
(p/'ceiling.patch').write_text(''.join(difflib.unified_diff(s.splitlines(True),t.splitlines(True),fromfile='a/mpc-skin/plugins/Fatstack/src/LimiterIsland.h',tofile='b/mpc-skin/plugins/Fatstack/src/LimiterIsland.h')))
