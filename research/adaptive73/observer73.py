"""Mechanically add passive post-tick policy observations to probe71.

This generator never edits the tracker or the existing 227 field expressions.
Runtime equality against the uninstrumented ON probe is required separately.
"""
from pathlib import Path
from dsp_lab.provenance import sha256

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'research/adaptive71/probe71.cpp'
BASE_SHA = 'b9cb75d90d2a56ca46003ac2599403c5457e9a97e81e88955b02f194c81f545a'


def build():
    if sha256(BASE) != BASE_SHA:
        raise ValueError('Frozen tracker71 observer changed')
    source = BASE.read_text()
    original = source
    changes = [
        ('#include <vector>\n', '#include <vector>\n#include "policy73.hpp"\n'),
        ('require(argc==5,"RATE BLOCK TRACE_PATH CURVE_PATH required");',
         'require(argc==6,"RATE BLOCK TRACE_PATH CURVE_PATH POLICY_PATH required");'),
        ('        Row values;values.reserve(256);Names columns;columns.reserve(256);',
         '        policy73::Observer policy(argv[5]);\n        Row values;values.reserve(256);Names columns;columns.reserve(256);'),
        ('                        const std::array<std::uint64_t,3> header{frame,r.samplesSeen,r.fullRange.estimateSample};',
         '                        policy.publication(frame,rate,first,last,settings,r,curve,originalLag,originalCount);\n'
         '                        const std::array<std::uint64_t,3> header{frame,r.samplesSeen,r.fullRange.estimateSample};'),
        ('        trace.close();curves.close();require(bool(trace)&&bool(curves),"Observation write failed");',
         '        policy.close();trace.close();curves.close();require(bool(trace)&&bool(curves),"Observation write failed");'),
        ('        writeCounts(std::cout,finalCounts);std::cout<<"}\\n";return resetZero?0:2;',
         '        writeCounts(std::cout,finalCounts);std::cout<<",\\"policy73\\":";policy.metadata(std::cout);std::cout<<"}\\n";return resetZero?0:2;'),
    ]
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError('Expected one exact passive observer site: ' + old)
        source = source.replace(old, new, 1)
    if [line for line in source.splitlines() if line.startswith(('    F(', '    E(', '    Y(', '        C('))] != [
            line for line in original.splitlines() if line.startswith(('    F(', '    E(', '    Y(', '        C('))]:
        raise ValueError('Existing tracker observation expressions changed')
    return '// Generated passive observer by research/adaptive73/observer73.py.\n' + source


if __name__ == '__main__':
    destination = HERE / 'probe73.cpp'
    if destination.exists():
        raise ValueError('Fresh source required; preserve previous observer identity')
    destination.write_text(build())
    print(sha256(destination))
