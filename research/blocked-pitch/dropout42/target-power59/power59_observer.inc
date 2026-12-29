// Include INSIDE the existing RealtimeEngineTestAccess friend, after including
// the selected engine. Define OBSERVER_VERSION=1 before its engine include.
// No read/write occurs until every compile-time shape assertion has passed.
#if !defined(VOXSHIFT_TARGET_POWER59_OBSERVER_VERSION) || VOXSHIFT_TARGET_POWER59_OBSERVER_VERSION != 1
#error Power59_observer_requires_explicit_version1
#endif
static constexpr std::size_t Power59Columns=40;
static constexpr std::size_t Power59Reasons=11;
static_assert(Power59Columns==29+Power59Reasons,"Version1 power sidecar requires40 columns");
static bool power59(std::ostream& output,const RealtimeEngine& e,std::size_t frame){
#if VOXSHIFT_TARGET_POWER58_OBSERVER_API
#if defined(VOXSHIFT_TARGET_POWER59_DIAGNOSTIC_SCHEMA)
    static_assert(VOXSHIFT_TARGET_POWER59_DIAGNOSTIC_SCHEMA==1,"Known source59 schema required");
    static_assert(std::tuple_size<decltype(e.targetAcPowerReasonCounts58_)>::value==11,"Source59 requires11 reason counters");
    static_assert(std::size_t(TargetAcPowerReason58::count)==11,"Source59 reason enum must have11 entries");
#else
    // Frozen58 is an independent negative control. The new cap outcome is
    // structurally impossible there and gets an explicit appended count0.
    static_assert(std::tuple_size<decltype(e.targetAcPowerReasonCounts58_)>::value==10,"Frozen58 negative control requires10 counters");
#endif
#endif
    for(std::size_t slot=0;slot<e.generations_.size();++slot){
        const auto& g=e.generations_[slot];if(!g.valid||g.targetSample!=frame)continue;
        std::array<double,Power59Columns> row{};std::size_t at=0;
        const auto push=[&](double value){row[at++]=value;};
        push(double(frame));push(double(slot));push(double(g.id));push(double(g.tableSize));
        push(double(g.captureSample));push(double(g.targetSample));
        push(double(VOXSHIFT_TARGET_POWER58_OBSERVER_API));
#if VOXSHIFT_TARGET_POWER58_OBSERVER_API
        // Actual prepared selector, not an ON bool that could select old1.
        push(double(e.settings_.targetAcPower58));const auto& p=g.targetAcPower58;
        push(p.sourceSupportedAc);push(p.targetSupportedAc);push(p.sourceFullAc);push(p.sourceRemovedAc);
        push(p.requestedScale);push(p.appliedScale);push(double(p.reason));push(double(p.measured));push(double(p.qualified));
#else
        push(0.);for(int i=0;i<9;++i)push(std::numeric_limits<double>::quiet_NaN());
#endif
        for(const auto* c1:{&g.sourceC1,&g.targetC1})for(std::size_t c=0;c<2;++c){
            push(c1->coefficient[c].real());push(c1->coefficient[c].imag());push(c1->peakMagnitude[c]);
        }
#if VOXSHIFT_TARGET_POWER58_OBSERVER_API
        for(auto count:e.targetAcPowerReasonCounts58_)push(double(count));
#if !defined(VOXSHIFT_TARGET_POWER59_DIAGNOSTIC_SCHEMA)
        push(0.); // Frozen58 has no capLimited outcome.
#endif
#else
        for(std::size_t i=0;i<Power59Reasons;++i)push(std::numeric_limits<double>::quiet_NaN());
#endif
        if(at!=row.size())return false;
        output.write(reinterpret_cast<const char*>(row.data()),std::streamsize(sizeof(row)));if(!output)return false;
    }
    return true;
}
