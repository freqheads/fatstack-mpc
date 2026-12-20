#!/usr/bin/env python3
"""Derive the next isolated candidate before independent reference validation."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/refinement-v5-2026-12-15/idle/candidate'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    selection=json.loads((ROOT/'measurements/refinement-v5-2026-12-15/idle-gate-regression/SELECTION.json').read_text())
    source=ROOT/selection['selected_source']
    assert sha(source)==selection['selected_source_sha256']
    path=OUT/'Fatstack-v025.cpp'
    if path.exists():raise FileExistsError(path)
    OUT.mkdir(parents=True,exist_ok=True)
    s=source.read_text()
    s=s.replace('#define IDLE_RESET 0\n','')
    s=s.replace('struct IdleGate {','''// Each stereo stage wakes on its input and sleeps only after one second
// with both input and output below the measured public -100 dB boundary.
// Detection and timeout updates follow chunks of at most 64 host frames.
struct IdleGate {
    // Exact fastapprox decibels(-100.f), measured independently at 48/96 kHz.
    static constexpr double threshold = 0x1.4f8bp-17;''')
    assert '>= 1e-5' in s
    s=s.replace('>= 1e-5', '> threshold')
    s=s.replace('                const bool wasAwake=idleGates[stage].awake;\n','')
    s=s.replace('                if(awake && !wasAwake && IDLE_RESET)\n                    for(auto& channel:filters)channel[stage].reset();\n','')
    old='''        const double result = get(index);
        return std::isfinite(result) ? result : double(param(index).def);'''
    new='''        const float normalized = getNormalised(index);
        const double result = param(index).toPlain(normalized);
        if (!std::isfinite(result)) return double(param(index).def);
        // Decode the exact nominal 0 dB anchor without a float FMA residue.
        // Adjacent automation values keep their ordinary continuous mapping.
        if (index == 0 && normalized == param(0).toNormalised(0.f)) return 0;
        return result;'''
    assert old in s
    s=s.replace(old,new)
    s=s.replace('info.version = 204','info.version = 205')
    s=s.replace('    std::array<IdleGate,6> idleGates{};',
        '    // HP1, HP2, Color, Input Gain, compressor/makeup, limiter.\n    std::array<IdleGate,6> idleGates{};')
    s=s.replace('                const double linear=hpAwake?',
        '                // Keep the active reference-F0 calibration; sleeping HP stages\n                // expose the separately measured makeup/limiter normalization.\n                const double linear=hpAwake?')
    path.write_text(s)
    record={'raw_version':'0.2.5','source':str(path.relative_to(ROOT)),'source_sha256':sha(path),
        'parent':selection,'corrections_before_unseen_reference_render':[
            'Strict > public fastapprox -100 dB threshold from independent float-neighbor identification.',
            'Exact nominal Output=0dB anchor; no broad near-zero tolerance or output fitting.',
            'Remove the unselected reset-on-wake branch; change version metadata to205.'],
        'validation_policy':'No new reference outputs at seed2026121525 have been rendered. Do not refit after validation.'}
    (OUT/'DERIVATION.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps({'source':record['source'],'sha256':record['source_sha256']},indent=2))


if __name__=='__main__':
    main()
