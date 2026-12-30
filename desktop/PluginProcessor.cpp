// SPDX-License-Identifier: MIT
// VST3 adapter: reuse the complete MPC processor, controls and factory programs.
#include <juce_audio_utils/juce_audio_utils.h>
#include "mpc_plugin.h"
#include <array>
#include <atomic>
#include <cmath>
#include <cerrno>
#include <cstdlib>
#include <type_traits>
#include <utility>
#include <vector>

#undef MPC_PLUGIN_ENTRY
#define MPC_PLUGIN_ENTRY(PluginClass)
#ifndef VOXSHIFT_PROCESSOR_SOURCE
#define VOXSHIFT_PROCESSOR_SOURCE "../plugins/VoxShift/src/VoxShift.cpp"
#endif
#include VOXSHIFT_PROCESSOR_SOURCE

namespace {
constexpr int audioParameterCount = 9;
// Frozen processor sources can predate the optional latency API and Live ID.
template<class T, class = void> struct LatencyAdapter {
    static constexpr bool supported = false;
    static int samples(const T& source) { return source.info().latencySamples; }
};
template<class T> struct LatencyAdapter<T, std::void_t<
    decltype(T::supportsAdaptiveLatency()), decltype(std::declval<const T&>().appliedLatencySamples())>> {
    static constexpr bool supported = T::supportsAdaptiveLatency();
    static int samples(const T& source) { return source.appliedLatencySamples(); }
};

// Older frozen processors retain their original preparation API. Current
// processors explicitly prepare one DSP lane for a mono host bus.
template<class T, class = void> struct ChannelAdapter {
    static constexpr bool supported = false;
    static void prepare(T& source, double rate, int blockSize, unsigned) {
        source.prepare(rate, blockSize);
    }
};
template<class T> struct ChannelAdapter<T, std::void_t<
    decltype(std::declval<T&>().prepareForChannels(double{}, int{}, unsigned{})),
    decltype(std::declval<const T&>().processingChannels())>> {
    static constexpr bool supported = true;
    static void prepare(T& source, double rate, int blockSize, unsigned channels) {
        source.prepareForChannels(rate, blockSize, channels);
    }
};

// Native control state is authoritative, including same-value linked movement.
// No per-block write-back may overwrite it.
// Retaining normalized Float transport avoids another plain-value roundtrip.
class VoxParameter final : public juce::RangedAudioParameter {
public:
    VoxParameter(VoxShift& source, int index, std::atomic<bool>& dirty)
        : RangedAudioParameter(juce::ParameterID(source.param(index).id, 1), source.param(index).name,
              juce::AudioProcessorParameterWithIDAttributes().withLabel(source.param(index).unit)),
          spec(source.param(index)), native(source), nativeIndex(index), notificationsPending(dirty),
          range(spec.min, spec.max,
              [parameter=spec](float, float, float normalized) { return parameter.toPlain(normalized); },
              [parameter=spec](float, float, float plain) { return parameter.toNormalised(plain); },
              [parameter=spec](float, float, float plain) {
                  return parameter.toPlain(parameter.toNormalised(plain));
              }) {}

    float getValue() const override { return native.getNormalised(nativeIndex); }
    void setValue(float normalized) override {
        if (!std::isfinite(normalized)) return;
        normalized = juce::jlimit(0.0f, 1.0f, normalized);
        if (isDiscrete()) normalized = spec.toNormalised(spec.toPlain(normalized));
        if (normalized == native.getNormalised(nativeIndex)) return;
        native.setNormalised(nativeIndex, normalized);
        // Coupled siblings and the enable-time Formant snap publish from the
        // message-thread timer. Audio/control delivery performs no host calls.
        notificationsPending.store(true, std::memory_order_release);
    }
    float getDefaultValue() const override { return spec.toNormalised(spec.def); }
    const juce::NormalisableRange<float>& getNormalisableRange() const override { return range; }
    bool isDiscrete() const override { return spec.kind != mpc::Param::Kind::Float; }
    bool isAutomatable() const override { return spec.automatable; }
    bool isBoolean() const override { return spec.kind == mpc::Param::Kind::Bool; }
    int getNumSteps() const override {
        if (spec.kind == mpc::Param::Kind::Bool) return 2;
        if (spec.kind == mpc::Param::Kind::Choice) return static_cast<int>(spec.choices.size());
        if (spec.kind == mpc::Param::Kind::Int) return static_cast<int>(spec.max - spec.min + 1);
        return juce::AudioProcessor::getDefaultNumParameterSteps();
    }
    juce::String getText(float normalized, int maximumLength) const override {
        const juce::String text(spec.display(spec.toPlain(normalized)));
        return maximumLength > 0 ? text.substring(0, maximumLength) : text;
    }
    float getValueForText(const juce::String& text) const override {
        if (spec.kind == mpc::Param::Kind::Choice) {
            for (size_t i = 0; i < spec.choices.size(); ++i)
                if (text.equalsIgnoreCase(juce::String(spec.choices[i])))
                    return spec.toNormalised(static_cast<float>(i));
        }
        if (isBoolean()) return text.equalsIgnoreCase("on") || text.getFloatValue() >= 0.5f ? 1.0f : 0.0f;
        return spec.toNormalised(text.getFloatValue());
    }
    const mpc::Param spec;
private:
    VoxShift& native;
    const int nativeIndex;
    std::atomic<bool>& notificationsPending;
    const juce::NormalisableRange<float> range;
};
}

class VoxShiftProcessor final : public juce::AudioProcessor, private juce::Timer {
public:
    VoxShiftProcessor()
        : AudioProcessor(BusesProperties()
              .withInput("Input", juce::AudioChannelSet::stereo(), true)
              .withOutput("Output", juce::AudioChannelSet::stereo(), true)) {
        const int count = dsp.numParams() > 13 && dsp.param(13).id == "live" ? audioParameterCount : 8;
        parameters.reserve(static_cast<size_t>(count));
        for (int i = 0; i < count; ++i) {
            auto* parameter = new VoxParameter(dsp, i == 8 ? 13 : i, notificationsPending);
            parameters.push_back(parameter);
            addParameter(parameter);
        }
        setLatencySamples(LatencyAdapter<VoxShift>::samples(dsp));
        startTimerHz(30);
    }
    ~VoxShiftProcessor() override {
        stopTimer();
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        // The host must have returned all callbacks before destroying us.
        dsp.stopPitchAnalysisWorker();
#endif
    }
    const juce::String getName() const override { return "VoxShift"; }
    bool acceptsMidi() const override { return false; }
    bool producesMidi() const override { return false; }
    double getTailLengthSeconds() const override {
        // Preserve the established conservative tail when an experimental
        // processor leaves its tail unspecified; zero latency is not no tail.
        const int tail = dsp.info().tailSamples > 0 ? dsp.info().tailSamples : 2048;
        return juce::jmax(tail, dsp.info().latencySamples)
            / (getSampleRate() > 0 ? getSampleRate() : 44100.0);
    }
    bool isBusesLayoutSupported(const BusesLayout& layout) const override {
        const auto channels = layout.getMainOutputChannelSet();
        return layout.getMainInputChannelSet() == channels
            && (channels == juce::AudioChannelSet::mono() || channels == juce::AudioChannelSet::stereo());
    }
    void prepareToPlay(double sampleRate, int maximumBlockSize) override {
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        // Some hosts prepare again without releaseResources. Both lifecycle
        // hooks require suspended processing; no callback creates/joins a worker.
        if (!dsp.stopPitchAnalysisWorker()) return;
#endif
        ChannelAdapter<VoxShift>::prepare(dsp, sampleRate, maximumBlockSize,
            static_cast<unsigned>(getMainBusNumInputChannels()));
        resetPending.store(false, std::memory_order_release);
        setLatencySamples(LatencyAdapter<VoxShift>::samples(dsp));
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        dsp.startPitchAnalysisWorker();
#endif
    }
    void releaseResources() override {
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        dsp.stopPitchAnalysisWorker();
#endif
    }
    void reset() override { resetPending.store(true, std::memory_order_release); }
    void processBlock(juce::AudioBuffer<float>& audio, juce::MidiBuffer&) override { process(audio, false); }
    void processBlockBypassed(juce::AudioBuffer<float>& audio, juce::MidiBuffer&) override {
        // Preserve the same delayed dry path and smooth bypass as the MPC.
        process(audio, true);
    }
    juce::AudioProcessorParameter* getBypassParameter() const override { return parameters[7]; }
    int getNumPrograms() override { return dsp.numPrograms(); }
    int getCurrentProgram() override { return currentProgram.load(std::memory_order_relaxed); }
    const juce::String getProgramName(int index) override { return dsp.programName(index); }
    void changeProgramName(int, const juce::String&) override {}
    void setCurrentProgram(int index) override {
        if (index < 0 || index >= getNumPrograms()) return;
        dsp.setProgram(index); // Canonical guarded bulk preset load.
        currentProgram.store(index, std::memory_order_relaxed);
        programNotificationPending.store(true, std::memory_order_release);
        notificationsPending.store(true, std::memory_order_release);
        resetPending.store(true, std::memory_order_release);
    }
    void getStateInformation(juce::MemoryBlock& destination) override {
        juce::XmlElement state("VOXSHIFT_VST3");
        state.setAttribute("version", 4);
        state.setAttribute("program", getCurrentProgram());
        state.setAttribute("linkedOffset", static_cast<double>(dsp.linkedEngineOffset()));
        for (const auto* parameter : parameters)
            state.setAttribute(parameter->paramID, static_cast<double>(parameter->getValue()));
        copyXmlToBinary(state, destination);
    }
    void setStateInformation(const void* data, int size) override {
        if (data == nullptr || size <= 0 || size > 1024 * 1024) return;
        const auto state = getXmlFromBinary(data, size);
        if (state == nullptr || !state->hasTagName("VOXSHIFT_VST3")) return;
        const auto version = state->getStringAttribute("version");
        if (version != "1" && version != "2" && version != "3" && version != "4") return;
        const int program = state->getIntAttribute("program", -1);
        if (program < 0 || program >= getNumPrograms() || state->getStringAttribute("program") != juce::String(program)) return;
        std::array<float, audioParameterCount> values{};
        for (size_t i = 0; i < parameters.size(); ++i) {
            if (i == 8 && version != "4") continue; // Older projects open Offline.
            if (!state->hasAttribute(parameters[i]->paramID)) return;
            const auto encoded = state->getStringAttribute(parameters[i]->paramID).trim().toStdString();
            char* end = nullptr;
            errno = 0;
            const double value = std::strtod(encoded.c_str(), &end);
            if (encoded.empty() || end != encoded.c_str() + encoded.size() || errno == ERANGE
                || !std::isfinite(value) || value < 0 || value > 1) return;
            values[i] = static_cast<float>(value);
        }
        float linkedOffset = 0;
        if (version != "1") {
            if (!state->hasAttribute("linkedOffset")) return;
            const auto encoded = state->getStringAttribute("linkedOffset").trim().toStdString();
            char* end = nullptr; errno = 0;
            const double offset = std::strtod(encoded.c_str(), &end);
            if (encoded.empty() || end != encoded.c_str()+encoded.size() || errno == ERANGE
                || !std::isfinite(offset) || offset < -24 || offset > 24) return;
            linkedOffset = static_cast<float>(offset);
        } else if (values[3] >= .5f) {
            // Version 1 stored an additive engine offset in semitones. Preserve
            // its exact Float for static sound; bulk restore equalises the knobs.
            linkedOffset = parameters[2]->spec.toPlain(values[2]);
        }
        if ((version == "3" || version == "4") && values[3] >= .5f && values[1] != values[2]) return;
        // Validate the entire schema before touching any control. Engine history
        // is reset on the next audio callback, never from the host/UI writer.
        dsp.setProgram(program);
        std::array<float, 8> soundValues{};
        std::copy_n(values.begin(), 8, soundValues.begin());
        dsp.setVisibleControlState(soundValues, linkedOffset);
        if (parameters.size() > 8) dsp.setNormalised(13, values[8]);
        currentProgram.store(program, std::memory_order_relaxed);
        programNotificationPending.store(true, std::memory_order_release);
        notificationsPending.store(true, std::memory_order_release);
        resetPending.store(true, std::memory_order_release);
    }
    bool hasEditor() const override { return true; }
    juce::AudioProcessorEditor* createEditor() override;
    VoxParameter& parameter(size_t index) const { return *parameters[index]; }
    float meter(int channel) const { return dsp.get(8 + channel); }
    float linkedFormantTarget() const { return dsp.linkedFormantTarget(); }
    float linkedEngineOffset() const { return dsp.linkedEngineOffset(); }
private:
    void timerCallback() override {
        // Host latency notifications belong to the message thread.
        if (LatencyAdapter<VoxShift>::supported && getLatencySamples() != LatencyAdapter<VoxShift>::samples(dsp))
            setLatencySamples(LatencyAdapter<VoxShift>::samples(dsp));
        const bool controlsChanged = notificationsPending.exchange(false, std::memory_order_acq_rel);
        const bool programChanged = programNotificationPending.exchange(false, std::memory_order_acq_rel);
        if (!controlsChanged && !programChanged) return;
        // Publish actual values, including the other knob after a linked move
        // or enable-time snap, so every host/editor displays the accepted pair.
        if (controlsChanged)
            for (const auto* parameter : parameters)
                const_cast<VoxParameter*>(parameter)->sendValueChangedMessageToListeners(parameter->getValue());
        // JUCE's VST3 wrapper owns a separate Program controller. Synchronise
        // it on the message thread without replaying the factory preset.
        if (programChanged)
            updateHostDisplay(juce::AudioProcessorListener::ChangeDetails{}.withProgramChanged(true));
    }
    void process(juce::AudioBuffer<float>& audio, bool forceBypass) {
        mpc::ScopedDenormalsOff noDenormals;
#if !VOXSHIFT_HYBRID_ANALYSIS_WORKER
        if (resetPending.exchange(false, std::memory_order_acq_rel)) dsp.reset();
#endif
        std::array<const float*, 2> inputs{};
        std::array<float*, 2> outputs{};
        const int channels = juce::jmin(2, audio.getNumChannels());
        for (int i = 0; i < channels; ++i) { inputs[static_cast<size_t>(i)] = audio.getReadPointer(i); outputs[static_cast<size_t>(i)] = audio.getWritePointer(i); }
        mpc::ProcessContext context;
        context.inputs = inputs.data(); context.outputs = outputs.data();
        context.numInputs = channels; context.numOutputs = channels;
        context.numFrames = audio.getNumSamples(); context.sampleRate = getSampleRate();
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        // Include the deferred state/program reset in the callback-owned role.
        if (!dsp.beginPitchAnalysisCallback(context.sampleRate, context.numFrames)) {
            dsp.renderUnavailablePitchAnalysis(context);
            return;
        }
        struct Scope { VoxShift& source; ~Scope() { source.endPitchAnalysisCallback(); } } scope{dsp};
        if (resetPending.exchange(false, std::memory_order_acq_rel)) dsp.reset();
#endif
        dsp.processWithBypass(context, forceBypass);
    }
    VoxShift dsp;
    std::atomic<bool> notificationsPending{false};
    std::atomic<bool> programNotificationPending{false};
    std::vector<VoxParameter*> parameters;
    std::atomic<int> currentProgram{0};
    std::atomic<bool> resetPending{false};
};

namespace {
class VoxLookAndFeel final : public juce::LookAndFeel_V4 {
public:
    VoxLookAndFeel() {
        setColour(juce::Slider::textBoxTextColourId, juce::Colour(0xffc4f7ff));
        setColour(juce::Slider::textBoxOutlineColourId, juce::Colours::transparentBlack);
        setColour(juce::Slider::textBoxBackgroundColourId, juce::Colour(0xff12151f));
        setColour(juce::TextButton::buttonColourId, juce::Colour(0xff252635));
        setColour(juce::TextButton::buttonOnColourId, juce::Colour(0xff7841ce));
        setColour(juce::TextButton::textColourOffId, juce::Colour(0xffc4c9da));
        setColour(juce::TextButton::textColourOnId, juce::Colours::white);
        setColour(juce::ComboBox::backgroundColourId, juce::Colour(0xff181c29));
        setColour(juce::ComboBox::outlineColourId, juce::Colour(0xff655184));
    }
    void drawRotarySlider(juce::Graphics& g, int x, int y, int width, int height,
                          float position, float start, float end, juce::Slider&) override {
        const float radius = juce::jmin(static_cast<float>(width), static_cast<float>(height)) * .37f;
        const juce::Point<float> centre(x + width * .5f, y + height * .5f);
        const float angle = start + position * (end - start);
        for (int tick = 0; tick <= 20; ++tick) {
            const float a = start + tick * (end - start) / 20;
            const juce::Point<float> from(centre.x + std::sin(a) * (radius + 14), centre.y - std::cos(a) * (radius + 14));
            const juce::Point<float> to(centre.x + std::sin(a) * (radius + 19), centre.y - std::cos(a) * (radius + 19));
            g.setColour(juce::Colour(0xffb7becd)); g.drawLine({from, to}, 1.25f);
        }
        juce::Path track, active;
        track.addCentredArc(centre.x, centre.y, radius + 7, radius + 7, 0, start, end, true);
        active.addCentredArc(centre.x, centre.y, radius + 7, radius + 7, 0, start, angle, true);
        g.setColour(juce::Colour(0xff343343)); g.strokePath(track, juce::PathStrokeType(5));
        g.setColour(juce::Colour(0xff9c59f1)); g.strokePath(active, juce::PathStrokeType(5));
        g.setGradientFill(juce::ColourGradient(juce::Colour(0xffd5dbe2), centre.x-radius, centre.y-radius,
                                             juce::Colour(0xff414958), centre.x+radius, centre.y+radius, false));
        g.fillEllipse(centre.x-radius, centre.y-radius, radius*2, radius*2);
        g.setColour(juce::Colour(0xff1b2030));
        g.drawEllipse(centre.x-radius, centre.y-radius, radius*2, radius*2, 2);
        g.setColour(juce::Colours::white);
        g.drawLine(centre.x + std::sin(angle)*radius*.55f, centre.y - std::cos(angle)*radius*.55f,
                   centre.x + std::sin(angle)*radius*.88f, centre.y - std::cos(angle)*radius*.88f, 3);
    }
};

class VoxShiftEditor final : public juce::AudioProcessorEditor, private juce::Timer {
public:
    explicit VoxShiftEditor(VoxShiftProcessor& owner) : AudioProcessorEditor(owner), processor(owner) {
        setLookAndFeel(&look);
        const std::array<size_t, 4> rotaryParameters{1, 2, 5, 6};
        for (size_t i = 0; i < knobs.size(); ++i) {
            knobs[i].setSliderStyle(juce::Slider::RotaryHorizontalVerticalDrag);
            knobs[i].setTextBoxStyle(juce::Slider::TextBoxBelow, false, 100, 26);
            knobs[i].setRotaryParameters(juce::MathConstants<float>::pi * 1.25f,
                                        juce::MathConstants<float>::pi * 2.75f, true);
            addAndMakeVisible(knobs[i]);
            attachments[i] = std::make_unique<juce::SliderParameterAttachment>(processor.parameter(rotaryParameters[i]), knobs[i], nullptr);
        }
        // JUCE invokes onValueChange after its parameter-attachment listeners.
        // Refresh the accepted pair within this gesture, before the UI returns
        // to its event loop; peer display must not wait for the host timer.
        knobs[0].onValueChange = [this] { refreshLinkedKnobs(); };
        knobs[1].onValueChange = [this] { refreshLinkedKnobs(); };
        output.setSliderStyle(juce::Slider::LinearVertical);
        output.setTextBoxStyle(juce::Slider::TextBoxBelow, false, 80, 26);
        addAndMakeVisible(output);
        outputAttachment = std::make_unique<juce::SliderParameterAttachment>(processor.parameter(0), output, nullptr);
        link.setButtonText("LINK"); bypass.setButtonText("BYPASS");
        link.setClickingTogglesState(true); bypass.setClickingTogglesState(true);
        addAndMakeVisible(link); addAndMakeVisible(bypass);
        live.setButtonText("LIVE");live.setClickingTogglesState(true);
        live.setEnabled(LatencyAdapter<VoxShift>::supported);
        live.setTooltip("On: adaptive rolling DSP, zero fixed buffering. Off: fixed-delay Studio DSP.");
        if (processor.getParameters().size() > 8) {
            addAndMakeVisible(live);
            liveAttachment = std::make_unique<juce::ButtonParameterAttachment>(processor.parameter(8), live, nullptr);
        }
        linkAttachment = std::make_unique<juce::ButtonParameterAttachment>(processor.parameter(3), link, nullptr);
        bypassAttachment = std::make_unique<juce::ButtonParameterAttachment>(processor.parameter(7), bypass, nullptr);
        link.onClick = [this] { refreshLinkedKnobs(); };
        const std::array<const char*, 3> modeNames{"TRANSPOSE", "QUANTIZE", "ROBOT"};
        for (size_t i = 0; i < modes.size(); ++i) {
            modes[i].setButtonText(modeNames[i]); addAndMakeVisible(modes[i]);
            modes[i].onClick = [this, i] {
                auto& parameter = processor.parameter(4);
                parameter.beginChangeGesture(); parameter.setValueNotifyingHost(parameter.convertTo0to1(static_cast<float>(i))); parameter.endChangeGesture();
                updateChoices();
            };
        }
        for (int i = 0; i < processor.getNumPrograms(); ++i) presets.addItem(processor.getProgramName(i), i + 1);
        addAndMakeVisible(presets);
        presets.onChange = [this] { processor.setCurrentProgram(presets.getSelectedId() - 1); };
        previous.setButtonText("<"); next.setButtonText(">");
        addAndMakeVisible(previous); addAndMakeVisible(next);
        previous.onClick = [this] { selectProgram(-1); }; next.onClick = [this] { selectProgram(1); };
        updateChoices(); startTimerHz(30); setResizable(true, true); setResizeLimits(760, 400, 1440, 760); setSize(1000, 500);
    }
    ~VoxShiftEditor() override { stopTimer(); setLookAndFeel(nullptr); }
    void paint(juce::Graphics& g) override {
        const float sx = getWidth() / 1000.0f, sy = getHeight() / 500.0f;
        g.fillAll(juce::Colour(0xff10131d));
        g.setGradientFill(juce::ColourGradient(juce::Colour(0xff303347), 0, 0, juce::Colour(0xff11141f), 0, static_cast<float>(getHeight()), false));
        g.fillRoundedRectangle(getLocalBounds().toFloat().reduced(5), 12);
        g.addTransform(juce::AffineTransform::scale(sx, sy));
        g.setColour(juce::Colour(0xffcad5e5)); g.setFont(juce::FontOptions(15).withStyle("Bold"));
        g.drawText("FREQHEADS", 34, 19, 220, 25, juce::Justification::centredLeft);
        g.setColour(juce::Colours::white); g.setFont(juce::FontOptions(40).withStyle("Bold"));
        g.drawText("VOXSHIFT", 32, 48, 400, 56, juce::Justification::centredLeft);
        g.setColour(juce::Colour(0xffa9b8cf)); g.setFont(juce::FontOptions(14));
        g.drawText("PITCH  /  FORMANT  /  CHARACTER", 34, 104, 450, 26, juce::Justification::centredLeft);
        const std::array<const char*, 4> names{"PITCH", "FORMANT", "DRIVE", "MIX"};
        g.setFont(juce::FontOptions(17).withStyle("Bold")); g.setColour(juce::Colour(0xffc4f7ff));
        for (int i = 0; i < 4; ++i) g.drawText(names[static_cast<size_t>(i)], 28 + i * 195, 155, 185, 30, juce::Justification::centred);
        g.drawText("OUTPUT", 810, 155, 80, 30, juce::Justification::centred);
        g.setColour(juce::Colour(0xff7d8296)); g.setFont(juce::FontOptions(12));
        g.drawText("MONOPHONIC VOCAL TRANSFORMER", 34, 463, 500, 22, juce::Justification::centredLeft);
        if (processor.parameter(3).getValue() >= .5f) {
            const float target = processor.linkedFormantTarget();
            g.setColour(juce::Colour(0xffc4f7ff));
            const juce::String label=processor.linkedEngineOffset()!=0 ? "LEGACY FORMANT TARGET  " : "LINKED FORMANT TARGET  ";
            g.drawText(label + juce::String(target, 2) + " st",
                       535, 463, 410, 22, juce::Justification::centredRight);
        }
        for (int channel = 0; channel < 2; ++channel) {
            const int x = 916 + channel * 28;
            const float level = processor.meter(channel);
            g.setColour(juce::Colour(0xff090b12)); g.fillRoundedRectangle(static_cast<float>(x), 195, 15, 185, 3);
            const float height = juce::jlimit(0.0f, 1.0f, level) * 180;
            g.setColour(level >= 1 ? juce::Colour(0xffff434d) : level > .9f ? juce::Colour(0xffffcf53) : juce::Colour(0xff5ee3dd));
            g.fillRect(static_cast<float>(x + 3), 377-height, 9.0f, height);
            g.setColour(juce::Colour(0xffa9b8cf)); g.drawText(channel == 0 ? "L" : "R", x-2, 385, 20, 20, juce::Justification::centred);
        }
    }
    void resized() override {
        const float sx = getWidth() / 1000.0f, sy = getHeight() / 500.0f;
        auto bounds = [sx, sy](int x, int y, int width, int height) { return juce::Rectangle<int>(juce::roundToInt(x*sx), juce::roundToInt(y*sy), juce::roundToInt(width*sx), juce::roundToInt(height*sy)); };
        for (int i = 0; i < 4; ++i) knobs[static_cast<size_t>(i)].setBounds(bounds(28 + i*195, 184, 185, 210));
        output.setBounds(bounds(810, 190, 80, 204));
        for (int i = 0; i < 3; ++i) modes[static_cast<size_t>(i)].setBounds(bounds(35+i*150, 413, 140, 34));
        link.setBounds(bounds(540, 413, 100, 34)); bypass.setBounds(bounds(655, 413, 120, 34));
        live.setBounds(bounds(790, 413, 85, 34));
        previous.setBounds(bounds(535, 65, 38, 34)); presets.setBounds(bounds(580, 65, 285, 34)); next.setBounds(bounds(872, 65, 38, 34));
    }
private:
    void refreshLinkedKnobs() {
        if (refreshingLinkedKnobs || processor.parameter(3).getValue() < .5f) return;
        const juce::ScopedValueSetter<bool> guard(refreshingLinkedKnobs, true);
        for (size_t i = 0; i < 2; ++i) {
            const auto& parameter = processor.parameter(i + 1);
            knobs[i].setValue(parameter.convertFrom0to1(parameter.getValue()), juce::dontSendNotification);
        }
    }
    void selectProgram(int direction) { processor.setCurrentProgram((processor.getCurrentProgram() + direction + processor.getNumPrograms()) % processor.getNumPrograms()); updateChoices(); }
    void updateChoices() {
        const int mode = static_cast<int>(processor.parameter(4).spec.toPlain(processor.parameter(4).getValue()));
        for (size_t i = 0; i < modes.size(); ++i) modes[i].setToggleState(static_cast<int>(i) == mode, juce::dontSendNotification);
        presets.setSelectedId(processor.getCurrentProgram() + 1, juce::dontSendNotification);
    }
    void timerCallback() override { updateChoices(); repaint(); }
    VoxShiftProcessor& processor;
    bool refreshingLinkedKnobs = false;
    VoxLookAndFeel look;
    std::array<juce::Slider, 4> knobs;
    juce::Slider output;
    std::array<std::unique_ptr<juce::SliderParameterAttachment>, 4> attachments;
    std::unique_ptr<juce::SliderParameterAttachment> outputAttachment;
    juce::TextButton link, bypass, live, previous, next;
    std::array<juce::TextButton, 3> modes;
    juce::ComboBox presets;
    std::unique_ptr<juce::ButtonParameterAttachment> linkAttachment, bypassAttachment, liveAttachment;
};
}

juce::AudioProcessorEditor* VoxShiftProcessor::createEditor() { return new VoxShiftEditor(*this); }
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter() { return new VoxShiftProcessor(); }
