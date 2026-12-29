"""Read-only diagnostic derivative of the unchanged transient57 observer.

The original 169 columns stay in order. Predictor telemetry is a separate
five-double per-frame sidecar, never a new production engine observation.
"""

PREDICTION_FIELDS = [
    "frame", "original_predicted_l", "used_predicted_l",
    "original_predicted_r", "used_predicted_r",
]


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("One unchanged transient observer site required: " + old[:100])
    return text.replace(old, new, 1)


def build(original):
    original = once(original, '#include "mpc_plugin.h"', r'''#if !defined(VOXSHIFT_TEST_INNOVATION_PREDICTOR) || VOXSHIFT_TEST_INNOVATION_PREDICTOR < 0 || VOXSHIFT_TEST_INNOVATION_PREDICTOR > 2
#error Prediction_diagnostic_requires_explicit_policy0_1_or2
#endif
#include "mpc_plugin.h"''')
    original = once(original,
        "        std::array<double,2> ns{},os{},nt{},ot{},im{},om{};",
        "        std::array<double,2> ns{},os{},nt{},ot{},im{},om{};\n"
        "        std::array<double,2> originalPredicted{},usedPredicted{};")
    original = once(original,
        "            const double predicted=e.voicedWeight_*e.channels_[c].modelGain*r.im[c];\n"
        "            const double periodic=e.voicedWeight_*e.channels_[c].modelGain*r.om[c],innovation=dry-predicted;",
        r'''            const double originalPredicted=e.voicedWeight_*e.channels_[c].modelGain*r.im[c];
#if VOXSHIFT_TEST_INNOVATION_PREDICTOR == 1
            const double predicted=e.voicedWeight_*e.channels_[c].modelGain*dry;
#elif VOXSHIFT_TEST_INNOVATION_PREDICTOR == 2
            const double predicted=e.voicedWeight_*dry;
#else
            const double predicted=e.voicedWeight_*e.channels_[c].modelGain*r.im[c];
#endif
            // Telemetry is pre-override reconstruction, not shadow DSP state.
            r.originalPredicted[c]=originalPredicted;r.usedPredicted[c]=predicted;
            double periodic=e.voicedWeight_*e.channels_[c].modelGain*r.om[c],innovation=dry-predicted;
            if(!std::isfinite(periodic+innovation)||std::abs(periodic+innovation)>64.){periodic=0.;innovation=dry;}
            // This observer requires Transpose/Link-off, so shift is pitch_.
            if(std::abs(e.pitch_)<1.e-5&&std::abs(e.formant_)<1.e-5){periodic=0.;innovation=dry;}''')
    original = once(original, "    static bool currentTables(", r'''    static bool prediction60(std::ostream& output,const RealtimeEngine& e,std::size_t frame){
        const auto r=reads(e);
        const std::array<double,5> row{{double(frame),r.originalPredicted[0],r.usedPredicted[0],r.originalPredicted[1],r.usedPredicted[1]}};
        static_assert(std::tuple_size<decltype(row)>::value==5,"Prediction sidecar requires exactly five doubles");
        for(double value:row)if(!std::isfinite(value))return false;
        output.write(reinterpret_cast<const char*>(row.data()),std::streamsize(sizeof(row)));return bool(output);
    }
    static bool currentTables(''')
    original = once(original,
        "#include <type_traits>\n", "#include <type_traits>\n#include <tuple>\n")
    original = once(original,
        "constexpr std::size_t Columns=sizeof(TraceColumns)/sizeof(*TraceColumns);",
        "constexpr std::size_t Columns=sizeof(TraceColumns)/sizeof(*TraceColumns);\n"
        'static_assert(Columns==169,"Prediction diagnostic preserves the original169 columns");')
    original = once(original,
        '        require(initial.mode==0&&initial.drive==0.&&initial.mix==1.&&!initial.link&&!initial.bypass,"Original Drive0 full-Mix natural control profile required");\n'
        '        require(initial.pitch==-12.&&initial.formant==-3.,"Original physical Deep House controls required");',
        '        require(initial.mode==0&&initial.drive==0.&&initial.mix>=0.&&initial.mix<=1.&&!initial.link,"Diagnostic requires Transpose Drive0 Linkoff and valid Mix");\n'
        '        require(initial.pitch>=-12.&&initial.pitch<=12.&&initial.formant>=-12.&&initial.formant<=12.,"Diagnostic Pitch/Formant range differs");')
    original = once(original,
        'std::ofstream transient(tracePath+".transient57",std::ios::binary);',
        'std::ofstream prediction(tracePath+".prediction60",std::ios::binary);require(bool(prediction),"Cannot open prediction sidecar");std::ofstream transient(tracePath+".transient57",std::ios::binary);')
    original = once(original,
        '                require(vox::RealtimeEngineTestAccess::transient57(transient,*engine,frame),"Cannot write transient57 sidecar");',
        '                require(vox::RealtimeEngineTestAccess::transient57(transient,*engine,frame),"Cannot write transient57 sidecar");\n'
        '                require(vox::RealtimeEngineTestAccess::prediction60(prediction,*engine,frame),"Cannot write prediction sidecar");')
    original = once(original,
        '        transient.close();require(bool(transient),"Transient57 sidecar close failed");',
        '        prediction.close();require(bool(prediction),"Prediction sidecar close failed");\n'
        '        transient.close();require(bool(transient),"Transient57 sidecar close failed");')
    original = once(original,
        r'<<",\"latency_samples\":0,\"timed\":false,\"trace_enabled\":"',
        r'<<",\"latency_samples\":0,\"timed\":false,\"prediction_selector\":"<<VOXSHIFT_TEST_INNOVATION_PREDICTOR<<",\"prediction_sidecar_columns\":5,\"trace_enabled\":"')
    original = once(original,
        r'<<",\"mix\":"<<initial.mix<<",\"bypass\":false}"',
        r'<<",\"mix\":"<<initial.mix<<",\"bypass\":"<<(initial.bypass?"true":"false")<<"}"')
    if len(PREDICTION_FIELDS) != 5:
        raise ValueError("Exactly five prediction sidecar fields required")
    return original
