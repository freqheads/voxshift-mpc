"""Source-read-aware derivative of the unchanged169-column transient observer.

Direct pre/post raw slot phases live in a separate31-double sidecar. No elapsed
time product, overwritten-history inference or shadow engine state is used.
"""

SLOT_FIELDS = ["clock", "global_input_phase", "current_index", "previous_index"]
for slot in range(2):
    SLOT_FIELDS += [f"slot{slot}_" + field for field in ("valid", "id", "source_hz", "phase", "capture_sample")]
CLOCK_FIELDS = ["frame", "phase_available", "selector"] + [prefix + "_" + field for prefix in ("pre", "post") for field in SLOT_FIELDS]


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("One unchanged observer site required: " + old[:100])
    return text.replace(old, new, 1)


def build(original):
    text = once(original, '#include "mpc_plugin.h"', '''#if !defined(VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK) || (VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK != 0 && VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK != 1)
#error Source_clock_observer_requires_explicit0_or1
#endif
#include "mpc_plugin.h"''')
    text = once(text, "#include <type_traits>\n", "#include <type_traits>\n#include <tuple>\n")
    old = "            const double coordinate=RealtimeEngine::wrapPhase(phase+offset)*g.tableSize;"
    new = '''#if VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK
            const double readPhase=target?phase:g.sourceReadPhase;
#else
            const double readPhase=phase;
#endif
            const double coordinate=RealtimeEngine::wrapPhase(readPhase+offset)*g.tableSize;'''
    text = once(text, old, new)
    text = once(text,
        "            const double periodic=e.voicedWeight_*e.channels_[c].modelGain*r.om[c],innovation=dry-predicted;",
        "            double periodic=e.voicedWeight_*e.channels_[c].modelGain*r.om[c],innovation=dry-predicted;\n"
        "            if(!std::isfinite(periodic+innovation)||std::abs(periodic+innovation)>64.){periodic=0.;innovation=dry;}\n"
        "            if(std::abs(e.pitch_)<1.e-5&&std::abs(e.formant_)<1.e-5){periodic=0.;innovation=dry;}")
    helper = r'''    static constexpr std::size_t ClockStateColumns=14;
    static constexpr std::size_t ClockColumns=31;
    static_assert(ClockColumns==3+2*ClockStateColumns,"Clock sidecar shape mismatch");
    using ClockState=std::array<double,ClockStateColumns>;
    static ClockState sourceClock(const RealtimeEngine& e)noexcept{
        ClockState row{};std::size_t at=0;const auto push=[&](double value){row[at++]=value;};
        push(double(e.clock_));push(e.inputPhase_);push(double(e.current_));push(double(e.previous_));
        for(const auto& g:e.generations_){
            push(double(g.valid));push(double(g.id));push(g.sourceHz);
#if VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK
            push(g.sourceReadPhase);
#else
            push(std::numeric_limits<double>::quiet_NaN());
#endif
            push(double(g.captureSample));
        }
        return row;
    }
    static bool sourceClock63(std::ostream& output,const RealtimeEngine& e,std::size_t frame,const ClockState& before){
        const auto after=sourceClock(e);std::array<double,ClockColumns> row{};std::size_t at=0;
        const auto push=[&](double value){row[at++]=value;};
        push(double(frame));push(double(VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK));push(double(VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK));
        for(double value:before)push(value);for(double value:after)push(value);
        if(at!=row.size())return false;
        output.write(reinterpret_cast<const char*>(row.data()),std::streamsize(sizeof(row)));return bool(output);
    }
'''
    text = once(text, "    static bool currentTables(", helper + "    static bool currentTables(")
    text = once(text, "constexpr std::size_t Columns=sizeof(TraceColumns)/sizeof(*TraceColumns);",
        'constexpr std::size_t Columns=sizeof(TraceColumns)/sizeof(*TraceColumns);\nstatic_assert(Columns==169,"Keep the original169 trace columns");')
    text = once(text,
        '        require(initial.mode==0&&initial.drive==0.&&initial.mix==1.&&!initial.link&&!initial.bypass,"Original Drive0 full-Mix natural control profile required");\n'
        '        require(initial.pitch==-12.&&initial.formant==-3.,"Original physical Deep House controls required");',
        '        require(initial.mode==0&&initial.drive==0.&&initial.mix==1.&&!initial.link&&!initial.bypass,"Source-clock diagnostic requires Transpose Drive0 Mix100 Linkoff Bypassoff");\n'
        '        require((initial.pitch==-12.&&initial.formant==-3.)||(initial.pitch==0.&&initial.formant==0.),"Use fixed shifted or identity controls");')
    text = once(text,
        'std::ofstream transient(tracePath+".transient57",std::ios::binary);',
        'std::ofstream clocks(tracePath+".source-clock63",std::ios::binary);require(bool(clocks),"Cannot open direct source-clock sidecar");std::ofstream transient(tracePath+".transient57",std::ios::binary);')
    text = once(text,
        "                const auto before=vox::RealtimeEngineTestAccess::before(*engine);",
        "                const auto before=vox::RealtimeEngineTestAccess::before(*engine);\n"
        "                const auto sourceClockBefore=vox::RealtimeEngineTestAccess::sourceClock(*engine);")
    text = once(text,
        '                require(vox::RealtimeEngineTestAccess::transient57(transient,*engine,frame),"Cannot write transient57 sidecar");',
        '                require(vox::RealtimeEngineTestAccess::transient57(transient,*engine,frame),"Cannot write transient57 sidecar");\n'
        '                require(vox::RealtimeEngineTestAccess::sourceClock63(clocks,*engine,frame,sourceClockBefore),"Cannot write direct source-clock sidecar");')
    text = once(text,
        '        transient.close();require(bool(transient),"Transient57 sidecar close failed");',
        '        clocks.close();require(bool(clocks),"Direct source-clock sidecar close failed");\n'
        '        transient.close();require(bool(transient),"Transient57 sidecar close failed");')
    text = once(text,
        r'<<",\"latency_samples\":0,\"timed\":false,\"trace_enabled\":"',
        r'<<",\"latency_samples\":0,\"timed\":false,\"generation_source_clock_enabled\":"<<VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK<<",\"source_clock_sidecar_columns\":31,\"trace_enabled\":"')
    if len(SLOT_FIELDS) != 14 or len(CLOCK_FIELDS) != 31:
        raise ValueError("Fixed direct source-clock shape required")
    return text
