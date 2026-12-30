// SPDX-License-Identifier: MIT
// Functional adapter tests; no commercial plugin, audio fixture or timing fit.
#include <juce_audio_utils/juce_audio_utils.h>
#include "mpc_plugin.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstring>
#include <iostream>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <utility>
#if JUCE_MAC
#include <CoreFoundation/CoreFoundation.h>
#endif
#undef MPC_PLUGIN_ENTRY
#define MPC_PLUGIN_ENTRY(PluginClass)
#ifndef VOXSHIFT_PROCESSOR_SOURCE
#define VOXSHIFT_PROCESSOR_SOURCE "../plugins/VoxShift/src/VoxShift.cpp"
#endif
#ifndef VOXSHIFT_DEFAULT_PROCESSOR
#define VOXSHIFT_DEFAULT_PROCESSOR 1
#endif
// A generated research processor can export this observer. This independent
// native oracle must not collide with the adapter translation unit's export.
#define voxshift_realtime_observer voxshift_adapter_test_realtime_observer
#include VOXSHIFT_PROCESSOR_SOURCE
#undef voxshift_realtime_observer

juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter();
static void require(bool condition, const char* message) { if (!condition) throw std::runtime_error(message); }

// Match the adapter's optional native capability without requiring newer APIs
// from frozen processor sources used by the same comparison tests.
template<class T, class = void> struct AdaptiveLatencySupport : std::false_type {};
template<class T> struct AdaptiveLatencySupport<T, std::void_t<
    decltype(T::supportsAdaptiveLatency()), decltype(std::declval<const T&>().appliedLatencySamples())>>
    : std::bool_constant<T::supportsAdaptiveLatency()> {};

// Frozen processor overrides retain their original preparation contract. The
// canonical processor explicitly prepares the host layout before processing.
template<class T, class = void> struct MonoPreparationSupport : std::false_type {};
template<class T> struct MonoPreparationSupport<T, std::void_t<
    decltype(std::declval<T&>().prepareForChannels(48000.,128,1u)),
    decltype(std::declval<const T&>().processingChannels())>> : std::true_type {};
template<class T> static void prepareNativeLayout(T& source,double rate,int block,unsigned channels) {
    if constexpr(MonoPreparationSupport<T>::value) {
        source.prepareForChannels(rate,block,channels);
        require(source.processingChannels()==channels,"Canonical native processing layout differs from host bus");
    } else source.prepare(rate,block);
}

template<class T> static void checkMonoContractIds(const T& source) {
    if constexpr(MonoPreparationSupport<T>::value) {
        const std::array<const char*,14> ids{{"output","pitch","formant","link","mode","drive","mix","bypass",
            "meter_left","meter_right","preset","clip_left","clip_right","live"}};
        require(source.numParams()==14&&source.numPrograms()==7,"Mono support changed the native control/program count");
        for(size_t n=0;n<ids.size();++n)require(source.param(int(n)).id==ids[n],"Mono support changed native parameter order");
        require(source.info().numInputs==2&&source.info().numOutputs==2,"Native MPC stereo registration changed");
    }
}

static void checkLayoutTransitions() {
    auto processor=std::unique_ptr<juce::AudioProcessor>(createPluginFilter());
    auto native=std::make_unique<VoxShift>();
    require(processor->getTotalNumInputChannels()==2&&processor->getTotalNumOutputChannels()==2,
        "New VST3 instances must retain the established stereo default");
    // The host owns layout. State restores and audio pointers must not create
    // a hidden fold-down or reuse the previous right-channel DSP history.
    for(int channels:{1,2,1}) {
        auto layout=processor->getBusesLayout();
        layout.inputBuses.set(0,juce::AudioChannelSet::canonicalChannelSet(channels));
        layout.outputBuses.set(0,juce::AudioChannelSet::canonicalChannelSet(channels));
        require(processor->setBusesLayout(layout),"Host layout transition rejected");
        processor->setCurrentProgram(1);native->setProgram(1);
        processor->setRateAndBufferSizeDetails(48000,128);processor->prepareToPlay(48000,128);
        prepareNativeLayout(*native,48000,128,unsigned(channels));
        juce::MemoryBlock state;processor->getStateInformation(state);
        processor->setStateInformation(state.getData(),int(state.getSize()));
        juce::AudioBuffer<float> audio(channels,128);juce::MidiBuffer midi;
        std::array<std::array<float,128>,2> expected{};
        double energy=0.;
        for(int cursor=0;cursor<8192;cursor+=128) {
            for(int ch=0;ch<channels;++ch)for(int sample=0;sample<128;++sample) {
                const float value=float(.13*std::sin((cursor+sample)*.071))*(ch==1?-1.f:1.f);
                audio.setSample(ch,sample,value);expected[size_t(ch)][size_t(sample)]=value;
            }
            const float* inputs[]{expected[0].data(),channels==2?expected[1].data():nullptr};
            float* outputs[]{expected[0].data(),channels==2?expected[1].data():nullptr};
            mpc::ProcessContext ctx;ctx.inputs=inputs;ctx.outputs=outputs;ctx.numInputs=channels;ctx.numOutputs=channels;
            ctx.numFrames=128;ctx.sampleRate=48000;
            {mpc::ScopedDenormalsOff noDenormals;native->process(ctx);}
            processor->processBlock(audio,midi);
            for(int ch=0;ch<channels;++ch)for(int sample=0;sample<128;++sample) {
                require(std::isfinite(audio.getSample(ch,sample)),"Nonfinite layout-transition output");
                require(std::memcmp(audio.getReadPointer(ch)+sample,expected[size_t(ch)].data()+sample,sizeof(float))==0,
                    "Mono/stereo transition or state recall differs from fresh canonical layout");
                energy+=double(audio.getSample(ch,sample))*audio.getSample(ch,sample);
            }
        }
        require(energy>1.e-8,"Layout transition suppressed an audible synthetic source");
        processor->releaseResources();
    }
    std::cout<<"PASS explicit mono/stereo/mono preparation and state recall with separate stereo antiphase input\n";
}

class ProgramChangeRecorder final : public juce::AudioProcessorListener {
public:
    explicit ProgramChangeRecorder(juce::AudioProcessor& source) : processor(source) { processor.addListener(this); }
    ~ProgramChangeRecorder() override { processor.removeListener(this); }
    void audioProcessorParameterChanged(juce::AudioProcessor*, int, float) override {}
    void audioProcessorChanged(juce::AudioProcessor* source, const ChangeDetails& details) override {
        if (!details.programChanged) return;
        messageThreadOnly = messageThreadOnly && juce::MessageManager::getInstance()->isThisTheMessageThread();
        programs.push_back(source->getCurrentProgram());
    }
    bool messageThreadOnly = true;
    std::vector<int> programs;
private:
    juce::AudioProcessor& processor;
};

static void dispatchTimers() {
    juce::Thread::sleep(40);
    juce::Timer::callPendingTimersSynchronously();
}

template <typename Dispatch>
static void waitForProgramNotifications(ProgramChangeRecorder& changes,
                                        const std::vector<int>& expected,
                                        Dispatch&& dispatch,
                                        const char* context) {
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(1);
    auto describe = [](const std::vector<int>& values) {
        std::string result = "[";
        for (size_t i = 0; i < values.size(); ++i) {
            if (i != 0) result += ",";
            result += std::to_string(values[i]);
        }
        return result + "]";
    };
    auto fail = [&](const char* reason) {
        throw std::runtime_error(std::string(context) + ": " + reason
            + "; expected=" + describe(expected) + "; observed=" + describe(changes.programs)
            + "; messageThreadOnly=" + (changes.messageThreadOnly ? "true" : "false"));
    };
    auto complete = [&] {
        if (!changes.messageThreadOnly) fail("notification arrived outside the message thread");
        if (changes.programs.size() > expected.size()
            || !std::equal(changes.programs.begin(), changes.programs.end(), expected.begin()))
            fail("unexpected program notification sequence");
        return changes.programs == expected;
    };
    // JUCE's pending-timer call does not advance countdowns; its background
    // TimerThread must run too. Observe delivery instead of assuming that a
    // fixed number of native-loop passes made the 30 Hz timer ready.
    while (!complete()) {
        if (std::chrono::steady_clock::now() >= deadline) fail("one-second notification deadline expired");
        juce::Thread::yield();
        dispatch();
        const bool delivered = complete(); // Reject wrong-thread/extra events before considering timeout.
        if (std::chrono::steady_clock::now() >= deadline) fail("one-second notification deadline expired");
        if (delivered) return;
    }
}

static std::vector<uint8_t> legacyChunk(const VoxShift& schema,float pitch,float formant,int extraVersion,float offset=0){
    std::vector<uint8_t> chunk{'M','P','C','P'};
    auto u32=[&](uint32_t value){for(int i=0;i<4;++i)chunk.push_back(uint8_t(value>>(8*i)));};
    auto f32=[&](float value){uint32_t bits;std::memcpy(&bits,&value,4);u32(bits);};
    const std::array<float,11> values{0,pitch,formant,1,0,0,100,0,0,0,6};
    u32(2);u32(extraVersion?11:8);
    for(int i=0;i<(extraVersion?11:8);++i){
        const auto& parameter=schema.param(i);
        const float normalized=parameter.toNormalised(values[static_cast<size_t>(i)]);
        chunk.push_back(uint8_t(parameter.id.size()));chunk.insert(chunk.end(),parameter.id.begin(),parameter.id.end());
        f32(parameter.toPlain(normalized));f32(normalized);
    }
    u32(extraVersion>=2?6:extraVersion?2:0);
    if(extraVersion){chunk.push_back(uint8_t(extraVersion));chunk.push_back(6);if(extraVersion>=2)f32(offset);}
    return chunk;
}
static void checkLegacyState(){
    for(int extraVersion:{0,1,2})for(const auto pair:std::array<std::array<float,2>,5>{{{{-5,0}},{{6,3}},{{12,12}},{{-12,-12}},{{12,-12}}}}){
        auto loadedOwner = std::make_unique<VoxShift>();
        auto& loaded = *loadedOwner;
        loaded.setProgram(3);
        const float pitch=loaded.param(1).toPlain(loaded.param(1).toNormalised(pair[0]));
        const float oldFormant=loaded.param(2).toPlain(loaded.param(2).toNormalised(pair[1]));
        const float oldVisible=extraVersion==2?vox::bound(pitch+oldFormant,-12,12):oldFormant;
        const auto chunk=legacyChunk(loaded,pitch,oldVisible,extraVersion,oldFormant);
        require(loaded.internalLoadState(chunk.data(),chunk.size()),"Legacy MPC state rejected");
        require(loaded.getNormalised(2)==loaded.getNormalised(1),"Legacy linked knobs are not equal");
        require(loaded.linkedEngineOffset()==oldFormant,"Legacy exact engine offset lost");
        require(loaded.currentProgram()==(extraVersion?6:3),"Legacy preset metadata changed");
        loaded.setNormalised(3,1);
        loaded.setNormalised(1,loaded.getNormalised(1));loaded.setNormalised(2,loaded.getNormalised(2));
        require(loaded.linkedEngineOffset()==oldFormant,"Repeated Link-on delivery discarded legacy overflow");
        const std::vector<uint8_t> saved=loaded.internalSaveState();
        auto restoredOwner = std::make_unique<VoxShift>();
        auto& restored = *restoredOwner;
        require(restored.internalLoadState(saved.data(),saved.size()),"Current MPC state rejected");
        require(restored.getNormalised(1)==loaded.getNormalised(1)&&restored.getNormalised(2)==loaded.getNormalised(2)
            &&restored.linkedEngineOffset()==oldFormant,"Current native state lost migrated target");
        std::vector<uint8_t> extra;restored.saveExtraState(extra);
        require(restored.numParams()>13 ? extra.size()==7&&extra[0]==4 : extra.size()==6&&extra[0]==3,"Native extra-state schema version wrong");
#if VOXSHIFT_DEFAULT_PROCESSOR
        vox::Controls expected;
        expected.pitch=pitch;expected.formant=oldFormant;expected.link=true;
        expected.gain=std::pow(10.f,loaded.get(0)/20);
        vox::Engine original;original.prepare(48000);original.reset(expected);
#endif
        loaded.prepare(48000,128);
        for(int cursor=0;cursor<8192;cursor+=128){
            std::array<float,128> left{},right{},sourceLeft{},sourceRight{};
            for(int i=0;i<128;++i){sourceLeft[size_t(i)]=left[size_t(i)]=float(.17*std::sin((cursor+i)*.071));sourceRight[size_t(i)]=right[size_t(i)]=float(.11*std::cos((cursor+i)*.133));}
            const float* input[]{left.data(),right.data()};float* output[]{left.data(),right.data()};
            mpc::ProcessContext context;context.inputs=input;context.outputs=output;context.numInputs=2;context.numOutputs=2;context.numFrames=128;context.sampleRate=48000;
            mpc::ScopedDenormalsOff noDenormals;loaded.process(context);
#if VOXSHIFT_DEFAULT_PROCESSOR
            for(int i=0;i<128;++i){float l,r;original.tick(sourceLeft[size_t(i)],sourceRight[size_t(i)],l,r,expected);
                require(std::memcmp(&l,&left[size_t(i)],4)==0&&std::memcmp(&r,&right[size_t(i)],4)==0,"Legacy migrated audio differs from original additive-engine controls");}
#else
            for(int i=0;i<128;++i)require(std::isfinite(left[size_t(i)])&&std::isfinite(right[size_t(i)]),"Nonfinite selected-processor legacy-state output");
#endif
        }
        restored.setNormalised(1,.875f);
        require(restored.getNormalised(1)==.875f&&restored.getNormalised(2)==.875f
            &&restored.linkedEngineOffset()==0&&restored.linkedFormantTarget()==9,
            "First linked Pitch move did not adopt equal-value Link and clear legacy offset");
        restored.setNormalised(2,.125f);
        require(restored.getNormalised(1)==.125f&&restored.getNormalised(2)==.125f,
                "Linked Formant move did not adopt equal-value Link");
        auto toggledOwner = std::make_unique<VoxShift>();
        auto& toggled = *toggledOwner;
        require(toggled.internalLoadState(saved.data(),saved.size()),"Saved legacy state rejected");
        const float before=toggled.getNormalised(1);toggled.setNormalised(3,0);
        require(toggled.linkedEngineOffset()==0&&toggled.getNormalised(1)==before&&toggled.getNormalised(2)==before,
                "Explicit unlink changed positions or retained legacy offset");
        toggled.setNormalised(2,.312345f);toggled.setNormalised(3,1);
        require(toggled.getNormalised(1)==before&&toggled.getNormalised(2)==before&&toggled.linkedEngineOffset()==0,
                "Relink did not snap Formant to Pitch");
    }
}

int main(int argc, char** argv) {
    juce::ScopedJuceInitialiser_GUI juce;
    try {
        auto processor = std::unique_ptr<juce::AudioProcessor>(createPluginFilter());
        require(processor->getName() == "VoxShift", "Wrong product name");
        require(processor->getNumPrograms() == 7, "Seven factory programs required");
        VoxShift native;
        checkMonoContractIds(native);
        require(processor->getParameters().size() == (native.numParams()>13 ? 9 : 8), "Stable sound controls plus optional Live required");
        require(processor->getLatencySamples()==native.info().latencySamples,"Constructor latency differs from selected native processor");
#if VOXSHIFT_DEFAULT_PROCESSOR
        require(native.info().latencySamples==2048,"Changed default Studio constructor latency");
        require(AdaptiveLatencySupport<VoxShift>::value,"Default Studio processor must support adaptive latency");
#endif
        for (int i = 0; i < 8; ++i) {
            auto* parameter = dynamic_cast<juce::AudioProcessorParameterWithID*>(processor->getParameters()[i]);
            require(parameter != nullptr && parameter->paramID == juce::String(native.param(i).id), "Native/VST3 parameter IDs differ");
        }
        for (int program = 0; program < 7; ++program) {
            native.setProgram(program); processor->setCurrentProgram(program);
            require(processor->getProgramName(program) == native.programName(program), "Factory program name differs");
            for (int i = 0; i < 8; ++i)
                require(processor->getParameters()[i]->getValue() == native.getNormalised(i), "Factory values differ");
        }
        checkLegacyState();
#if VOXSHIFT_DEFAULT_PROCESSOR
        std::cout << "PASS 15 legacy no-extra/v1/v2 native states: equal visible knobs, exact static sound, v3 recall and first-move adoption\n";
#else
        std::cout << "PASS 15 selected-processor legacy native state/control cohorts; Studio-only internal-engine sound oracle is not applicable to the explicit processor source\n";
#endif
        if (native.numParams() > 13) {
            auto liveProcessor = std::unique_ptr<juce::AudioProcessor>(createPluginFilter());
            require(liveProcessor->getParameters()[8]->getValue()==0,"Live must default off");
            liveProcessor->setRateAndBufferSizeDetails(48000,128);
            liveProcessor->prepareToPlay(48000,128);
            juce::AudioBuffer<float> quiet(2,128); quiet.clear();
            juce::MidiBuffer midi;
            auto waitForLatency = [&](int samples) {
                const auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(1);
                while (liveProcessor->getLatencySamples()!=samples && std::chrono::steady_clock::now()<deadline)
                    dispatchTimers();
                require(liveProcessor->getLatencySamples()==samples,"Live route latency notification timed out");
            };
            liveProcessor->getParameters()[8]->setValueNotifyingHost(1);
            for (int block=0;block<128;++block) {quiet.clear();liveProcessor->processBlock(quiet,midi);}
            dispatchTimers();
#if VOXSHIFT_STUDIO_RENDERER
            waitForLatency(0);
#if VOXSHIFT_RUNTIME_LIVE_ENGINE
            // Live is an engine selector at shifted targets too, rather than
            // the historical neutral-only direct-monitoring special case.
            for(float pitch:{0.f,1.f})for(float formant:{0.f,1.f})for(float mode:{0.f,.5f,1.f}){
                liveProcessor->getParameters()[1]->setValueNotifyingHost(pitch);
                liveProcessor->getParameters()[2]->setValueNotifyingHost(formant);
                liveProcessor->getParameters()[4]->setValueNotifyingHost(mode);
                quiet.clear();liveProcessor->processBlock(quiet,midi);
                dispatchTimers();waitForLatency(0);
            }
#endif
#endif
            juce::MemoryBlock liveState;liveProcessor->getStateInformation(liveState);
            liveProcessor->getParameters()[8]->setValueNotifyingHost(0);
            for (int block=0;block<128;++block) {quiet.clear();liveProcessor->processBlock(quiet,midi);}
            dispatchTimers();
            waitForLatency(native.info().latencySamples);
            liveProcessor->setStateInformation(liveState.getData(),int(liveState.getSize()));
            require(liveProcessor->getParameters()[8]->getValue()==1,"Live state was not recalled");
            liveProcessor->setCurrentProgram(1);
            require(liveProcessor->getParameters()[8]->getValue()==1,"Sound preset changed Live choice");
            for (int oldVersion : {1,2,3}) {
                auto xml=juce::AudioProcessor::getXmlFromBinary(liveState.getData(),int(liveState.getSize()));
                xml->setAttribute("version",oldVersion);xml->removeAttribute("live");
                juce::MemoryBlock oldState;juce::AudioProcessor::copyXmlToBinary(*xml,oldState);
                liveProcessor->getParameters()[8]->setValueNotifyingHost(1);
                liveProcessor->setStateInformation(oldState.getData(),int(oldState.getSize()));
                require(liveProcessor->getParameters()[8]->getValue()==0,"Old project did not restore Live off");
            }
        }
        processor->setCurrentProgram(4);
        processor->getParameters()[0]->setValueNotifyingHost(.2712345f);
        processor->getParameters()[2]->setValueNotifyingHost(.713579f);
        processor->getParameters()[6]->setValueNotifyingHost(.424242f);
        std::array<float, 8> saved{};
        for (size_t i = 0; i < saved.size(); ++i) saved[i] = processor->getParameters()[static_cast<int>(i)]->getValue();
        juce::MemoryBlock state;
        processor->getStateInformation(state);
        processor->setCurrentProgram(0);
        processor->setStateInformation(state.getData(), static_cast<int>(state.getSize()));
        require(processor->getCurrentProgram() == 4, "State lost selected program");
        for (size_t i = 0; i < saved.size(); ++i)
            require(processor->getParameters()[static_cast<int>(i)]->getValue() == saved[i], "State lost an edited Float control");
        const char invalid[] = "invalid state";
        processor->setStateInformation(invalid, sizeof invalid);
        for (size_t i = 0; i < saved.size(); ++i)
            require(processor->getParameters()[static_cast<int>(i)]->getValue() == saved[i], "Invalid state partially changed controls");
        processor->setStateInformation(nullptr, 100);
        for (const auto* parameter : processor->getParameters())
            require(parameter->getText(parameter->getValue(), 0).isNotEmpty(), "Unlimited parameter text is blank");
        for (const char* malformed : {"", "not-a-number", "nan", "inf", "1.01", "-0.01", "0.2junk", "1e-9999"}) {
            auto invalidXml = juce::AudioProcessor::getXmlFromBinary(state.getData(), static_cast<int>(state.getSize()));
            invalidXml->setAttribute("mix", malformed);
            juce::MemoryBlock invalidState;
            juce::AudioProcessor::copyXmlToBinary(*invalidXml, invalidState);
            processor->setStateInformation(invalidState.getData(), static_cast<int>(invalidState.getSize()));
            for (size_t i = 0; i < saved.size(); ++i)
                require(processor->getParameters()[static_cast<int>(i)]->getValue() == saved[i],
                        "Malformed normalized state partially changed controls");
        }
        std::cout << "PASS IDs, all factory programs, edited-state roundtrip and invalid-state rejection\n";

        dispatchTimers(); // Drain earlier changes before observing this transaction.
        {
            ProgramChangeRecorder changes(*processor);
            processor->setCurrentProgram(2);
            processor->getParameters()[6]->setValueNotifyingHost(.372819f);
            juce::MemoryBlock edited;
            processor->getStateInformation(edited);
            require(changes.programs.empty(), "Program notification escaped the message-thread timer");
            waitForProgramNotifications(changes, {2}, dispatchTimers, "Program selection");
            require(changes.programs == std::vector<int>{2} && changes.messageThreadOnly,
                    "Program selection did not notify the host on the message thread");
            juce::MemoryBlock after;
            processor->getStateInformation(after);
            require(after == edited, "Program notification reloaded an edited preset");
            processor->getParameters()[6]->setValueNotifyingHost(.424242f);
            dispatchTimers();
            require(changes.programs.size() == 1, "Scalar edit incorrectly notified a program change");
            processor->setStateInformation(state.getData(), static_cast<int>(state.getSize()));
            require(changes.programs.size() == 1, "State restore notified the host synchronously");
            waitForProgramNotifications(changes, {2, 4}, dispatchTimers, "State restore");
            require(changes.programs == std::vector<int>({2, 4}) && changes.messageThreadOnly,
                    "State restore did not notify the selected program");
            processor->getStateInformation(after);
            require(after == state, "Program feedback changed an edited restored state");
        }
        std::cout << "PASS deferred message-thread program/state notifications preserve edited settings\n";

        for(const auto counts:std::array<std::array<int,2>,3>{{{{1,2}},{{2,1}},{{3,3}}}}) {
            auto rejected=processor->getBusesLayout();
            rejected.inputBuses.set(0,juce::AudioChannelSet::canonicalChannelSet(counts[0]));
            rejected.outputBuses.set(0,juce::AudioChannelSet::canonicalChannelSet(counts[1]));
            require(!processor->checkBusesLayoutSupported(rejected),"Unsupported or mismatched bus layout accepted");
        }

        int comparisons = 0;
        for (int channels : {1, 2}) for (int rate : {8000, 44100, 48000, 96000, 192000}) for (int block : {1, 37, 128, 511}) {
            auto layout = processor->getBusesLayout();
            layout.inputBuses.set(0, juce::AudioChannelSet::canonicalChannelSet(channels));
            layout.outputBuses.set(0, juce::AudioChannelSet::canonicalChannelSet(channels));
            require(processor->setBusesLayout(layout), "Mono/stereo bus rejected");
            for (int program : {0, 1, 4, 5, 6}) {
                processor->setCurrentProgram(program); native.setProgram(program);
                processor->setRateAndBufferSizeDetails(rate, block); processor->prepareToPlay(rate, block);
                prepareNativeLayout(native,rate,block,unsigned(channels));
                require(processor->getLatencySamples() == native.info().latencySamples, "Latency differs from selected native processor");
#if VOXSHIFT_DEFAULT_PROCESSOR
                require(processor->getLatencySamples() == 2048, "Changed default Studio declared latency");
#endif
                require(processor->getTailLengthSeconds()>=native.info().tailSamples/double(rate),"VST3 tail shorter than selected native tail");
                juce::AudioBuffer<float> audio(channels, block);
                std::array<std::vector<float>, 2> expected;
                for (auto& channel : expected) channel.resize(static_cast<size_t>(block));
                juce::MidiBuffer midi;
                for (int cursor = 0; cursor < 12288; cursor += block) {
                    const int frames = juce::jmin(block, 12288-cursor);
                    audio.setSize(channels, frames, false, false, true);
                    for (int channel = 0; channel < channels; ++channel)
                        for (int frame = 0; frame < frames; ++frame) {
                            const float value = cursor > 8192 ? 0.0f : static_cast<float>(.17*std::sin((cursor+frame)*.071*(channel+1))+.05*std::cos((cursor+frame)*.133));
                            audio.setSample(channel, frame, value); expected[static_cast<size_t>(channel)][static_cast<size_t>(frame)] = value;
                        }
                    if (cursor == 0) {
                        audio.setSample(0, 0, std::numeric_limits<float>::quiet_NaN());
                        expected[0][0] = std::numeric_limits<float>::quiet_NaN();
                    }
                    std::array<const float*, 2> input{expected[0].data(), channels == 2 ? expected[1].data() : nullptr};
                    std::array<float*, 2> output{expected[0].data(), channels == 2 ? expected[1].data() : nullptr};
                    mpc::ProcessContext context; context.inputs=input.data(); context.outputs=output.data();
                    context.numInputs=channels; context.numOutputs=channels; context.numFrames=frames; context.sampleRate=rate;
                    { mpc::ScopedDenormalsOff noDenormals; native.process(context); }
                    processor->processBlock(audio, midi);
                    for (int channel = 0; channel < channels; ++channel)
                        for (int frame = 0; frame < frames; ++frame) {
                            require(std::isfinite(audio.getSample(channel, frame)), "Nonfinite output");
                            if (std::memcmp(audio.getReadPointer(channel)+frame, expected[static_cast<size_t>(channel)].data()+frame, sizeof(float)) != 0)
                                throw std::runtime_error("Audio differs from canonical MPC processor: rate="+std::to_string(rate)+" block="+std::to_string(block)+" program="+std::to_string(program));
                        }
                }
                ++comparisons;
            }
            processor->releaseResources();
        }
        std::cout << "PASS " << comparisons << " exact canonical/VST3-adapter audio cohorts, including latency, silence tails, nonfinite input and mono/stereo\n";
        checkLayoutTransitions();
        auto normalized = [&](int index) { return processor->getParameters()[index]->getValue(); };
        auto set = [&](int index, float value) { processor->getParameters()[index]->setValueNotifyingHost(value); };
        auto pair = [&](float pitch,float formant) {
            require(normalized(1)==pitch && normalized(2)==formant,"Linked visible pair/readback differs");
        };
        processor->setCurrentProgram(0);set(3,1);pair(.5f,.5f);
        set(1,.75f);pair(.75f,.75f);
        set(2,.625f);pair(.625f,.625f);
        set(3,0);set(1,.75f);set(2,.875f);set(3,1);pair(.75f,.75f);
        set(1,1);pair(1,1);
        set(2,0);pair(0,0);
        set(1,.2712345f);pair(.2712345f,.2712345f);
        set(2,.713579f);pair(.713579f,.713579f);
        set(3,0);pair(.713579f,.713579f);set(1,.5f);pair(.5f,.713579f);
        set(2,.375f);pair(.5f,.375f);
        std::cout << "PASS Link enable snap, exact bidirectional equality, full bounds and unchanged disable\n";

        {
            VoxShift rapidNative;
            rapidNative.setProgram(0);rapidNative.setNormalised(3,1);
            processor->setCurrentProgram(0);set(3,1);
            rapidNative.prepare(48000,511);
            processor->setRateAndBufferSizeDetails(48000,511);processor->prepareToPlay(48000,511);
            juce::AudioBuffer<float> audio(2,511);juce::MidiBuffer midi;
            std::array<std::array<float,511>,2> reference{};
            uint32_t sequence=0x2ac39d71u;
            auto nextValue=[&] {
                sequence^=sequence<<13;sequence^=sequence>>17;sequence^=sequence<<5;
                return float(sequence&0x00ffffffu)/16777215.0f;
            };
            int gestures=0,callbacks=0,cursor=0;
            auto gesture=[&](int primary,float requested) {
                rapidNative.setNormalised(primary,requested);set(primary,requested);
                require(rapidNative.getNormalised(1)==requested&&rapidNative.getNormalised(2)==requested,
                        "Rapid native Link gesture drifted from its absolute request");
                pair(requested,requested);
                require(rapidNative.linkedEngineOffset()==0,"Rapid linked gesture retained an engine offset");
                ++gestures;
            };
            // Both controls take a turn producing fast events, interleaved with
            // a slower opposing control. No timer is dispatched between them.
            for(int fast:{1,2})for(int event=0;event<4096;++event){
                gesture(fast,event%257==0?0.f:event%263==0?1.f:nextValue());
                if(event%19==0)gesture(3-fast,event%38==0?1.f:nextValue());
                const int frames=std::array<int,4>{1,37,128,511}[size_t(callbacks++%4)];
                audio.setSize(2,frames,false,false,true);
                for(int channel=0;channel<2;++channel)for(int sample=0;sample<frames;++sample){
                    const float value=float(.13*std::sin((cursor+sample)*.071*(channel+1)));
                    reference[size_t(channel)][size_t(sample)]=value;audio.setSample(channel,sample,value);
                }
                const float* input[]{reference[0].data(),reference[1].data()};
                float* output[]{reference[0].data(),reference[1].data()};
                mpc::ProcessContext context;context.inputs=input;context.outputs=output;
                context.numInputs=2;context.numOutputs=2;context.numFrames=frames;context.sampleRate=48000;
                {mpc::ScopedDenormalsOff noDenormals;rapidNative.process(context);}
                processor->processBlock(audio,midi);
                for(int channel=0;channel<2;++channel)
                    require(std::memcmp(audio.getReadPointer(channel),reference[size_t(channel)].data(),size_t(frames)*sizeof(float))==0,
                            "Rapid linked automation audio differs from canonical native processing");
                pair(rapidNative.getNormalised(1),rapidNative.getNormalised(1));
                cursor+=frames;
            }
            std::cout << "PASS " << gestures << " uneven-rate linked gestures with exact pair/readback and " << callbacks
                      << " exact audio callbacks at 1/37/128/511 frames, without timer dispatch\n";
        }

        auto linkedAudio = [&](bool linked,bool dark=false) {
            processor->setCurrentProgram(0);
            if(linked)set(3,1);
            set(1,.75f); // +6 st; linked gesture must also move Formant.
            if(!linked)set(2,dark?.5f:.75f);
            processor->setRateAndBufferSizeDetails(48000,128);processor->prepareToPlay(48000,128);
            juce::AudioBuffer<float> audio(2,128);juce::MidiBuffer midi;
            std::vector<float> result;result.reserve(32768);
            for(int cursor=0;cursor<32768;cursor+=128){
                for(int frame=0;frame<128;++frame){
                    const double t=double(cursor+frame)/48000;
                    const float value=float(.15*std::sin(2*3.141592653589793*220*t)
                        +.1*std::sin(2*3.141592653589793*660*t)+.06*std::sin(2*3.141592653589793*1320*t));
                    audio.setSample(0,frame,value);audio.setSample(1,frame,value);
                }
                processor->processBlock(audio,midi);
                result.insert(result.end(),audio.getReadPointer(0),audio.getReadPointer(0)+128);
            }
            return result;
        };
        const auto linked=linkedAudio(true), visible=linkedAudio(false), independent=linkedAudio(false,true);
        require(linked==visible,"Linked visible Formant was counted twice or drifted");
        require(linked!=independent,"Linked Formant movement did not affect audio");
        std::cout << "PASS linked visible pair audio equals independent same pair without double formant addition\n";

        processor->setCurrentProgram(1);set(7,0);
        processor->setRateAndBufferSizeDetails(48000,128);processor->prepareToPlay(48000,128);
        juce::AudioBuffer<float> bypassAudio(2,128);juce::MidiBuffer bypassMidi;
        bypassAudio.clear();processor->processBlockBypassed(bypassAudio,bypassMidi);
        require(normalized(7)==0,"Temporary host bypass changed saved Bypass control");
        processor->processBlock(bypassAudio,bypassMidi);
        require(normalized(7)==0,"Temporary host bypass latched on after normal processing");
        set(7,1);processor->processBlockBypassed(bypassAudio,bypassMidi);processor->processBlock(bypassAudio,bypassMidi);
        require(normalized(7)==1,"Temporary host bypass lost configured user Bypass");
        set(7,0);
        auto uninterrupted=std::unique_ptr<juce::AudioProcessor>(createPluginFilter());
        uninterrupted->setCurrentProgram(1);uninterrupted->setRateAndBufferSizeDetails(48000,128);uninterrupted->prepareToPlay(48000,128);
        processor->setCurrentProgram(1);processor->setRateAndBufferSizeDetails(48000,128);processor->prepareToPlay(48000,128);
        juce::AudioBuffer<float> referenceAudio(2,128);
        for(int cursor=0;cursor<32768;cursor+=128){
            for(int channel=0;channel<2;++channel)for(int sample=0;sample<128;++sample){
                const float value=float(.17*std::sin((cursor+sample)*.071*(channel+1)));
                referenceAudio.setSample(channel,sample,value);bypassAudio.setSample(channel,sample,value);
            }
            uninterrupted->processBlock(referenceAudio,bypassMidi);
            if(cursor>=4096&&cursor<8192)processor->processBlockBypassed(bypassAudio,bypassMidi);
            else processor->processBlock(bypassAudio,bypassMidi);
            require(normalized(7)==0,"Host bypass audio pass changed persistent Bypass");
            if(cursor>=28672)for(int channel=0;channel<2;++channel)
                require(std::memcmp(referenceAudio.getReadPointer(channel),bypassAudio.getReadPointer(channel),128*sizeof(float))==0,
                        "Wet audio did not resume exactly after temporary host bypass settled");
        }
        uninterrupted.reset();
        std::cout << "PASS host temporary bypass preserves Bypass and wet audio resumes exactly\n";

        for(int oldVersion:{1,2})for(const auto legacyPair:std::array<std::array<float,2>,5>{{{{-5,0}},{{6,3}},{{12,12}},{{-12,-12}},{{12,-12}}}}){
            processor->setCurrentProgram(0);
            juce::MemoryBlock oldState;processor->getStateInformation(oldState);
            auto oldXml=juce::AudioProcessor::getXmlFromBinary(oldState.getData(),int(oldState.getSize()));
            oldXml->setAttribute("version",oldVersion);
            const float pitch=native.param(1).toPlain(native.param(1).toNormalised(legacyPair[0]));
            const float offset=native.param(2).toPlain(native.param(2).toNormalised(legacyPair[1]));
            if(oldVersion==1)oldXml->removeAttribute("linkedOffset");
            else oldXml->setAttribute("linkedOffset",double(offset));
            oldXml->setAttribute("pitch",double(native.param(1).toNormalised(legacyPair[0])));
            const float oldVisible=oldVersion==1?offset:vox::bound(pitch+offset,-12,12);
            oldXml->setAttribute("formant",double(native.param(2).toNormalised(oldVisible)));
            oldXml->setAttribute("link",1.0);
            juce::AudioProcessor::copyXmlToBinary(*oldXml,oldState);
            processor->setStateInformation(oldState.getData(),int(oldState.getSize()));
            pair(native.param(1).toNormalised(legacyPair[0]),native.param(1).toNormalised(legacyPair[0]));
#if VOXSHIFT_DEFAULT_PROCESSOR
            vox::Controls expected;expected.pitch=pitch;expected.formant=offset;expected.link=true;
            expected.gain=std::pow(10.f,native.param(0).toPlain(normalized(0))/20);
            vox::Engine original;original.prepare(48000);original.reset(expected);
#endif
            processor->setRateAndBufferSizeDetails(48000,128);processor->prepareToPlay(48000,128);
            juce::AudioBuffer<float> audio(2,128);juce::MidiBuffer midi;
            for(int cursor=0;cursor<8192;cursor+=128){
                std::array<float,128> left{},right{};
                for(int sample=0;sample<128;++sample){
                    left[size_t(sample)]=float(.17*std::sin((cursor+sample)*.071));
                    right[size_t(sample)]=float(.11*std::cos((cursor+sample)*.133));
                    audio.setSample(0,sample,left[size_t(sample)]);audio.setSample(1,sample,right[size_t(sample)]);
                }
                mpc::ScopedDenormalsOff noDenormals;processor->processBlock(audio,midi);
#if VOXSHIFT_DEFAULT_PROCESSOR
                for(int sample=0;sample<128;++sample){float l,r;original.tick(left[size_t(sample)],right[size_t(sample)],l,r,expected);
                    require(std::memcmp(&l,audio.getReadPointer(0)+sample,4)==0&&std::memcmp(&r,audio.getReadPointer(1)+sample,4)==0,
                            "Legacy VST3 static audio differs from original additive-engine controls");}
#else
                for(int sample=0;sample<128;++sample)require(std::isfinite(audio.getSample(0,sample))&&std::isfinite(audio.getSample(1,sample)),"Nonfinite selected-processor legacy VST3 output");
#endif
            }
            juce::MemoryBlock currentState;processor->getStateInformation(currentState);
            auto currentXml=juce::AudioProcessor::getXmlFromBinary(currentState.getData(),int(currentState.getSize()));
            require(currentXml->getIntAttribute("version")==4&&float(currentXml->getDoubleAttribute("linkedOffset"))==offset,"Legacy VST3 linked offset not saved in schema3");
            const std::array<float,2> before{normalized(1),normalized(2)};
            processor->setCurrentProgram(2);processor->setStateInformation(currentState.getData(),int(currentState.getSize()));
            pair(before[0],before[1]);set(3,1);set(1,before[0]);set(2,before[1]);
            juce::MemoryBlock repeated;processor->getStateInformation(repeated);
            require(currentState==repeated,"Legacy VST3 recall or same-value host echoes changed exact state");
            set(1,.875f);pair(.875f,.875f);processor->getStateInformation(repeated);
            auto adopted=juce::AudioProcessor::getXmlFromBinary(repeated.getData(),int(repeated.getSize()));
            require(adopted->getDoubleAttribute("linkedOffset")==0,"Linked Pitch gesture retained legacy VST3 offset");
            processor->setStateInformation(currentState.getData(),int(currentState.getSize()));
            set(2,.125f);pair(.125f,.125f);processor->getStateInformation(repeated);
            adopted=juce::AudioProcessor::getXmlFromBinary(repeated.getData(),int(repeated.getSize()));
            require(adopted->getDoubleAttribute("linkedOffset")==0,"Linked Formant gesture retained legacy VST3 offset");
            auto unequal=juce::AudioProcessor::getXmlFromBinary(repeated.getData(),int(repeated.getSize()));
            unequal->setAttribute("formant",.75);juce::MemoryBlock invalidLinked;
            juce::AudioProcessor::copyXmlToBinary(*unequal,invalidLinked);
            processor->setStateInformation(invalidLinked.getData(),int(invalidLinked.getSize()));
            juce::MemoryBlock afterInvalid;processor->getStateInformation(afterInvalid);
            require(afterInvalid==repeated,"Unequal linked schema3 state was partially accepted");
        }
#if VOXSHIFT_DEFAULT_PROCESSOR
        std::cout << "PASS 10 legacy VST3 v1/v2 static audio cohorts, equal knobs, v3 recall, first-move adoption and unequal-v3 rejection\n";
#else
        std::cout << "PASS 10 selected-processor legacy VST3 control/state cohorts; Studio-only internal-engine sound oracle is not applicable to the explicit processor source\n";
#endif
#if JUCE_MAC
        processor->setCurrentProgram(0);
        auto editor = std::unique_ptr<juce::AudioProcessorEditor>(processor->createEditor());
        require(editor != nullptr, "Desktop editor missing");
        for (int child = 0; child < editor->getNumChildComponents(); ++child)
            if (auto* slider = dynamic_cast<juce::Slider*>(editor->getChildComponent(child)))
                require(slider->getTextFromValue(slider->getValue()).isNotEmpty(), "Editor numeric value is blank");
        auto button = [&](const juce::String& label) -> juce::TextButton& {
            for (int i = 0; i < editor->getNumChildComponents(); ++i)
                if (auto* candidate = dynamic_cast<juce::TextButton*>(editor->getChildComponent(i)))
                    if (candidate->getButtonText() == label) return *candidate;
            throw std::runtime_error("Missing editor button: " + label.toStdString());
        };
        // Actual JUCE button actions post to the message queue. A bounded native
        // run-loop pump is only used in this Mac GUI test, never in audio code.
        auto pump = [] {
            for (int pass = 0; pass < 3; ++pass) CFRunLoopRunInMode(kCFRunLoopDefaultMode, .02, false);
            juce::Timer::callPendingTimersSynchronously();
        };
        processor->getParameters()[1]->setValueNotifyingHost(.75f);
        processor->getParameters()[2]->setValueNotifyingHost(.375f);pump();
        button("LINK").setToggleState(true,juce::sendNotificationSync);
        require(button("LINK").getToggleState() && processor->getParameters()[3]->getValue() == 1.0f,
                "Link click did not set both the light and native control");
        pair(.75f,.75f);
        std::vector<juce::Slider*> visibleSliders;
        for(int child=0;child<editor->getNumChildComponents();++child)
            if(auto* slider=dynamic_cast<juce::Slider*>(editor->getChildComponent(child)))visibleSliders.push_back(slider);
        require(visibleSliders.size()==5,"Expected five desktop sliders");
        require(visibleSliders[0]->getValue()==6&&visibleSliders[1]->getValue()==6,"Link enable did not visibly snap Formant to Pitch");
        visibleSliders[0]->setValue(12,juce::sendNotificationSync);
        pair(1,1);
        require(visibleSliders[0]->getValue()==12&&visibleSliders[1]->getValue()==12,"Pitch gesture did not move both visible knobs to maximum");
        visibleSliders[1]->setValue(3,juce::sendNotificationSync);
        pair(.625f,.625f);
        require(visibleSliders[0]->getValue()==3&&visibleSliders[1]->getValue()==3,"Formant gesture did not move both visible knobs");
        {
            int gestures=0;
            auto move=[&](int primary,double requested) {
                visibleSliders[size_t(primary)]->setValue(requested,juce::sendNotificationSync);
                require(normalized(1)==normalized(2),"Rapid editor gesture left unequal canonical controls");
                auto* parameter=dynamic_cast<juce::RangedAudioParameter*>(processor->getParameters()[1]);
                require(parameter!=nullptr,"Missing ranged Pitch parameter");
                const double accepted=parameter->convertFrom0to1(normalized(1));
                require(visibleSliders[0]->getValue()==accepted&&visibleSliders[1]->getValue()==accepted,
                        "Linked editor peer lagged until a timer/event-loop refresh");
                ++gestures;
            };
            // These are real component/attachment callbacks. Assert immediately
            // after every event, without pumping timers or the native run loop.
            for(int fast:{0,1})for(int event=0;event<2048;++event){
                move(fast,event%127==0?-12:event%131==0?12:-11.912345+std::fmod(event*7.7312345,23.82469));
                if(event%23==0)move(1-fast,11.712345-std::fmod(event*3.7197531,23.42469));
            }
            std::cout << "PASS " << gestures << " rapid uneven editor slider gestures refresh both peers before timer dispatch\n";
        }
        button("LINK").triggerClick(); pump();
        require(!button("LINK").getToggleState() && processor->getParameters()[3]->getValue() == 0.0f,
                "Second Link click did not clear the light and native control");
        if (processor->getParameters().size() > 8) {
            auto& liveButton=button("LIVE");
            require(normalized(8)==0&&!liveButton.getToggleState(),"New instances must default to Offline");
            require(liveButton.isEnabled()==AdaptiveLatencySupport<VoxShift>::value,
                    "Live editor availability differs from the native latency capability");
            if constexpr (AdaptiveLatencySupport<VoxShift>::value) {
                liveButton.triggerClick(); pump();
                require(normalized(8)==1&&liveButton.getToggleState(),"Live switch did not enable adaptive mode");
                juce::MemoryBlock liveState;
                processor->getStateInformation(liveState);
                liveButton.triggerClick(); pump();
                require(normalized(8)==0&&!liveButton.getToggleState(),"Live switch did not return to Offline");
                processor->setStateInformation(liveState.getData(),int(liveState.getSize())); pump();
                require(normalized(8)==1&&liveButton.getToggleState(),"Project recall lost Live mode");
                set(8,0); pump();
            } else {
                // Rolling has no immediate-output latency-policy API. The
                // parameter's host/state compatibility is checked above;
                // clicking its disabled editor control must change neither.
                for (int attempt=0;attempt<2;++attempt) {
                    liveButton.triggerClick(); pump();
                    require(!liveButton.isEnabled()&&!liveButton.getToggleState()&&normalized(8)==0,
                            "Disabled Live switch changed the selected renderer's control state");
                }
                std::cout << "PASS unsupported adaptive latency keeps Live disabled and ignores editor clicks; host/state compatibility checked separately\n";
            }
        }
        button("BYPASS").triggerClick(); pump();
        require(button("BYPASS").getToggleState() && processor->getParameters()[7]->getValue() == 1.0f,
                "Bypass editor binding failed");
        button("BYPASS").triggerClick(); pump();
        require(!button("BYPASS").getToggleState() && processor->getParameters()[7]->getValue() == 0.0f,
                "Bypass second editor binding failed");
        const std::array<const char*, 3> modes{"TRANSPOSE", "QUANTIZE", "ROBOT"};
        for (int mode = 0; mode < 3; ++mode) {
            button(modes[static_cast<size_t>(mode)]).triggerClick(); pump();
            require(processor->getParameters()[4]->getValue() == mode * .5f, "Mode click did not reach audio control");
            for (int face = 0; face < 3; ++face)
                require(button(modes[static_cast<size_t>(face)]).getToggleState() == (face == mode),
                        "Mode faces do not follow selected mode");
        }
        pump();
        ProgramChangeRecorder editorPrograms(*processor);
        const int program = processor->getCurrentProgram();
        button(">").triggerClick(); pump();
        waitForProgramNotifications(editorPrograms, {(program + 1) % 7}, pump, "Next preset arrow");
        require(processor->getCurrentProgram() == (program + 1) % 7, "Next preset arrow failed");
        require(editorPrograms.programs == std::vector<int>{(program + 1) % 7}, "Next preset arrow did not notify host Program");
        button("<").triggerClick(); pump();
        waitForProgramNotifications(editorPrograms, {(program + 1) % 7, program}, pump, "Previous preset arrow");
        require(processor->getCurrentProgram() == program, "Previous preset arrow failed");
        require(editorPrograms.programs == std::vector<int>({(program + 1) % 7, program}), "Previous preset arrow did not notify host Program");
        juce::ComboBox* menu = nullptr;
        for (int child = 0; child < editor->getNumChildComponents(); ++child)
            if (auto* choice = dynamic_cast<juce::ComboBox*>(editor->getChildComponent(child))) menu = choice;
        require(menu != nullptr, "Missing preset menu");
        menu->setSelectedId(5, juce::sendNotificationSync);
        require(processor->getCurrentProgram() == 4, "Synchronous preset menu selection did not set Program 4");
        processor->getParameters()[6]->setValueNotifyingHost(.312345f);
        juce::MemoryBlock editedPreset, notifiedPreset;
        processor->getStateInformation(editedPreset);
        pump();
        waitForProgramNotifications(editorPrograms, {(program + 1) % 7, program, 4}, pump, "Preset menu");
        require(editorPrograms.programs == std::vector<int>({(program + 1) % 7, program, 4}) && editorPrograms.messageThreadOnly,
                "Preset menu did not notify host Program on the message thread");
        processor->getStateInformation(notifiedPreset);
        require(editedPreset == notifiedPreset, "Editor preset notification discarded an immediate edit");
        processor->setCurrentProgram(6); pump();
        require(button("LINK").getToggleState(), "Factory Link value did not update button face");
        if (argc > 1) {
            for (int child = 0; child < editor->getNumChildComponents(); ++child)
                if (auto* slider = dynamic_cast<juce::Slider*>(editor->getChildComponent(child)))
                    for (int nested = 0; nested < slider->getNumChildComponents(); ++nested)
                        if (auto* label = dynamic_cast<juce::Label*>(slider->getChildComponent(nested)))
                            require(label->getText().isNotEmpty(), "Actual editor numeric Label is blank");
            const auto path = juce::File::getCurrentWorkingDirectory().getChildFile(argv[1]);
            require(path.getParentDirectory().createDirectory().wasOk(), "Cannot create snapshot folder");
            juce::FileOutputStream stream(path);
            require(stream.openedOk(), "Cannot create snapshot output");
            require(stream.setPosition(0) && stream.truncate().wasOk(), "Cannot replace snapshot output");
            const auto image = editor->createComponentSnapshot(editor->getLocalBounds());
            require(juce::PNGImageFormat().writeImageToStream(image, stream), "Editor PNG write failed");
        }
        editor.reset();
        std::cout << "PASS actual JUCE editor Link/Bypass toggles, mode faces, preset arrows/menu and host program notifications\n";
#else
        juce::ignoreUnused(argc, argv);
        std::cout << "SKIP Mac editor interaction/snapshot check on this platform\n";
#endif
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "FAIL " << error.what() << '\n'; return 1;
    }
}
