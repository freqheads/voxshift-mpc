// Untimed actual-engine routing/work diagnostic. No DSP implementation here.
#include "VoxShiftRenderer.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
struct Range {
    std::uint64_t count = 0;
    double minimum = std::numeric_limits<double>::infinity(), maximum = 0.;
    void add(double x) {
        if (std::isfinite(x) && x > 0.) { ++count; minimum = std::min(minimum, x); maximum = std::max(maximum, x); }
    }
    void json() const {
        std::cerr << "{\"samples\":" << count << ",\"min\":";
        if (count) std::cerr << minimum; else std::cerr << "null";
        std::cerr << ",\"max\":";
        if (count) std::cerr << maximum; else std::cerr << "null";
        std::cerr << '}';
    }
};
struct Counts {
    std::uint64_t frames = 0, confirmed = 0, eligible = 0, active = 0, confirmedBelowGate = 0;
    std::uint64_t localConfirmed = 0, fullRangeVoiced = 0, policyViolations = 0;
    std::int64_t firstEligible = -1, lastEligible = -1;
    Range evidence, confirmedEvidence, carrier, localConfirmedHz, fullRangeHz;
    void add(std::size_t n, const vox::RealtimeRenderRoute& route, const vox::RealtimeObservation& observation,
            const vox::AdaptiveVoiceResult& local) {
        ++frames; confirmed += route.confirmed; eligible += route.eligible; active += route.active;
        confirmedBelowGate += route.confirmed && route.evidenceHz < route.minimumPitchHz;
        policyViolations += route.eligible && (!route.confirmed || !std::isfinite(route.evidenceHz) ||
            route.evidenceHz < route.minimumPitchHz || route.evidenceHz > 1000.);
        evidence.add(route.evidenceHz); carrier.add(observation.sourceHz);
        if (route.confirmed) confirmedEvidence.add(route.evidenceHz);
        if (route.eligible) { if (firstEligible < 0) firstEligible = std::int64_t(n); lastEligible = std::int64_t(n); }
        localConfirmed += local.confirmed.available;
        if (local.confirmed.available) localConfirmedHz.add(local.confirmed.frequencyHz);
        fullRangeVoiced += local.fullRangeSelection.voiced;
        if (local.fullRangeSelection.voiced) fullRangeHz.add(local.fullRangeSelection.frequencyHz);
    }
    void json() const {
        std::cerr << "{\"frames\":" << frames << ",\"confirmed_frames\":" << confirmed
            << ",\"eligible_frames\":" << eligible << ",\"active_frames\":" << active
            << ",\"confirmed_below_gate_frames\":" << confirmedBelowGate << ",\"policy_violations\":" << policyViolations
            << ",\"local_confirmed_frames\":" << localConfirmed << ",\"full_range_voiced_frames\":" << fullRangeVoiced
            << ",\"first_eligible_source_frame\":" << firstEligible << ",\"last_eligible_source_frame\":" << lastEligible
            << ",\"selected_evidence_hz\":"; evidence.json();
        std::cerr << ",\"confirmed_selected_evidence_hz\":"; confirmedEvidence.json();
        std::cerr << ",\"smoothed_carrier_hz\":"; carrier.json();
        std::cerr << ",\"local_confirmed_hz\":"; localConfirmedHz.json();
        std::cerr << ",\"local_full_range_selection_hz\":"; fullRangeHz.json();
        std::cerr << '}';
    }
};
struct Callback {
    std::uint64_t confirmed = 0, eligible = 0, active = 0, modelDelta = 0, targetDelta = 0;
    Range evidence;
};
}

int main(int argc, char** argv) {
    try {
        if (argc != 11) throw std::invalid_argument("INPUT WARMUP_FRAMES PITCH FORMANT DRIVE MODE MIX BYPASS LINK OUTPUT required");
        constexpr std::size_t Block = 128;
        constexpr int Rate = 44100;
        const auto warmup = std::size_t(std::stoull(argv[2]));
        vox::Controls controls;
        controls.pitch = std::stof(argv[3]); controls.formant = std::stof(argv[4]);
        controls.drive = std::stof(argv[5]) * .01f; controls.mode = std::stoi(argv[6]);
        controls.mix = std::stof(argv[7]) * .01f; controls.bypass = std::stoi(argv[8]) != 0;
        controls.link = std::stoi(argv[9]) != 0; controls.gain = std::pow(10.f, std::stof(argv[10]) / 20.f);
        FILE* input = std::fopen(argv[1], "rb");
        if (!input) throw std::runtime_error("Cannot read declared generated fixture");
        std::vector<float> source; std::array<float, 4096> buffer{};
        while (const auto count = std::fread(buffer.data(), sizeof(float), buffer.size(), input))
            source.insert(source.end(), buffer.begin(), buffer.begin() + std::ptrdiff_t(count));
        const bool failed = std::ferror(input); std::fclose(input);
        if (failed || source.empty() || source.size() % (2 * Block)) throw std::runtime_error("Incomplete generated stereo fixture");
        const auto frames = source.size() / 2;
        if (warmup >= frames || warmup % Block) throw std::invalid_argument("Warmup must end at an interior callback boundary");
        auto engine = std::make_unique<vox::RealtimeEngine>();
        const auto settings = voxshift_detail::rollingSettings();
        if (settings.minimumRenderPitchHz != 110.) throw std::runtime_error("Canonical110 render policy required");
        engine->prepare(float(Rate), settings); engine->reset(controls);
        Counts all, cold, measured;
        std::vector<Callback> callbacks(frames / Block);
        std::vector<float> output(source.size());
        std::uint64_t previousModels = 0, previousTargets = 0, warmupModels = 0, warmupTargets = 0;
        for (std::size_t n = 0; n < frames; ++n) {
            engine->tick(source[2*n], source[2*n+1], output[2*n], output[2*n+1], controls);
            if (!std::isfinite(output[2*n]) || !std::isfinite(output[2*n+1])) throw std::runtime_error("Nonfinite diagnostic output");
            const auto route = engine->renderRoute();
            const auto observation = engine->observation();
            const auto local = engine->lastLocalPitchEvidence();
            all.add(n, route, observation, local);
            (n < warmup ? cold : measured).add(n, route, observation, local);
            auto& row = callbacks[n / Block];
            row.confirmed += route.confirmed; row.eligible += route.eligible; row.active += route.active;
            row.evidence.add(route.evidenceHz);
            if ((n + 1) % Block == 0) {
                row.modelDelta = observation.modelUpdates - previousModels;
                row.targetDelta = observation.targetTableUpdates - previousTargets;
                previousModels = observation.modelUpdates; previousTargets = observation.targetTableUpdates;
            }
            if (n + 1 == warmup) { warmupModels = observation.modelUpdates; warmupTargets = observation.targetTableUpdates; }
        }
        const auto final = engine->observation();
        const auto route = engine->renderRoute();
        std::cerr << std::setprecision(17)
            << "{\"schema\":\"voxshift-pitch-band-bare-diagnostic-v1\",\"timed\":false,\"rate\":" << Rate
            << ",\"block\":" << Block << ",\"frames\":" << frames << ",\"warmup_frames\":" << warmup
            << ",\"latency_samples\":" << engine->latencySamples()
            << ",\"control_scope\":\"Bare physical controls; unity gain at0dB. No SDK normalized-Float mapping or wrapper meter output.\""
            << ",\"controls\":{\"pitch\":" << controls.pitch << ",\"formant\":" << controls.formant
            << ",\"drive\":" << controls.drive << ",\"mode\":" << controls.mode << ",\"mix\":" << controls.mix
            << ",\"bypass\":" << (controls.bypass ? "true" : "false") << ",\"link\":" << (controls.link ? "true" : "false")
            << ",\"gain\":" << controls.gain << "},\"render_min_hz\":" << settings.minimumRenderPitchHz
            << ",\"cohorts\":{\"all\":"; all.json();
        std::cerr << ",\"warmup\":"; cold.json(); std::cerr << ",\"measured\":"; measured.json();
        std::cerr << "},\"work\":{\"warmup_model_updates\":" << warmupModels
            << ",\"measured_model_updates\":" << final.modelUpdates - warmupModels
            << ",\"all_model_updates\":" << final.modelUpdates << ",\"warmup_target_updates\":" << warmupTargets
            << ",\"measured_target_updates\":" << final.targetTableUpdates - warmupTargets
            << ",\"all_target_updates\":" << final.targetTableUpdates << ",\"pitch_updates\":" << final.pitchUpdates
            << ",\"model_failures\":" << final.modelFailures << ",\"filter_failures\":" << final.filterFailures
            << ",\"future_reads\":" << final.futureReadAttempts << ",\"stale_reads\":" << final.staleReadAttempts
            << "},\"final_route\":{\"confirmed\":" << (route.confirmed ? "true" : "false")
            << ",\"eligible\":" << (route.eligible ? "true" : "false") << ",\"active\":" << (route.active ? "true" : "false")
            << ",\"evidence_hz\":" << route.evidenceHz << ",\"wet_weight\":" << route.wetWeight
            << "},\"callback_columns\":[\"confirmed_frames\",\"eligible_frames\",\"active_frames\",\"evidence_min_hz\",\"evidence_max_hz\",\"model_updates_delta\",\"target_updates_delta\"],\"callbacks\":[";
        for (std::size_t n = 0; n < callbacks.size(); ++n) {
            const auto& row = callbacks[n];
            std::cerr << (n ? ",[" : "[") << row.confirmed << ',' << row.eligible << ',' << row.active << ',';
            if (row.evidence.count) std::cerr << row.evidence.minimum << ',' << row.evidence.maximum; else std::cerr << "null,null";
            std::cerr << ',' << row.modelDelta << ',' << row.targetDelta << ']';
        }
        std::cerr << "]}\n";
        if (std::fwrite(output.data(), sizeof(float), output.size(), stdout) != output.size()) return 3;
        return all.policyViolations ? 1 : 0;
    } catch (const std::exception& error) {
        std::cerr << "pitch_band_diagnostic: " << error.what() << '\n'; return 2;
    }
}
