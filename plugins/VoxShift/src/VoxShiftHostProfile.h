// Native callback observation only. Audio remains on its host thread.
// SPDX-License-Identifier: MIT
#pragma once
#include <dsp_lab/runtime_profile.hpp>
#include <dsp_lab/runtime_thread_observation.hpp>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstring>
#include <memory>
#include <optional>
#include <thread>

#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error "Host profiling and hybrid analysis cannot be combined in this diagnostic"
#endif
#if defined(JUCE_MAJOR_VERSION)
#error "Host profiling is native MPC only; the desktop adapter is unsupported"
#endif
#ifndef VOXSHIFT_HOST_PROFILE_DIRECTORY
#define VOXSHIFT_HOST_PROFILE_DIRECTORY "/tmp/voxshift-host-profile38"
#endif
#ifndef VOXSHIFT_HOST_PROFILE_TAG
#define VOXSHIFT_HOST_PROFILE_TAG "voxshift-host38"
#endif

namespace voxshift_detail {
class NativeHostProfile {
public:
    static constexpr unsigned Contexts=9,TidSlots=16;
    using Session=dsp_lab::profile::Session<Contexts,11,2048,dsp_lab::profile::ThreadClock>;
    using Values=Session::Values;
    using Observation=dsp_lab::profile::ThreadObservation;
    struct Snapshot {
        std::uint64_t total=0,legacy=0,replacing=0,unmeasured=0,recorded=0,dropped=0,invalid=0;
        std::uint64_t tidChanges=0,migrations=0,incomplete=0,reportErrors=0,cpuClockFailures=0,wallClockFailures=0;
        std::uint64_t sessions=0,startFailures=0,startTimeouts=0,lifecycleCollisions=0;
        bool active=false;
    };
private:
    static_assert(std::atomic<std::uint64_t>::is_always_lock_free,
                  "Native host profiling needs lock-free64-bit observations; leave the diagnostic disabled on unsupported targets");
    static_assert(sizeof(float)==4&&std::numeric_limits<float>::is_iec559,"Native float32 diagnostics require IEEE samples");
    enum State:unsigned{closed,idle,callback,lifecycle};
    struct AtomicObservation {
        std::atomic<std::uint64_t> tid{0};
        std::atomic<int> cpu{-1},tidError{ENOTSUP},cpuError{ENOTSUP};
        std::atomic<unsigned> flags{0};
        void store(const Observation& value)noexcept{
            tid.store(value.thread_id,std::memory_order_relaxed);cpu.store(value.cpu_id,std::memory_order_relaxed);
            tidError.store(value.thread_id_error,std::memory_order_relaxed);cpuError.store(value.cpu_id_error,std::memory_order_relaxed);
            flags.store(unsigned(value.thread_id_valid)|(unsigned(value.cpu_id_valid)<<1),std::memory_order_relaxed);
        }
        Observation load()const noexcept{
            Observation result;result.thread_id=tid.load(std::memory_order_relaxed);result.cpu_id=cpu.load(std::memory_order_relaxed);
            result.thread_id_error=tidError.load(std::memory_order_relaxed);result.cpu_id_error=cpuError.load(std::memory_order_relaxed);
            const auto value=flags.load(std::memory_order_relaxed);result.thread_id_valid=value&1;result.cpu_id_valid=value&2;return result;
        }
    };
    struct TidSlot {
        std::atomic<std::uint64_t> tid{0},callbacks{0},queried{0},queriedSession{0};
        std::atomic<unsigned> generation{0};
        AtomicObservation before,after;
    };
    struct ThreadState {
        dsp_lab::profile::LinuxThreadSchedule first{},last{};
        std::uint64_t queries=0,failures=0,initialCallbacks=0;
    };
    std::atomic<unsigned> state_{closed},setup_{0};
    std::atomic<bool> stop_{false};
    std::atomic<Session*> session_{nullptr};
    std::thread worker_;
    std::atomic<std::uint64_t> total_{0},legacy_{0},replacing_{0},unmeasured_{0},tidChanges_{0},migrations_{0};
    std::atomic<std::uint64_t> incomplete_{0},unknownTid_{0},unknownCpu_{0},tidOverflow_{0},pendingSchedule_{0};
    std::atomic<std::uint64_t> sessions_{0},startFailures_{0},startTimeouts_{0},lifecycleCollisions_{0},serviceFailures_{0};
    std::atomic<std::uint64_t> currentSession_{0};
    std::atomic<std::uint64_t> recorded_{0},dropped_{0},invalid_{0},reportErrors_{0},cpuClockFailures_{0},wallClockFailures_{0};
    std::atomic<std::uint64_t> lastTid_{0},invalidInputSamples_{0};
    std::atomic<std::uint64_t> inputActiveFrames_{0},inputQuietFrames_{0},invalidInputFrames_{0},metadataSnapshotFailures_{0};
    std::array<std::atomic<std::uint64_t>,Contexts> cpuStarts_{};
    std::array<std::atomic<std::uint32_t>,Contexts> peakL_{},peakR_{};
    std::array<TidSlot,TidSlots> tids_{};

    static void peak(std::atomic<std::uint32_t>& destination,float value)noexcept{
        std::uint32_t bits;std::memcpy(&bits,&value,sizeof(bits));auto previous=destination.load(std::memory_order_relaxed);
        // One bounded attempt; normal callback ownership has one writer.
        if(bits>previous)destination.compare_exchange_strong(previous,bits,std::memory_order_relaxed);
    }
    static float peakValue(const std::atomic<std::uint32_t>& source)noexcept{
        const auto bits=source.load(std::memory_order_relaxed);float value;std::memcpy(&value,&bits,sizeof(value));return value;
    }
    unsigned observeEntry(const Observation& before)noexcept{
        const unsigned context=before.cpu_id_valid&&before.cpu_id>=0&&before.cpu_id<8?unsigned(before.cpu_id):8;
        cpuStarts_[context].fetch_add(1,std::memory_order_relaxed);
        if(context==8)unknownCpu_.fetch_add(1,std::memory_order_relaxed);
        return context;
    }
    void observations(const Observation& before,const Observation& after)noexcept{
        bool incomplete=false;
        if(!before.thread_id_valid||!after.thread_id_valid){unknownTid_.fetch_add(1,std::memory_order_relaxed);incomplete=true;}
        if(!after.cpu_id_valid||after.cpu_id<0||after.cpu_id>=8)unknownCpu_.fetch_add(1,std::memory_order_relaxed);
        if(before.cpu_id_valid&&after.cpu_id_valid&&before.cpu_id!=after.cpu_id)migrations_.fetch_add(1,std::memory_order_relaxed);
        if(before.thread_id_valid){
            const auto previous=lastTid_.exchange(before.thread_id,std::memory_order_relaxed);
            if(previous&&previous!=before.thread_id){tidChanges_.fetch_add(1,std::memory_order_relaxed);incomplete=true;}
        }
        if(before.thread_id_valid&&after.thread_id_valid&&before.thread_id!=after.thread_id){tidChanges_.fetch_add(1,std::memory_order_relaxed);incomplete=true;}
        if(before.thread_id_valid){
            TidSlot* selected=nullptr;
            for(auto& slot:tids_){
                auto tid=slot.tid.load(std::memory_order_acquire);
                if(tid==before.thread_id){selected=&slot;break;}
                if(!tid&&slot.tid.compare_exchange_strong(tid,before.thread_id,std::memory_order_acq_rel)){selected=&slot;break;}
                if(tid==before.thread_id){selected=&slot;break;}
            }
            if(selected){
                if(selected->queriedSession.load(std::memory_order_acquire)!=currentSession_.load(std::memory_order_acquire)){
                    pendingSchedule_.fetch_add(1,std::memory_order_relaxed);incomplete=true;
                }
                selected->generation.fetch_add(1,std::memory_order_acq_rel);
                selected->before.store(before);selected->after.store(after);
                selected->generation.fetch_add(1,std::memory_order_release);
                selected->callbacks.fetch_add(1,std::memory_order_release);
            }else{tidOverflow_.fetch_add(1,std::memory_order_relaxed);incomplete=true;}
        }
        if(incomplete)incomplete_.fetch_add(1,std::memory_order_relaxed);
    }
    void counters(Session& session)noexcept{
        session.externalCounter(0,unmeasured_.load(std::memory_order_relaxed));
        session.externalCounter(1,tidChanges_.load(std::memory_order_relaxed));
        session.externalCounter(2,migrations_.load(std::memory_order_relaxed));
    }
    void publish(Session& session,std::uint64_t recordedBase,std::uint64_t droppedBase,std::uint64_t invalidBase,
                 std::uint64_t errorBase,std::uint64_t cpuBase,std::uint64_t wallBase)noexcept{
        std::uint64_t recorded=0,cpuFailures=0,wallFailures=0;
        for(unsigned context=0;context<Contexts;++context){const auto& row=session.stats(dsp_lab::profile::Role::audioCallback,context);
            recorded+=row.samples;cpuFailures+=row.samples-row.cpuSamples;wallFailures+=row.samples-row.wallSamples;}
        recorded_.store(recordedBase+recorded,std::memory_order_relaxed);
        dropped_.store(droppedBase+session.droppedRecords(),std::memory_order_relaxed);
        invalid_.store(invalidBase+session.invalidRecords(),std::memory_order_relaxed);
        reportErrors_.store(errorBase+session.reportErrorCount(),std::memory_order_relaxed);
        cpuClockFailures_.store(cpuBase+cpuFailures,std::memory_order_relaxed);wallClockFailures_.store(wallBase+wallFailures,std::memory_order_relaxed);
    }
    std::string metadata(Session& session,const std::array<ThreadState,TidSlots>& threads,bool final){
        const auto value=snapshot();std::ostringstream out;out.imbue(std::locale::classic());out<<std::setprecision(17);
        std::uint64_t pending=0;bool scheduleValid=true;
        for(unsigned i=0;i<TidSlots;++i)if(tids_[i].callbacks.load()>threads[i].initialCallbacks){
            pending+=threads[i].queries==0;
            scheduleValid=scheduleValid&&threads[i].queries&&threads[i].last.policy_valid&&threads[i].last.priority_valid&&threads[i].last.affinity_valid;
        }
        out<<"{\"schema\":\"voxshift-native-host-profile-v1\",\"session_id\":";
        dsp_lab::profile::jsonString(out,session.sessionIdentifier());
        out<<",\"final\":"<<(final?"true":"false")<<",\"diagnostic_only\":true,\"waveform_data\":false"
           <<",\"session_count\":"<<value.sessions<<",\"total_callback_invocations\":"<<value.total
           <<",\"legacy_entry_invocations\":"<<value.legacy<<",\"replacing_entry_invocations\":"<<value.replacing
           <<",\"recorded_callbacks_lifetime\":"<<value.recorded<<",\"unmeasured_callbacks_lifetime\":"<<value.unmeasured
           <<",\"dropped_records_lifetime\":"<<value.dropped<<",\"invalid_records_lifetime\":"<<value.invalid
           <<",\"clock_failures\":{\"thread_cpu\":"<<value.cpuClockFailures<<",\"wall\":"<<value.wallClockFailures<<'}'
           <<",\"tid_transition_events\":"<<value.tidChanges<<",\"endpoint_cpu_migrations\":"<<value.migrations
           <<",\"thread_provenance_incomplete_events_lifetime\":"<<value.incomplete
           <<",\"unknown_tid_callbacks\":"<<unknownTid_.load()<<",\"unknown_cpu_endpoint_observations\":"<<unknownCpu_.load()
           <<",\"tid_table_overflow_callbacks\":"<<tidOverflow_.load()<<",\"pending_schedule_callbacks\":"<<pendingSchedule_.load()
           <<",\"schedule_lookups_pending_current_session\":"<<pending
           <<",\"all_current_session_observed_tids_queried\":"<<(pending==0?"true":"false")
           <<",\"all_current_session_schedule_fields_valid\":"<<(scheduleValid?"true":"false")
           <<",\"report_errors_lifetime\":"<<value.reportErrors<<",\"service_failures_lifetime\":"<<serviceFailures_.load()
           <<",\"start_failures_lifetime\":"<<value.startFailures<<",\"start_timeout_events_lifetime\":"<<value.startTimeouts
           <<",\"lifecycle_collisions_lifetime\":"<<value.lifecycleCollisions
           <<",\"invalid_input_samples_lifetime\":"<<invalidInputSamples_.load()
           <<",\"input_active_frames_lifetime\":"<<inputActiveFrames_.load()<<",\"input_quiet_frames_lifetime\":"<<inputQuietFrames_.load()
           <<",\"invalid_input_frames_lifetime\":"<<invalidInputFrames_.load()<<",\"input_activity_threshold\":1e-8"
           <<",\"metadata_snapshot_failures_lifetime\":"<<metadataSnapshotFailures_.load()
           <<",\"counter_reconciliation_final\":"<<(final&&value.total==value.recorded+value.unmeasured+value.dropped+value.invalid?"true":"false")
           <<",\"cpu_context_semantics\":\"observed entry CPU; endpoints do not establish residence or absence of interior migration\""
           <<",\"schedule_semantics\":\"worker-only asynchronous snapshots of explicit observed callback TIDs, not a historical scheduling trace; TIDs may exit or be reused\""
           <<",\"measured_interval\":\"entry and exit observation, scalar input scan, settings loads and complete original SDK callback; Session final clock-read/publication tail excluded\""
           <<",\"overrun_comparator\":\"Session span > period; zero count cannot prove the campaign cost >= period gate or20percentmaximumheadroom\""
           <<",\"per_session_retained_windows\":128,\"report_interval_ns\":2000000000,\"global_session_cap\":null,\"entry_cpu_exposure\":[";
        for(unsigned i=0;i<Contexts;++i){if(i)out<<',';out<<"{\"context_id\":"<<i<<",\"callbacks\":"<<cpuStarts_[i].load()
            <<",\"input_peak_l\":"<<peakValue(peakL_[i])<<",\"input_peak_r\":"<<peakValue(peakR_[i])<<'}';}
        out<<"],\"callback_threads\":[";bool first=true;
        for(unsigned i=0;i<TidSlots;++i){const auto tid=tids_[i].tid.load(std::memory_order_acquire);if(!tid)continue;
            if(!first)out<<',';first=false;
            const auto before=tids_[i].generation.load(std::memory_order_acquire);
            const auto entry=tids_[i].before.load(),exit=tids_[i].after.load();
            std::atomic_thread_fence(std::memory_order_acquire);
            const bool coherent=tids_[i].callbacks.load(std::memory_order_acquire)>0&&!(before&1)&&
                before==tids_[i].generation.load(std::memory_order_relaxed)&&entry.thread_id_valid&&entry.thread_id==tid;
            if(!coherent){metadataSnapshotFailures_.fetch_add(1);incomplete_.fetch_add(1);}
            out<<"{\"observed_tid\":"<<tid<<",\"callbacks_lifetime\":"<<tids_[i].callbacks.load()
               <<",\"latest_endpoint_snapshot_coherent\":"<<(coherent?"true":"false")<<",\"entry\":";
            dsp_lab::profile::write_thread_observation_json(out,entry);out<<",\"exit\":";
            dsp_lab::profile::write_thread_observation_json(out,exit);
            out<<",\"schedule_queries_this_session\":"<<threads[i].queries<<",\"schedule_queries_lifetime\":"<<tids_[i].queried.load()
               <<",\"schedule_lookup_pending_this_session\":"<<(tids_[i].callbacks.load()>threads[i].initialCallbacks&&!threads[i].queries?"true":"false")
               <<",\"schedule_failures_this_session\":"<<threads[i].failures<<",\"first_schedule\":";
            if(threads[i].queries)dsp_lab::profile::write_linux_thread_schedule_json(out,threads[i].first);else out<<"null";
            out<<",\"latest_schedule\":";
            if(threads[i].queries)dsp_lab::profile::write_linux_thread_schedule_json(out,threads[i].last);else out<<"null";
            out<<'}';
        }
        out<<"]}";return out.str();
    }
    void service()noexcept{
        const auto recordedBase=recorded_.load(),droppedBase=dropped_.load(),invalidBase=invalid_.load(),errorBase=reportErrors_.load();
        const auto cpuBase=cpuClockFailures_.load(),wallBase=wallClockFailures_.load();
        std::unique_ptr<Session> owned;
        try{
            owned=std::make_unique<Session>();Session::Config config;
            config.directory=VOXSHIFT_HOST_PROFILE_DIRECTORY;config.buildTag=VOXSHIFT_HOST_PROFILE_TAG;
            if(!config.directory.is_absolute()||config.directory==config.directory.root_path())throw std::invalid_argument("Caller-owned absolute profile directory required");
            config.contextNames={{"entry_cpu0","entry_cpu1","entry_cpu2","entry_cpu3","entry_cpu4","entry_cpu5","entry_cpu6","entry_cpu7","entry_cpu_unknown"}};
            config.settingNames={{"output_normalized","pitch_normalized","formant_normalized","link_normalized","mode_normalized","drive_normalized","mix_normalized","bypass_normalized","input_peak_l","input_peak_r","invalid_input_samples"}};
            config.counterNames={{"unmeasured_callbacks_lifetime","tid_transition_events_lifetime","endpoint_cpu_migrations_lifetime"}};
            config.retainedWindows=128;config.reportIntervalNs=2000000000ull;config.serviceContext=8;owned->configure(std::move(config));
            auto threadStorage=std::make_unique<std::array<ThreadState,TidSlots>>();
            auto& threads=*threadStorage;
            for(unsigned i=0;i<TidSlots;++i)threads[i].initialCallbacks=tids_[i].callbacks.load();
            const auto sessionNumber=sessions_.fetch_add(1)+1;currentSession_.store(sessionNumber,std::memory_order_release);
            session_.store(owned.get(),std::memory_order_release);setup_.store(1,std::memory_order_release);
            auto lastMetadata=dsp_lab::profile::ThreadClock::now();
            while(!stop_.load(std::memory_order_acquire)){
                counters(*owned);owned->service();publish(*owned,recordedBase,droppedBase,invalidBase,errorBase,cpuBase,wallBase);
                const auto now=dsp_lab::profile::ThreadClock::now();const auto elapsed=dsp_lab::profile::between(lastMetadata,now);
                if(elapsed.wallValid&&elapsed.wall>=2000000000ull){
                    for(unsigned i=0;i<TidSlots;++i){const auto tid=tids_[i].tid.load(std::memory_order_acquire);
                        if(!tid||tids_[i].callbacks.load()<=threads[i].initialCallbacks)continue;
                        auto current=dsp_lab::profile::observe_linux_thread_schedule(tid);
                        if(!threads[i].queries)threads[i].first=current;threads[i].last=current;++threads[i].queries;
                        if(!current.policy_valid||!current.priority_valid||!current.affinity_valid){++threads[i].failures;incomplete_.fetch_add(1);}
                        tids_[i].queried.fetch_add(1,std::memory_order_release);
                        tids_[i].queriedSession.store(sessionNumber,std::memory_order_release);
                    }
                    try{owned->writeSidecarJson(metadata(*owned,threads,false));}catch(...){serviceFailures_.fetch_add(1);}
                    publish(*owned,recordedBase,droppedBase,invalidBase,errorBase,cpuBase,wallBase);lastMetadata=now;
                }
                std::this_thread::sleep_for(std::chrono::milliseconds(5));
            }
            counters(*owned);owned->finish();publish(*owned,recordedBase,droppedBase,invalidBase,errorBase,cpuBase,wallBase);
            for(unsigned i=0;i<TidSlots;++i){const auto tid=tids_[i].tid.load();
                if(!tid||tids_[i].callbacks.load()<=threads[i].initialCallbacks)continue;
                auto current=dsp_lab::profile::observe_linux_thread_schedule(tid);
                if(!threads[i].queries)threads[i].first=current;threads[i].last=current;++threads[i].queries;
                if(!current.policy_valid||!current.priority_valid||!current.affinity_valid){++threads[i].failures;incomplete_.fetch_add(1);}
                tids_[i].queried.fetch_add(1,std::memory_order_release);
                tids_[i].queriedSession.store(sessionNumber,std::memory_order_release);
            }
            try{owned->writeSidecarJson(metadata(*owned,threads,true));}catch(...){serviceFailures_.fetch_add(1);}
            publish(*owned,recordedBase,droppedBase,invalidBase,errorBase,cpuBase,wallBase);
        }catch(...){startFailures_.fetch_add(1);setup_.store(2,std::memory_order_release);}
        session_.store(nullptr,std::memory_order_release);
    }
public:
    NativeHostProfile()noexcept{
        for(auto& counter:cpuStarts_)counter.store(0,std::memory_order_relaxed);
        for(auto& value:peakL_)value.store(0,std::memory_order_relaxed);
        for(auto& value:peakR_)value.store(0,std::memory_order_relaxed);
    }
    ~NativeHostProfile(){stop();}
    NativeHostProfile(const NativeHostProfile&)=delete;NativeHostProfile& operator=(const NativeHostProfile&)=delete;
    bool start()noexcept{
        // Admit the control role before inspecting the non-atomic thread handle.
        // Callback and competing lifecycle roles never access worker_.
        unsigned previous=closed;
        if(!state_.compare_exchange_strong(previous,lifecycle)){
            previous=idle;
            if(!state_.compare_exchange_strong(previous,lifecycle)){lifecycleCollisions_.fetch_add(1);return false;}
        }
        if(worker_.joinable()){
            const bool ready=previous==idle&&setup_.load(std::memory_order_acquire)==1;
            if(!ready)lifecycleCollisions_.fetch_add(1);
            state_.store(previous,std::memory_order_release);return ready;
        }
        if(previous!=closed){lifecycleCollisions_.fetch_add(1);state_.store(previous,std::memory_order_release);return false;}
        stop_.store(false);setup_.store(0);
        try{worker_=std::thread([this]{service();});}
        catch(...){startFailures_.fetch_add(1);state_.store(closed);return false;}
        // Serialized control role only; callbacks never wait for readiness.
        const auto limit=std::chrono::steady_clock::now()+std::chrono::seconds(2);
        while(!setup_.load(std::memory_order_acquire)&&std::chrono::steady_clock::now()<limit)
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        const auto setup=setup_.load(std::memory_order_acquire);
        if(setup!=1){
            if(setup==0){startTimeouts_.fetch_add(1);startFailures_.fetch_add(1);}
            stop_.store(true);
            // This joins to preserve ownership even after readiness expires;
            // the readiness deadline is not a bound on total startup time.
            try{worker_.join();}
            catch(...){lifecycleCollisions_.fetch_add(1);state_.store(closed);return false;}
            state_.store(closed);return false;
        }
        state_.store(idle,std::memory_order_release);return true;
    }
    bool stop()noexcept{
        unsigned expected=idle;
        if(!state_.compare_exchange_strong(expected,lifecycle)){
            expected=closed;
            if(!state_.compare_exchange_strong(expected,lifecycle)){lifecycleCollisions_.fetch_add(1);return false;}
        }
        stop_.store(true,std::memory_order_release);
        if(worker_.joinable()){
            if(worker_.get_id()==std::this_thread::get_id()){lifecycleCollisions_.fetch_add(1);state_.store(closed);return false;}
            try{worker_.join();}catch(...){lifecycleCollisions_.fetch_add(1);state_.store(closed);return false;}
        }
        state_.store(closed,std::memory_order_release);return true;
    }
    Snapshot snapshot()const noexcept{
        Snapshot value;value.total=total_.load();value.legacy=legacy_.load();value.replacing=replacing_.load();value.unmeasured=unmeasured_.load();
        value.recorded=recorded_.load();value.dropped=dropped_.load();value.invalid=invalid_.load();value.tidChanges=tidChanges_.load();value.migrations=migrations_.load();
        value.incomplete=incomplete_.load();value.reportErrors=reportErrors_.load();value.cpuClockFailures=cpuClockFailures_.load();value.wallClockFailures=wallClockFailures_.load();
        value.sessions=sessions_.load();value.startFailures=startFailures_.load();value.startTimeouts=startTimeouts_.load();value.lifecycleCollisions=lifecycleCollisions_.load();
        const auto state=state_.load(std::memory_order_acquire);
        value.active=session_.load(std::memory_order_acquire)&&(state==idle||state==callback);return value;
    }
    class CallbackScope {
        NativeHostProfile& owner_;std::optional<Session::AudioScope> span_;
        Observation before_{};unsigned context_=8;bool claimed_=false;
    public:
        template<class Rate,class Settings>CallbackScope(NativeHostProfile& owner,bool legacy,int frames,float** inputs,
                                                       unsigned inputChannels,Rate rate,Settings settings)noexcept:owner_(owner){
            owner_.total_.fetch_add(1,std::memory_order_relaxed);
            (legacy?owner_.legacy_:owner_.replacing_).fetch_add(1,std::memory_order_relaxed);
            unsigned expected=idle;claimed_=owner_.state_.compare_exchange_strong(expected,callback,std::memory_order_acq_rel);
            if(claimed_){auto* session=owner_.session_.load(std::memory_order_acquire);const double sr=rate();
                if(session&&frames>0&&std::isfinite(sr)&&sr>0&&sr<=double(std::numeric_limits<std::uint32_t>::max())&&sr==std::floor(sr))
                    span_.emplace(*session,std::uint32_t(frames),std::uint32_t(sr));
            }
            if(!span_)owner_.unmeasured_.fetch_add(1,std::memory_order_relaxed);
            before_=dsp_lab::profile::observe_current_thread();context_=owner_.observeEntry(before_);
            float peakL=0,peakR=0;std::uint64_t invalid=0,activeFrames=0,quietFrames=0,invalidFrames=0;
            for(int i=0;i<frames;++i){
                const float left=inputs&&inputChannels>0&&inputs[0]?inputs[0][i]:0.f;
                const float right=inputs&&inputChannels>1&&inputs[1]?inputs[1][i]:left;
                if(std::isfinite(left))peakL=std::max(peakL,std::fabs(left));else ++invalid;
                if(std::isfinite(right))peakR=std::max(peakR,std::fabs(right));else ++invalid;
                if(!std::isfinite(left)||!std::isfinite(right))++invalidFrames;
                else if(std::max(std::fabs(left),std::fabs(right))>1.e-8f)++activeFrames;
                else ++quietFrames;
            }
            owner_.invalidInputSamples_.fetch_add(invalid,std::memory_order_relaxed);
            owner_.inputActiveFrames_.fetch_add(activeFrames,std::memory_order_relaxed);
            owner_.inputQuietFrames_.fetch_add(quietFrames,std::memory_order_relaxed);
            owner_.invalidInputFrames_.fetch_add(invalidFrames,std::memory_order_relaxed);
            peak(owner_.peakL_[context_],peakL);peak(owner_.peakR_[context_],peakR);
            if(span_){auto values=settings();values[8]=peakL;values[9]=peakR;values[10]=double(invalid);span_->context(context_,values);}
        }
        ~CallbackScope()noexcept{
            const auto after=dsp_lab::profile::observe_current_thread();owner_.observations(before_,after);
            if(span_)span_->finish();
            if(claimed_)owner_.state_.store(idle,std::memory_order_release);
        }
        CallbackScope(const CallbackScope&)=delete;CallbackScope& operator=(const CallbackScope&)=delete;
    };
};
} // namespace voxshift_detail
