// Worker41 DEFAULT-OFF standalone SDK component. No paced/performance mode.
// The existing SDK helper owns native ABI/host semantics; DSP Lab owns worker,
// queues, clocks and actual-thread observations. See PROSPECTIVE_PLAN.md.
#define main voxshift_existing_sdk_host_main
#include "../../../scripts/host-sim/host_sim.cpp"
#undef main
#include <dsp_lab/rt_bounded_worker.hpp>
#include <dsp_lab/runtime_profile.hpp>
#include <dsp_lab/runtime_thread_observation.hpp>
#include <array>
#include <cfenv>
#include <memory>
#include <optional>
#include <type_traits>
#if defined(__SSE__)
#include <xmmintrin.h>
#endif

namespace worker41 {
constexpr std::size_t frames = 128;
constexpr double rate = 44100.;
using Audio = std::array<std::array<float, frames>, 2>;
using Parameters = std::array<float, 13>;
using Stamp = dsp_lab::profile::Stamp;
struct Fp { int rounding{}; std::uint64_t control{}; bool control_valid{}; };
Fp fp() noexcept {
    Fp result{std::fegetround(), 0, false};
#if defined(__aarch64__)
    __asm__ __volatile__("mrs %0, fpcr" : "=r"(result.control));
    result.control_valid = true;
#elif defined(__SSE__)
    // MXCSR exception status bits are observations, not control state.
    result.control = _mm_getcsr() & ~std::uint64_t(63);
    result.control_valid = true;
#endif
    return result;
}
bool same_fp(Fp a, Fp b) noexcept {
    return a.rounding == FE_TONEAREST && b.rounding == FE_TONEAREST &&
        a.control_valid == b.control_valid && a.control == b.control;
}
enum class Command : std::uint32_t { init, audio, shutdown };
enum class ActionKind : std::uint32_t { parameter, program };
struct Action { ActionKind kind{}; std::uint32_t index{}; float normalized{}; };
struct Identity {
    std::uint64_t episode{}, configuration{}, job{}, source_frame{}, reset_generation{};
};
bool same_id(Identity a, Identity b) noexcept {
    return a.episode == b.episode && a.configuration == b.configuration &&
        a.job == b.job && a.source_frame == b.source_frame &&
        a.reset_generation == b.reset_generation;
}
struct Request {
    Command command{}; Identity id{}; std::uint32_t frame_count{}, action_count{};
    std::array<Action, 16> actions{}; Audio input{}; bool in_place{};
};
struct Response {
    Command command{}; Identity id{}; std::uint32_t frame_count{}, status{};
    std::array<float, 8> accepted_before{}; Parameters accepted_after{};
    Audio output{}; Stamp processor_begin{}, processor_end{};
    Fp fp_before{}, fp_after{};
    dsp_lab::profile::ThreadObservation thread_begin{}, thread_end{};
    bool sdk_closed{};
};
struct CallbackRow {
    std::size_t index{};
    std::int64_t expected_job = -1, submitted_job = -1;
    bool prefill{}, drain{}, delivered{};
};
static_assert(std::is_trivially_copyable_v<Request> && std::is_trivially_copyable_v<Response>);
static_assert(std::is_nothrow_default_constructible_v<Request> && std::is_nothrow_default_constructible_v<Response>);

struct SdkOwner {
    std::unique_ptr<Plug> plugin = std::make_unique<Plug>();
    Report report{}; bool open = false;
    SdkOwner() { report.print = false; }
    void initialize(const std::string& path, const std::array<float, 8>& controls) {
        // Complete helper reset occurs on the sole SDK owner, before load.
        // No controller touches g while a worker SDK instance is alive.
        plugin->path = path; g.sampleRate = rate; g.blockSize = int(frames);
        g.samplePos = 0; g.playing = true; g.verbose = false; g.tempo = 120;
        g.uid = 0; g.effect = nullptr; g.initialDelay.store(0); g.time = {};
        g.midiOutEvents = g.midiOutCalls = g.automateCalls = g.updateDisplayCalls = 0;
        g.ioChangedCalls.store(0); g.getTimeCalls = g.unknownCalls = 0; g.unknownOpcodes.clear();
        try {
            if (!mpcLoad(*plugin, report, rate, int(frames))) throw std::runtime_error("SDK load failed");
            open = true;
            auto* e = plugin->e;
            if (e->uniqueID != 0x467a6852 || e->numInputs != 2 || e->numOutputs != 2 ||
                e->numParams != 13 || e->numPrograms != 7) throw std::runtime_error("VoxShift ABI differs");
            disp(e, effSetProgram, 0, 0);
            for (int i = 0; i < 8; ++i) setParam(e, i, controls[std::size_t(i)]);
            mpcPrepare(*plugin, rate, int(frames));
            if (e->initialDelay != 0) throw std::runtime_error("Synchronous rolling zero queue required");
        } catch (...) { close(); throw; }
    }
    void close() noexcept {
        if (plugin->e) { mpcClose(*plugin); }
        else if (plugin->lib.handle) closeLibrary(plugin->lib);
        open = false;
    }
    void process(const Request& request, Response& response) {
        if (!open || request.frame_count != frames || request.action_count > request.actions.size())
            throw std::runtime_error("Invalid audio command");
        for (std::size_t i = 0; i < request.action_count; ++i) {
            const auto action = request.actions[i];
            if (action.kind == ActionKind::parameter && action.index < 8 &&
                std::isfinite(action.normalized) && action.normalized >= 0 && action.normalized <= 1)
                setParam(plugin->e, int(action.index), action.normalized);
            else if (action.kind == ActionKind::program && action.index < 7)
                disp(plugin->e, effSetProgram, 0, VstIntPtr(action.index));
            else throw std::runtime_error("Invalid ordered SDK action");
        }
        for (int i = 0; i < 8; ++i) response.accepted_before[std::size_t(i)] = getParam(plugin->e, i);
        // Own/copy both input channels before an in-place process can overwrite.
        Audio input = request.input;
        float* ins[]{input[0].data(), input[1].data()};
        float* outs[]{response.output[0].data(), response.output[1].data()};
        if (request.in_place) { outs[0] = ins[0]; outs[1] = ins[1]; }
        g.samplePos = double(request.id.source_frame);
        plugin->e->processReplacing(plugin->e, ins, outs, int(frames));
        if (request.in_place) response.output = input;
        for (int i = 0; i < 13; ++i) response.accepted_after[std::size_t(i)] = getParam(plugin->e, i);
        for (const auto& channel : response.output)
            for (const auto sample : channel) if (!std::isfinite(sample)) throw std::runtime_error("Nonfinite audio");
        if (plugin->e->initialDelay != 0) throw std::runtime_error("Underlying SDK delay changed");
    }
};

struct WorkerState {
    std::string library; std::array<float, 8> initial{}; Fp expected{};
    std::unique_ptr<SdkOwner> sdk{}; int inherited_rounding{}; bool fp_owned = false;
    // Test-only fault injection dependency. Never enabled in a positive run.
    struct Gate { std::atomic<bool> entered{false}, release{false}; };
    Gate* negative_gate = nullptr;
};
struct Processor {
    std::unique_ptr<WorkerState> state;
    bool operator()(const Request& request, Response& response) noexcept {
        response = {}; response.command = request.command; response.id = request.id;
        response.frame_count = request.frame_count;
        response.processor_begin = dsp_lab::profile::ThreadClock::now();
        response.thread_begin = dsp_lab::profile::observe_current_thread();
        try {
            if (request.command == Command::init) {
                if (state->sdk || state->fp_owned) throw std::runtime_error("Repeated Init");
                state->inherited_rounding = std::fegetround();
                if (std::fesetround(FE_TONEAREST)) throw std::runtime_error("Cannot own worker RNE");
                state->fp_owned = true;
                response.fp_before = fp();
                if (!same_fp(state->expected, response.fp_before)) throw std::runtime_error("Worker FP controls differ");
                state->sdk = std::make_unique<SdkOwner>();
                state->sdk->initialize(state->library, state->initial);
            } else if (request.command == Command::audio) {
                response.fp_before = fp();
                if (!state->sdk || !same_fp(state->expected, response.fp_before))
                    throw std::runtime_error("Worker audio before Init / FP mismatch");
                if (state->negative_gate) {
                    state->negative_gate->entered.store(true, std::memory_order_release);
                    while (!state->negative_gate->release.load(std::memory_order_acquire))
                        std::this_thread::sleep_for(std::chrono::microseconds(100));
                }
                state->sdk->process(request, response);
            } else if (request.command == Command::shutdown) {
                response.fp_before = fp();
                if (state->sdk) { state->sdk->close(); state->sdk.reset(); }
            } else throw std::runtime_error("Unknown command");
            response.fp_after = fp();
            if (!same_fp(state->expected, response.fp_after)) throw std::runtime_error("SDK changed worker FP controls");
        } catch (...) {
            response.status = 1;
            if (state->sdk) { state->sdk->close(); state->sdk.reset(); }
            response.fp_after = fp();
        }
        if (request.command == Command::shutdown || response.status) {
            if (state->fp_owned) { std::fesetround(state->inherited_rounding); state->fp_owned = false; }
        }
        response.sdk_closed = !state->sdk;
        response.thread_end = dsp_lab::profile::observe_current_thread();
        response.processor_end = dsp_lab::profile::ThreadClock::now();
        return true; // Errors still publish an explicit failed response.
    }
};
using Worker = dsp_lab::rt::BoundedWorker<Request, Response, Processor, 1, 1>;

// CONTROL/ORACLE ONLY. Never called from a simulated audio callback. This
// consumes the response into one staging value; it is no RT readiness proof.
Response oracle_receive(Worker& worker) {
    Response result{};
    const auto limit = std::chrono::steady_clock::now() + std::chrono::seconds(30);
    while (worker.tryReceive(result) == Worker::ReceiveResult::empty) {
        if (std::chrono::steady_clock::now() >= limit) throw std::runtime_error("Oracle receive watchdog");
        std::this_thread::sleep_for(std::chrono::microseconds(100));
    }
    return result;
}
bool valid_audio(const Response& response, const Request& expected) noexcept {
    if (response.command != Command::audio || response.status || response.frame_count != frames ||
        !same_id(response.id, expected.id)) return false;
    for (const auto& channel : response.output)
        for (const auto sample : channel) if (!std::isfinite(sample)) return false;
    for (const auto value : response.accepted_after) if (!std::isfinite(value)) return false;
    return true;
}
void add_parameter(Request& request, unsigned index, float value) {
    if (request.action_count >= request.actions.size()) throw std::runtime_error("Action capacity exceeded");
    request.actions[request.action_count++] = {ActionKind::parameter, index, value};
}
void actions(Request& request, bool replay, const std::array<float, 8>& initial) {
    if (!replay) return;
    switch (request.id.job) {
    case 16: add_parameter(request, 3, 1); add_parameter(request, 2, .625f); add_parameter(request, 3, 0); break;
    case 32: add_parameter(request, 1, .75f); add_parameter(request, 2, .25f); break;
    case 48: add_parameter(request, 5, .2f); add_parameter(request, 6, .6f); break;
    case 64: add_parameter(request, 7, 1); break;
    case 80: add_parameter(request, 7, 0); break;
    case 96:
        request.actions[request.action_count++] = {ActionKind::program, 2, 0};
        for (unsigned i = 0; i < initial.size(); ++i) add_parameter(request, i, initial[i]);
        break;
    default: break;
    }
}
void write_fp(std::ostream& out, Fp value) {
    out << "{\"rounding\":" << value.rounding << ",\"control_valid\":" << (value.control_valid ? "true" : "false")
        << ",\"control\":" << value.control << '}';
}
void write_stamp(std::ostream& out, Stamp value) {
    out << "{\"wall_ns\":" << value.wall << ",\"thread_cpu_ns\":" << value.cpu
        << ",\"wall_valid\":" << (value.wallValid ? "true" : "false")
        << ",\"thread_cpu_valid\":" << (value.cpuValid ? "true" : "false") << '}';
}
template<std::size_t N> void write_values(std::ostream& out, const std::array<float, N>& values) {
    out << '[';
    for (std::size_t i = 0; i < N; ++i) { if (i) out << ','; out << double(values[i]); }
    out << ']';
}
void write_row(std::ostream& out, const Response& response, bool controls_exact, bool pcm_exact) {
    out << "{\"command\":" << unsigned(response.command) << ",\"sdk_closed\":" << (response.sdk_closed ? "true" : "false")
        << ",\"job\":" << response.id.job << ",\"source_frame\":" << response.id.source_frame
        << ",\"episode\":" << response.id.episode << ",\"configuration\":" << response.id.configuration
        << ",\"reset_action_generation\":" << response.id.reset_generation
        << ",\"actual_engine_reset_epoch\":null,\"frames\":" << response.frame_count
        << ",\"status\":" << response.status << ",\"controls_exact\":" << (controls_exact ? "true" : "false")
        << ",\"pcm_exact\":" << (pcm_exact ? "true" : "false") << ",\"accepted_before\":";
    write_values(out, response.accepted_before); out << ",\"accepted_after\":"; write_values(out, response.accepted_after);
    out << ",\"fp_before\":"; write_fp(out, response.fp_before); out << ",\"fp_after\":"; write_fp(out, response.fp_after);
    out << ",\"processor_begin\":"; write_stamp(out, response.processor_begin); out << ",\"processor_end\":"; write_stamp(out, response.processor_end);
    out << ",\"thread_begin\":"; dsp_lab::profile::write_thread_observation_json(out, response.thread_begin);
    out << ",\"thread_end\":"; dsp_lab::profile::write_thread_observation_json(out, response.thread_end);
    out << ",\"publication_time\":null,\"publication_to_receive_slack\":null}";
}
} // namespace worker41

int main(int argc, char** argv) {
    using namespace worker41;
    std::string metadata; std::unique_ptr<Worker> worker; bool running = false, credit = false;
    std::optional<Command> pending;
    bool ownership_unresolved = false, owner_closed = true;
    std::vector<std::string> teardown_errors;
    std::string failure; std::vector<Response> rows; std::vector<bool> controls_equal, pcm_equal;
    std::vector<CallbackRow> callbacks;
    std::size_t missing = 0, wrong = 0, input_failures = 0, expected_jobs = 0;
    bool alias = false, replay = false, empty_rejected = false, wrong_rejected = false;
    bool gated_empty_rejected = false;
    Response init_response{}, shutdown_response{};
    Response negative_init{}, negative_audio{}, negative_shutdown{};
    Worker::Statistics negative_statistics{};
    Fp caller_before = fp(), caller_after{};
    std::vector<float> delayed;
    try {
        if (argc != 8) throw std::invalid_argument("LIB META PITCH FORMANT IN_PLACE REPLAY ORACLE_ONLY");
        metadata = argv[2]; alias = std::stoi(argv[5]) != 0; replay = std::stoi(argv[6]) != 0;
        if (std::string(argv[7]) != "ORACLE_ONLY") throw std::invalid_argument("Only unpaced functional oracle is available");
        if (caller_before.rounding != FE_TONEAREST) throw std::runtime_error("Caller RNE required");
        std::array<float, 8> physical{0, std::stof(argv[3]), std::stof(argv[4]), 0, 0, 0, 100, 0};
        constexpr float lo[]{-24,-12,-12,0,0,0,0,0}, hi[]{12,12,12,1,2,100,100,1};
        std::array<float, 8> initial{};
        for (std::size_t i = 0; i < initial.size(); ++i) {
            initial[i] = (physical[i]-lo[i])/(hi[i]-lo[i]);
            if (!std::isfinite(initial[i]) || initial[i] < 0 || initial[i] > 1) throw std::invalid_argument("Physical controls out of range");
        }
        std::vector<float> input; std::array<float, 4096> incoming{};
        while (const auto n = std::fread(incoming.data(), sizeof(float), incoming.size(), stdin))
            input.insert(input.end(), incoming.begin(), incoming.begin()+std::ptrdiff_t(n));
        if (std::ferror(stdin) || input.size() < 4*frames || input.size()%(2*frames))
            throw std::invalid_argument("Whole stereo128 jobs plus explicit128 zero drain sentinel required");
        if (!std::all_of(input.end()-std::ptrdiff_t(2*frames), input.end(), [](float v){ return v == 0; }))
            throw std::invalid_argument("Last128 input frames are drain sentinel and must be zero");
        expected_jobs = input.size()/(2*frames)-1;
        auto requests = std::make_unique<std::vector<Request>>(expected_jobs);
        auto serial = std::make_unique<std::vector<Response>>(expected_jobs);
        rows.reserve(expected_jobs); controls_equal.reserve(expected_jobs); pcm_equal.reserve(expected_jobs);
        callbacks.reserve(expected_jobs+1);
        delayed.resize(input.size(), 0);
        std::uint64_t reset_generation = 0;
        for (std::size_t n = 0; n < expected_jobs; ++n) {
            auto& request = (*requests)[n]; request.command = Command::audio; request.frame_count = frames;
            if (replay && n == 96) ++reset_generation;
            request.id = {1, 1, n, n*frames, reset_generation}; request.in_place = alias; actions(request, replay, initial);
            for (std::size_t i = 0; i < frames; ++i) for (std::size_t ch = 0; ch < 2; ++ch)
                request.input[ch][i] = input[2*(n*frames+i)+ch];
        }
        // Finish and close this serial instance before the worker can touch g.
        auto oracle = std::make_unique<SdkOwner>();
        oracle->initialize(argv[1], initial);
        try {
            for (std::size_t n = 0; n < expected_jobs; ++n) {
                auto& response = (*serial)[n]; response.command = Command::audio;
                response.id = (*requests)[n].id; response.frame_count = frames;
                oracle->process((*requests)[n], response);
            }
        } catch (...) { oracle->close(); throw; }
        oracle->close(); oracle.reset();
        if (!same_fp(caller_before, fp())) throw std::runtime_error("Serial SDK changed caller FP controls");
        // Fresh deliberately failed episode: the gate guarantees the known
        // request cannot publish before the single simulated callback receive.
        // All test-gate waiting/release/cleanup happens outside callbacks.
        {
            auto gate = std::make_unique<WorkerState::Gate>();
            auto negative = std::make_unique<WorkerState>();
            negative->library = argv[1]; negative->initial = initial; negative->expected = caller_before;
            negative->negative_gate = gate.get();
            auto transport = std::make_unique<Worker>(Processor{std::move(negative)});
            bool started = false;
            std::optional<Command> negative_pending;
            bool negative_owner_closed = true;
            try {
                if (!transport->start()) throw std::runtime_error("Negative worker start failed"); started = true;
                Request init{}; init.command = Command::init;
                if (transport->trySubmit(init) != Worker::SubmitResult::accepted) throw std::runtime_error("Negative Init submit failed");
                negative_pending = Command::init;
                negative_owner_closed = false;
                negative_init = oracle_receive(*transport); negative_pending.reset(); negative_owner_closed = negative_init.sdk_closed;
                if (negative_init.command != Command::init || negative_init.status) throw std::runtime_error("Negative Init failed");
                if (transport->trySubmit((*requests)[0]) != Worker::SubmitResult::accepted)
                    throw std::runtime_error("Negative audio submission failed");
                negative_pending = Command::audio;
                const auto limit = std::chrono::steady_clock::now()+std::chrono::seconds(30);
                while (!gate->entered.load(std::memory_order_acquire)) {
                    if (std::chrono::steady_clock::now() >= limit) throw std::runtime_error("Negative gate watchdog");
                    std::this_thread::sleep_for(std::chrono::microseconds(100));
                }
                Response due{};
                gated_empty_rejected = transport->tryReceive(due) == Worker::ReceiveResult::empty;
                // This episode has one failed/missing due block by design.
                gate->release.store(true, std::memory_order_release);
                negative_audio = oracle_receive(*transport); negative_pending.reset(); negative_owner_closed = negative_audio.sdk_closed;
                Request shutdown{}; shutdown.command = Command::shutdown;
                if (transport->trySubmit(shutdown) != Worker::SubmitResult::accepted) throw std::runtime_error("Negative Shutdown submit failed");
                negative_pending = Command::shutdown;
                negative_shutdown = oracle_receive(*transport); negative_pending.reset(); negative_owner_closed = negative_shutdown.sdk_closed;
                if (negative_shutdown.command != Command::shutdown || negative_shutdown.status || !negative_shutdown.sdk_closed)
                    throw std::runtime_error("Negative Shutdown failed");
                transport->stop(); started = false;
                negative_statistics = transport->statistics();
                if (!gated_empty_rejected) throw std::runtime_error("Known unpublished output was accepted");
            } catch (...) {
                const auto primary = std::current_exception();
                gate->release.store(true, std::memory_order_release);
                if (started) {
                    try {
                        // Only an accepted, unconsumed command permits a wait.
                        if (negative_pending) {
                            const auto completed = oracle_receive(*transport); negative_pending.reset();
                            negative_owner_closed = completed.sdk_closed;
                        }
                        if (!negative_owner_closed) {
                            Request shutdown{}; shutdown.command = Command::shutdown;
                            if (transport->trySubmit(shutdown) != Worker::SubmitResult::accepted)
                                throw std::runtime_error("Negative cleanup Shutdown submit failed");
                            negative_pending = Command::shutdown;
                            const auto closed = oracle_receive(*transport); negative_pending.reset();
                            negative_owner_closed = closed.sdk_closed;
                            if (closed.command != Command::shutdown || closed.status || !negative_owner_closed)
                                throw std::runtime_error("Negative cleanup ownership unconfirmed");
                        }
                        transport->stop(); started = false;
                    } catch (const std::exception& error) {
                        teardown_errors.push_back(std::string("negative: ")+error.what());
                        ownership_unresolved = true;
                        // Keep the still-live state/gate through failed-process
                        // evidence writing. No main-thread SDK destruction.
                        gate.release(); worker = std::move(transport);
                        running = true; pending = negative_pending;
                    }
                }
                std::rethrow_exception(primary);
            }
        }
        auto state = std::make_unique<WorkerState>(); state->library = argv[1]; state->initial = initial; state->expected = caller_before;
        worker = std::make_unique<Worker>(Processor{std::move(state)}, std::chrono::microseconds{100});
        if (!worker->start()) throw std::runtime_error("Worker start failed"); running = true;
        Request command{}; command.command = Command::init;
        if (worker->trySubmit(command) != Worker::SubmitResult::accepted) throw std::runtime_error("Init submission failed");
        pending = Command::init;
        owner_closed = false;
        init_response = oracle_receive(*worker); pending.reset(); owner_closed = init_response.sdk_closed;
        if (init_response.command != Command::init || init_response.status) throw std::runtime_error("Worker Init failed");
        // Deterministic no-output control before any audio submission. One
        // empty attempt must remain failed/empty, even though it returns fast.
        Response unused{};
        empty_rejected = worker->tryReceive(unused) == Worker::ReceiveResult::empty;
        if (!empty_rejected) throw std::runtime_error("Missing-output control unexpectedly received audio");
        for (std::size_t callback = 0; callback <= expected_jobs; ++callback) {
            Response staged{};
            if (callback) {
                // Outside-RT oracle phase, before the simulated callback.
                staged = oracle_receive(*worker); pending.reset(); credit = false; owner_closed = staged.sdk_closed;
            }
            // Simulated callback begins here. No wait/readiness loop/SDK call.
            callbacks.push_back({callback, callback ? std::int64_t(callback-1) : -1, -1,
                                 callback == 0, callback == expected_jobs, callback == 0});
            if (callback) {
                const auto& due = (*requests)[callback-1];
                if (!valid_audio(staged, due)) { ++wrong; throw std::runtime_error("Due output identity/status invalid"); }
                if (callback == 1) {
                    auto forged = staged; ++forged.id.job;
                    wrong_rejected = !valid_audio(forged, due);
                    if (!wrong_rejected) throw std::runtime_error("Wrong-identity control accepted");
                }
                const auto& reference = (*serial)[callback-1];
                const bool ce = std::memcmp(staged.accepted_before.data(), reference.accepted_before.data(), sizeof(staged.accepted_before)) == 0 &&
                    std::memcmp(staged.accepted_after.data(), reference.accepted_after.data(), sizeof(staged.accepted_after)) == 0;
                const bool pe = std::memcmp(staged.output.data(), reference.output.data(), sizeof(Audio)) == 0;
                rows.push_back(staged); controls_equal.push_back(ce); pcm_equal.push_back(pe);
                for (std::size_t i = 0; i < frames; ++i) for (std::size_t ch = 0; ch < 2; ++ch)
                    delayed[2*(callback*frames+i)+ch] = staged.output[ch][i];
                if (!ce || !pe || !same_fp(caller_before, staged.fp_before) || !same_fp(caller_before, staged.fp_after))
                    throw std::runtime_error("Complete PCM/control/FP equality failed");
                callbacks.back().delivered = true;
            }
            if (callback < expected_jobs) {
                if (credit) throw std::runtime_error("Second in-flight job forbidden");
                if (worker->trySubmit((*requests)[callback]) != Worker::SubmitResult::accepted) {
                    ++input_failures; throw std::runtime_error("Audio submission failed");
                }
                credit = true;
                pending = Command::audio;
                callbacks.back().submitted_job = std::int64_t(callback);
            }
            // Simulated callback ends. Final iteration drains, no hidden audio.
        }
        command = {}; command.command = Command::shutdown;
        if (worker->trySubmit(command) != Worker::SubmitResult::accepted) throw std::runtime_error("Shutdown submission failed");
        pending = Command::shutdown;
        shutdown_response = oracle_receive(*worker); pending.reset(); owner_closed = shutdown_response.sdk_closed;
        if (shutdown_response.command != Command::shutdown || shutdown_response.status || !shutdown_response.sdk_closed)
            throw std::runtime_error("Worker Shutdown failed");
        worker->stop(); running = false;
        const auto stats = worker->statistics();
        if (stats.submitted != expected_jobs+2 || stats.received != expected_jobs+2 || stats.processed != expected_jobs+2 ||
            stats.published != expected_jobs+2 || stats.inputFull || stats.stoppedSubmissions || stats.outputFullDrops || stats.processorErrors)
            throw std::runtime_error("Final transport delivery counters differ");
        caller_after = fp();
        if (!same_fp(caller_before, caller_after)) throw std::runtime_error("Caller FP changed");
    } catch (const std::exception& error) { failure = error.what(); }
    // Suspended failure teardown: account any outstanding response before the
    // worker-owned close command. No discarded/missing tail can become a pass.
    if (worker && running && !ownership_unresolved) {
        try {
            if (pending) {
                const auto completed = oracle_receive(*worker); pending.reset(); credit = false;
                owner_closed = completed.sdk_closed;
            }
            if (!owner_closed) {
                Request shutdown{}; shutdown.command = Command::shutdown;
                if (worker->trySubmit(shutdown) != Worker::SubmitResult::accepted) throw std::runtime_error("Cleanup Shutdown submit failed");
                pending = Command::shutdown;
                const auto closed = oracle_receive(*worker); pending.reset(); owner_closed = closed.sdk_closed;
                if (closed.command != Command::shutdown || closed.status || !owner_closed)
                    throw std::runtime_error("Cleanup ownership unconfirmed");
            }
            worker->stop(); running = false;
        } catch (const std::exception& error) {
            teardown_errors.push_back(std::string("positive: ")+error.what());
            ownership_unresolved = true;
            if (failure.empty()) failure = "Suspended teardown failed";
        }
    }
    if (rows.size() < expected_jobs) missing = expected_jobs-rows.size();
    if (!metadata.empty()) {
        std::ofstream out(metadata, std::ios::binary); out.imbue(std::locale::classic()); out << std::setprecision(17);
        out << "{\"schema\":\"voxshift-worker41-component-v1\",\"default_off\":true,\"status\":";
        dsp_lab::profile::jsonString(out, failure.empty() ? "complete_exact_functional_oracle" : "failed");
        out << ",\"error\":"; dsp_lab::profile::jsonString(out, failure);
        out << ",\"functional_oracle_only\":true,\"readiness_sync\":\"outside callback, consumes into staging\",\"paced\":false,\"timing_scored\":false"
            << ",\"rate\":44100,\"block\":128,\"queued_frames\":128,\"initial_zero_frames\":128,\"explicit_drain_frames\":128"
            << ",\"expected_jobs\":" << expected_jobs << ",\"delivered_jobs\":" << rows.size() << ",\"missing_jobs\":" << missing
            << ",\"wrong_response_jobs\":" << wrong << ",\"input_failures\":" << input_failures
            << ",\"in_place\":" << (alias ? "true" : "false") << ",\"ordered_component_replay\":" << (replay ? "true" : "false")
            << ",\"empty_output_rejected\":" << (empty_rejected ? "true" : "false") << ",\"wrong_identity_rejected\":" << (wrong_rejected ? "true" : "false")
            << ",\"forced_unpublished_negative\":{\"separate_episode\":true,\"expected_failed_due_jobs\":1,\"callback_waited\":false,\"empty_rejected\":" << (gated_empty_rejected ? "true" : "false") << '}'
            << ",\"ownership_unresolved\":" << (ownership_unresolved ? "true" : "false")
            << ",\"publication_time\":null,\"publication_to_receive_slack\":null,\"caller_fp_before\":";
        write_fp(out, caller_before); out << ",\"caller_fp_after\":"; write_fp(out, caller_after);
        out << ",\"teardown_errors\":[";
        for (std::size_t i = 0; i < teardown_errors.size(); ++i) { if (i) out << ','; dsp_lab::profile::jsonString(out, teardown_errors[i]); }
        out << ']';
        out << ",\"worker_init_fp_before\":"; write_fp(out, init_response.fp_before);
        out << ",\"worker_init_fp_after\":"; write_fp(out, init_response.fp_after);
        out << ",\"worker_shutdown_fp_before\":"; write_fp(out, shutdown_response.fp_before);
        out << ",\"worker_shutdown_fp_after\":"; write_fp(out, shutdown_response.fp_after);
        out << ",\"negative_episode_rows\":["; write_row(out, negative_init, false, false); out << ',';
        write_row(out, negative_audio, false, false); out << ','; write_row(out, negative_shutdown, false, false); out << ']';
        out << ",\"negative_raw_counters\":{\"submitted\":" << negative_statistics.submitted << ",\"received\":" << negative_statistics.received
            << ",\"processed\":" << negative_statistics.processed << ",\"published\":" << negative_statistics.published
            << ",\"empty_receives\":" << negative_statistics.emptyReceives << ",\"input_full\":" << negative_statistics.inputFull
            << ",\"output_full_drops\":" << negative_statistics.outputFullDrops << ",\"processor_errors\":" << negative_statistics.processorErrors << '}';
        if (worker) {
            const auto s = worker->statistics();
            out << ",\"worker_counters\":{\"submitted\":" << s.submitted << ",\"received\":" << s.received
                << ",\"processed\":" << s.processed << ",\"published\":" << s.published << ",\"input_full\":" << s.inputFull
                << ",\"stopped_submissions\":" << s.stoppedSubmissions << ",\"empty_receives\":" << s.emptyReceives
                << ",\"output_full_drops\":" << s.outputFullDrops << ",\"processor_errors\":" << s.processorErrors
                << ",\"idle_polls\":" << s.idlePolls << '}';
        }
        out << ",\"callbacks\":[";
        for (std::size_t i = 0; i < callbacks.size(); ++i) {
            const auto& x = callbacks[i]; if (i) out << ',';
            out << "{\"index\":" << x.index << ",\"expected_job\":" << x.expected_job
                << ",\"submitted_job\":" << x.submitted_job << ",\"prefill\":" << (x.prefill ? "true" : "false")
                << ",\"drain\":" << (x.drain ? "true" : "false") << ",\"delivered\":" << (x.delivered ? "true" : "false")
                << ",\"callback_cost\":null,\"deadline_acceptance\":null}";
        }
        out << "],\"rows\":[";
        for (std::size_t i = 0; i < rows.size(); ++i) { if (i) out << ','; write_row(out, rows[i], controls_equal[i], pcm_equal[i]); }
        out << "],\"coverage_limits\":[\"SDK job-buffer alias only; producer host alias/copy is not exercised\","
            << "\"Failure branches can throw/allocate; no all-path callback allocation claim\","
            << "\"Outside-RT staging removes real-time readiness from this oracle\"],"
            << "\"scope\":\"Fresh whole SDK worker component only; no production integration, CPU/deadline, publication slack, device, listening or currently loaded MPC project qualification\"}\n";
        out.close(); if (!out && failure.empty()) failure = "Metadata write failed";
    }
    if (ownership_unresolved) {
        // A nonreturning/failed owner cannot be safely destroyed on the main
        // thread. Fail the whole disposable child after durable error metadata;
        // no successful teardown or accepted output is claimed.
        worker.release(); std::fflush(nullptr); std::_Exit(4);
    }
    if (!failure.empty()) { std::fprintf(stderr, "worker41: %s\n", failure.c_str()); return 2; }
    if (std::fwrite(delayed.data(), sizeof(float), delayed.size(), stdout) != delayed.size()) return 3;
    return 0;
}
