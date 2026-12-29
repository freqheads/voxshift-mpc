// VoxShift stereo analysis-reference policy. SPDX-License-Identifier: MIT
#pragma once
#include <dsp_lab/runtime_smoothing.hpp>
#include <cmath>
#include <cstdint>
#include <limits>

namespace vox {

enum class VoiceAnalysisReferencePolicy { legacyMid, stableEnergyChannel };
enum class VoiceAnalysisReferenceChannel { none, left, right };

// Setup-only policy. Copying settings into prepare() prevents later caller
// edits from changing the sample clock or an in-progress selection decision.
struct VoiceAnalysisReferenceSettings {
    VoiceAnalysisReferencePolicy policy = VoiceAnalysisReferencePolicy::legacyMid;
    double sampleRate = 48000.; // Inclusive 8000..192000 Hz.
    double energyTimeSeconds = .010; // .0001..1; squared-energy one-pole tau.
    double switchAdvantageDb = 6.; // 1..60; 10*log10(alternate/selected energy).
    double switchHoldSeconds = .010; // .001..1; consecutive SOURCE samples.
    double silenceRms = 1.e-5; // 1e-12..1; strict energy gate, not voicing.
    // Input-domain contract, not a clip/gain control. Eight preserves the
    // original raw-audio helper; caller-owned filtered streams may overshoot.
    double maximumInputMagnitude = 8.;
};

struct VoiceAnalysisReferenceObservation {
    std::uint64_t sourceSamples = 0, midSamples = 0, leftSamples = 0, rightSamples = 0;
    std::uint64_t invalidFrames = 0, initialSelections = 0, channelSwitches = 0;
    // Sample positions are 1-based since reset(), zero when never observed.
    std::uint64_t initialSelectionSample = 0, lastSwitchSample = 0, lastSwitchDominanceStartSample = 0;
    std::uint64_t dominanceStartSample = 0, pendingSwitchSamples = 0;
    double leftMeanSquare = 0., rightMeanSquare = 0.;
    double lastSwitchSelectedMeanSquare = 0., lastSwitchAlternateMeanSquare = 0.;
    VoiceAnalysisReferenceChannel selected = VoiceAnalysisReferenceChannel::none;
    bool initialized = false;
};

// Detached ANALYSIS-only selection. Pass chronological finite L/R within the
// configured maximumInputMagnitude (default8 preserves the original raw-audio
// contract). A caller may instead filter BOTH channels before selection and
// declare their filtered domain. There are no audible-output references,
// filters, F0 estimates, audio queues, lookahead or new output delay here.
//
// legacyMid is the exact old double expression .5*(left+right). It has no
// detector history and remains the default. stableEnergyChannel returns one
// current raw channel without gain compensation or a blend. The first energy
// above the silence floor selects the stronger channel (left on an exact tie).
// Before that, left is the deterministic silent/quiet fallback. Thereafter a
// channel persists through ties/silence until the OTHER smoothed energy has a
// STRICT configured dB advantage for ceil(rate*holdSeconds) consecutive samples.
// The first activation is counted separately from later channel switches.
// Initial choice can depend on waveform phase. The energy clock continues in
// silence: residual energies can complete a pending switch after raw sound
// stops; selection is never reset merely because the input becomes silent.
//
// No crossfade is used: opposed channels cannot cancel in an analysis blend,
// but a switch can produce a phase/amplitude discontinuity in the analysis
// stream and disturb downstream tracking/filtering. Unfiltered energy includes
// DC/off-band energy and cannot select a vocal or solve unrelated stereo F0s.
// This helper alone establishes neither pitch tracking nor transformed audio.
//
// prepare/reset/tick/queries allocate nothing, lock nothing, perform no I/O
// and throw no exceptions. Serialize all access per instance. prepare() must
// succeed before tick(); a failed prepare preserves all prior settings/history.
class VoiceAnalysisReference {
public:
    static constexpr double maximumInputMagnitude = 8.;

    bool prepare(const VoiceAnalysisReferenceSettings& settings = {}) noexcept {
        if ((settings.policy != VoiceAnalysisReferencePolicy::legacyMid &&
             settings.policy != VoiceAnalysisReferencePolicy::stableEnergyChannel) ||
            !std::isfinite(settings.sampleRate) || settings.sampleRate < 8000. || settings.sampleRate > 192000. ||
            !std::isfinite(settings.energyTimeSeconds) || settings.energyTimeSeconds < .0001 || settings.energyTimeSeconds > 1. ||
            !std::isfinite(settings.switchAdvantageDb) || settings.switchAdvantageDb < 1. || settings.switchAdvantageDb > 60. ||
            !std::isfinite(settings.switchHoldSeconds) || settings.switchHoldSeconds < .001 || settings.switchHoldSeconds > 1. ||
            !std::isfinite(settings.silenceRms) || settings.silenceRms < 1.e-12 || settings.silenceRms > 1. ||
            !std::isfinite(settings.maximumInputMagnitude) || settings.maximumInputMagnitude <= 0. ||
            settings.maximumInputMagnitude > std::sqrt(std::numeric_limits<double>::max()) * .5) return false;
        const double energyCoefficient = -std::expm1(-1. / (settings.sampleRate * settings.energyTimeSeconds));
        const double switchRatio = std::pow(10., -settings.switchAdvantageDb / 10.);
        const auto holdSamples = std::uint64_t(std::ceil(settings.sampleRate * settings.switchHoldSeconds));
        settings_ = settings;
        energyCoefficient_ = energyCoefficient;
        switchRatio_ = switchRatio;
        silenceMeanSquare_ = settings.silenceRms * settings.silenceRms;
        holdSamples_ = holdSamples;
        prepared_ = true;
        reset();
        return true;
    }

    void reset() noexcept {
        observation_ = {};
        if (prepared_ && settings_.policy == VoiceAnalysisReferencePolicy::stableEnergyChannel)
            observation_.selected = VoiceAnalysisReferenceChannel::left;
    }

    // Defensive invalid-frame containment is outside the sanitized-input
    // contract: return zero, break a pending hold, preserve energy/selection,
    // and advance the source clock. Unprepared calls also return zero and are
    // counted as invalid frames. No invalid sample can poison detector history.
    double tick(double left, double right) noexcept {
        ++observation_.sourceSamples;
        if (!prepared_ || !std::isfinite(left) || !std::isfinite(right) ||
            std::abs(left) > settings_.maximumInputMagnitude || std::abs(right) > settings_.maximumInputMagnitude) {
            ++observation_.invalidFrames;
            clearPending();
            return 0.;
        }
        if (settings_.policy == VoiceAnalysisReferencePolicy::legacyMid) {
            ++observation_.midSamples;
            return .5 * (left + right);
        }

        auto& o = observation_;
        o.leftMeanSquare = dsp_lab::runtime::smooth(o.leftMeanSquare, left * left, energyCoefficient_);
        o.rightMeanSquare = dsp_lab::runtime::smooth(o.rightMeanSquare, right * right, energyCoefficient_);
        if (!o.initialized) {
            if (o.leftMeanSquare > silenceMeanSquare_ || o.rightMeanSquare > silenceMeanSquare_) {
                o.selected = o.rightMeanSquare > o.leftMeanSquare ?
                    VoiceAnalysisReferenceChannel::right : VoiceAnalysisReferenceChannel::left;
                o.initialized = true;
                ++o.initialSelections;
                o.initialSelectionSample = o.sourceSamples;
            }
        } else {
            const bool leftSelected = o.selected == VoiceAnalysisReferenceChannel::left;
            const double selected = leftSelected ? o.leftMeanSquare : o.rightMeanSquare;
            const double alternate = leftSelected ? o.rightMeanSquare : o.leftMeanSquare;
            if (alternate > silenceMeanSquare_ && selected < alternate * switchRatio_) {
                if (o.pendingSwitchSamples == 0) o.dominanceStartSample = o.sourceSamples;
                if (++o.pendingSwitchSamples >= holdSamples_) {
                    o.selected = leftSelected ? VoiceAnalysisReferenceChannel::right : VoiceAnalysisReferenceChannel::left;
                    ++o.channelSwitches;
                    o.lastSwitchSample = o.sourceSamples;
                    o.lastSwitchDominanceStartSample = o.dominanceStartSample;
                    o.lastSwitchSelectedMeanSquare = selected;
                    o.lastSwitchAlternateMeanSquare = alternate;
                    clearPending();
                }
            } else clearPending();
        }
        if (o.selected == VoiceAnalysisReferenceChannel::right) { ++o.rightSamples; return right; }
        ++o.leftSamples;
        return left;
    }

    bool prepared() const noexcept { return prepared_; }
    int latencySamples() const noexcept { return 0; }
    std::uint64_t switchHoldSamples() const noexcept { return holdSamples_; }
    double energyCoefficient() const noexcept { return energyCoefficient_; }
    double selectedToAlternateSwitchRatio() const noexcept { return switchRatio_; }
    const VoiceAnalysisReferenceSettings& settings() const noexcept { return settings_; }
    VoiceAnalysisReferenceObservation observation() const noexcept { return observation_; }

private:
    void clearPending() noexcept {
        observation_.pendingSwitchSamples = observation_.dominanceStartSample = 0;
    }
    VoiceAnalysisReferenceSettings settings_{};
    VoiceAnalysisReferenceObservation observation_{};
    double energyCoefficient_ = 0., switchRatio_ = 0., silenceMeanSquare_ = 0.;
    std::uint64_t holdSamples_ = 0;
    bool prepared_ = false;
};

} // namespace vox
