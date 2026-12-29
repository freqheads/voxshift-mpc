"""Prepare a distinct guarded55 source proposal; no compile, vectors or DSP run."""
from pathlib import Path
import difflib
import hashlib
import json
import shutil

REPO=Path(__file__).resolve().parents[3]
DROP=Path(__file__).resolve().parent
OLD=DROP/'period-shape-admission54'
HERE=DROP/'guarded-period55'

def need(ok,message):
    if not ok:raise ValueError(message)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def ident(path):
    p=Path(path);return dict(path=str(p.relative_to(REPO)),sha256=sha(p),bytes=p.stat().st_size)
def once(text,a,b):
    need(text.count(a)==1,'Unique source site required: '+a[:90]);return text.replace(a,b,1)
def rename(text):
    for a,b in [('VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54','VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55'),('Period_shape_admission54','Guarded_period_admission55'),
                ('shapePeriod54','guardedPeriod55'),('periodShapeSupport54','guardedPeriodSupport55'),('periodRoute54','periodRoute55'),('chosen54','chosen55')]:text=text.replace(a,b)
    return text

GUARD='''#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
    // Full-range history and ordinary confidence are prerequisites. Cached
    // publications retain their exact source identity for less than one cadence.
    bool guardedYin55Ready() const noexcept {
        const auto& raw = result_.fullRange;
        const auto& selected = result_.fullRangeSelection;
        if (!raw.ready || !raw.voiced || !selected.ready || !selected.voiced ||
            !(raw.rms > 1.e-5) || !(selected.rms > 1.e-5) ||
            !(raw.confidence >= settings_.minimumYinConfidence) ||
            !(selected.confidence >= settings_.minimumYinConfidence) ||
            raw.samplesSeen != result_.samplesSeen || selected.samplesSeen != result_.samplesSeen ||
            !raw.estimateSample || raw.estimateSample != selected.estimateSample ||
            raw.estimateSample > result_.samplesSeen ||
            result_.samplesSeen - raw.estimateSample >= guardedPeriod55YinCadence_ ||
            raw.estimateSample < fullRange_.requiredHistorySamples() ||
            !std::isfinite(result_.yinGlobalMinimum) || result_.yinGlobalMinimum < 0. ||
            !(1. - result_.yinGlobalMinimum >= settings_.minimumYinConfidence) ||
            !std::isfinite(raw.frequencyHz) || !std::isfinite(selected.frequencyHz) ||
            raw.frequencyHz < 65. || raw.frequencyHz > 1000. ||
            selected.frequencyHz < 110. || selected.frequencyHz > 1000. ||
            !close(raw.frequencyHz, selected.frequencyHz)) return false;
        const auto lag = result_.yinSelectedLag;
        if (lag < fullRange_.minimumLag() || lag > fullRange_.maximumLag()) return false;
        const double center = fullRange_.normalizedDifferenceAtLag(lag);
        return std::isfinite(center) && center >= 0. &&
            center <= result_.yinGlobalMinimum + settings_.yinGlobalMinimumAbsoluteGap &&
            1. - center >= settings_.minimumYinConfidence;
    }
#endif

'''

UPDATE='''#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
        result_.guardedPeriod55Queries = 0;
        const bool freshYin55 = result_.fullRange.updated && y.updated &&
            result_.fullRange.estimateSample == result_.samplesSeen &&
            y.estimateSample == result_.samplesSeen;
        const bool freshCrossing55 = c.updated && c.crossingDetected && c.samplesSeen == result_.samplesSeen;
        const auto clear55 = [this]() noexcept {
            result_.guardedPeriod55 = {};
            result_.guardedPeriod55Statistics = {};
            result_.guardedPeriod55YinEvidenceSample = result_.guardedPeriod55CrossingEvidenceSample = 0;
            result_.guardedPeriod55CrossingPeriodSamples = 0.;
        };
        const bool corroborated55 = guardedYin55Ready();
        if (!corroborated55) clear55();
        else if (c.updated || freshYin55) {
            clear55();
            // A new query is triggered only by an actual fresh observation.
            // Full-range selected YIN chooses the period; shape never ranks F0.
            if (freshCrossing55 || freshYin55) {
                for (std::size_t i = 0; i < c.candidateCount; ++i) {
                    const auto& candidate = c.candidates[i];
                    if (!candidate.crossingSupported ||
                        candidate.crossingConfidence < settings_.minimumCrossingConsistency ||
                        candidate.frequencyHz < 65. || candidate.frequencyHz > 1000. ||
                        crossingEvidenceSample_ > result_.samplesSeen ||
                        double(result_.samplesSeen - crossingEvidenceSample_) >= candidate.periodSamples ||
                        !close(candidate.frequencyHz, y.frequencyHz)) continue;
                    // Integer multiples1..8 are more than35c apart: at most one
                    // can agree. Query once at the actual selected YIN period.
                    ++result_.guardedPeriod55Queries;
                    const auto shape = crossings_.periodShapeEvidence(y.periodSamples, guardedPeriod55MaxPairs_);
                    if (shape.available && shape.newestRms > 1.e-5 && shape.delayedRms > 1.e-5 &&
                        shape.correlation >= 1. - settings_.maximumWaveformDifference) {
                        auto evidence = crossingView(candidate);
                        evidence.source = VoicePitchSource::guardedPeriodSupport55;
                        evidence.frequencyHz = y.frequencyHz; evidence.periodSamples = y.periodSamples;
                        evidence.yinConfidence = 0.; // Separate period route; legacy confirmation unchanged.
                        evidence.waveformAgreement = shape.correlation;
                        evidence.evidenceSample = result_.samplesSeen; evidence.evidenceAgeSamples = 0;
                        evidence.waveformRequiredHistorySamples = shape.requiredHistorySamples;
                        const auto crossingAge = std::size_t(result_.samplesSeen - crossingEvidenceSample_);
                        const auto yinAge = std::size_t(result_.samplesSeen - y.estimateSample);
                        evidence.totalRequiredHistorySamples = std::max({shape.requiredHistorySamples,
                            evidence.crossingHistorySamples + crossingAge, fullRange_.requiredHistorySamples() + yinAge});
                        evidence.supportNewestAgeSamples = 0.;
                        evidence.supportOldestAgeSamples = double(evidence.totalRequiredHistorySamples - 1);
                        evidence.integerMultipleAmbiguity = true; evidence.lowerFundamentalUnexcluded = true;
                        result_.guardedPeriod55 = evidence; result_.guardedPeriod55Statistics = shape;
                        result_.guardedPeriod55YinEvidenceSample = y.estimateSample;
                        result_.guardedPeriod55CrossingEvidenceSample = crossingEvidenceSample_;
                        result_.guardedPeriod55CrossingPeriodSamples = candidate.periodSamples;
                    }
                    break;
                }
            }
        }
        auto& supported55 = result_.guardedPeriod55;
        if (supported55.available) {
            if (result_.samplesSeen < supported55.evidenceSample ||
                result_.samplesSeen < result_.guardedPeriod55YinEvidenceSample ||
                result_.samplesSeen < result_.guardedPeriod55CrossingEvidenceSample ||
                double(result_.samplesSeen - supported55.evidenceSample) >= supported55.periodSamples ||
                result_.samplesSeen - result_.guardedPeriod55YinEvidenceSample >= guardedPeriod55YinCadence_ ||
                double(result_.samplesSeen - result_.guardedPeriod55CrossingEvidenceSample) >= result_.guardedPeriod55CrossingPeriodSamples) clear55();
            else {
                supported55.evidenceAgeSamples = result_.samplesSeen - supported55.evidenceSample;
                supported55.supportNewestAgeSamples = double(supported55.evidenceAgeSamples);
                supported55.supportOldestAgeSamples = double(supported55.totalRequiredHistorySamples - 1) + supported55.supportNewestAgeSamples;
            }
        }
#endif
'''

OBSERVER='''#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
        const auto& s=b.guardedPeriod55;
        require(b.guardedPeriod55Queries<=1,"Guarded query work exceeded one candidate bound");queryHistogram[b.guardedPeriod55Queries]++;
        if(b.crossings.updated&&b.crossings.crossingDetected){++freshCrossings;crossingsWithoutShape+=!s.available;}
        if(b.guardedPeriod55Queries){
            const auto q=vox::AdaptiveVoiceTrackerTestAccess::shape(candidate,b.fullRangeSelection.periodSamples,std::size_t(std::ceil(rate/65.)));
            queryMaxPairs=std::max<std::uint64_t>(queryMaxPairs,q.comparisonPairs);
            if(!q.available)++queryUnavailable;else if(q.newestRms<=1.e-5||q.delayedRms<=1.e-5)++queryRmsRejected;
            else if(q.correlation<.975)++queryCorrelationRejected;else ++queryPassing;
        }
        observedQueries+=b.guardedPeriod55Queries;
        if(s.available){
            ++shapeFrames;if(firstShape<0)firstShape=n;
            require(s.source==vox::VoicePitchSource::guardedPeriodSupport55&&s.yinConfidence==0.&&s.integerMultipleAmbiguity&&s.lowerFundamentalUnexcluded,"Guarded support manufactured F0 certainty");
            require(s.frequencyHz==b.fullRangeSelection.frequencyHz&&s.periodSamples==b.fullRangeSelection.periodSamples,"Shape chose F0 instead of selected full-range YIN");
            require(b.fullRange.voiced&&b.fullRangeSelection.voiced&&b.fullRange.confidence>=.90&&b.fullRangeSelection.confidence>=.90&&
                b.fullRange.samplesSeen==b.samplesSeen&&b.fullRangeSelection.samplesSeen==b.samplesSeen&&
                b.fullRange.estimateSample==b.fullRangeSelection.estimateSample&&b.fullRangeSelection.estimateSample==b.guardedPeriod55YinEvidenceSample&&
                b.samplesSeen>=b.guardedPeriod55YinEvidenceSample&&b.samplesSeen-b.guardedPeriod55YinEvidenceSample<std::size_t(std::max(1.,std::round(rate/1500.)))&&
                b.fullRange.estimateSample>=b.fullRangeRequiredHistorySamples,"Guarded YIN history/identity/freshness failed");
            require(b.samplesSeen>=s.evidenceSample&&s.evidenceAgeSamples==b.samplesSeen-s.evidenceSample&&double(s.evidenceAgeSamples)<s.periodSamples&&
                b.samplesSeen>=b.guardedPeriod55CrossingEvidenceSample&&double(b.samplesSeen-b.guardedPeriod55CrossingEvidenceSample)<b.guardedPeriod55CrossingPeriodSamples,"Guarded strict expiry violated");
            require(s.frequencyHz>=110.&&s.frequencyHz<=1000.,"Guarded route bypassed global below-gate competition");
            require(s.evidenceSample!=b.samplesSeen||((b.crossings.updated&&b.crossings.crossingDetected)||(b.fullRange.updated&&b.fullRange.estimateSample==b.samplesSeen)),"Guarded route renewed without fresh observation");
            const bool newlyRouted=!b.confirmed.available;
            if(newlyRouted){
                ++routeFrames;const bool correct=truth>0.&&cents(s.frequencyHz,truth)<=35.;routeCorrect+=correct;routeWrong35+=truth>0.&&!correct;
                if(correct&&firstUseful<0)firstUseful=n;
                const auto oldest=std::size_t(std::ceil(s.supportOldestAgeSamples));const auto begin=std::max(epochStart,n>oldest?n-oldest:std::size_t(0));
                bool physical=true,hasPartial=false;for(std::size_t i=0;i<active.size();++i)if(partialPrefix[n+1][i]!=partialPrefix[begin][i]){
                    hasPartial=true;const double k=std::round(partialHz54[i]/s.frequencyHz);
                    physical=physical&&k>=1.&&std::abs(1200.*std::log2(partialHz54[i]/(k*s.frequencyHz)))<=35.;}
                const bool rawSilent=nonzeroPrefix[n+1]==nonzeroPrefix[begin];
                routePhysicalInvalid+=hasPartial&&!physical;routeLongerPhysical+=hasPartial&&physical&&!correct;
                routeCurrentSilent+=!(truth>0.);routeRawSupportSilent+=rawSilent;routeNoiseOnly+=noiseOnly;routeNoiseContaminated+=contaminated;
                if(firstNewRouteWitnesses.size()<8)firstNewRouteWitnesses.push_back({double(n),s.frequencyHz,double(s.evidenceAgeSamples),s.periodSamples,double(s.totalRequiredHistorySamples),double(correct),double(hasPartial&&physical),double(rawSilent)});
            }
        }
        previousShape=s.available;previousEvidence=s.evidenceSample;previousPeriod=s.periodSamples;
'''

def main():
    need(not HERE.exists(),'Fresh guarded55 source root required');HERE.mkdir();(HERE/'src').mkdir();(HERE/'shared-patches').mkdir()
    need(sha(OLD/'source-plan.json')=='a5a98da393f2eea31dcdd93e8c27822b33dd789ba0866bf0f12c438064547a92','Frozen54 source changed')
    failure=REPO/'evidence/blocked-pitch/dropout42/period-shape-tracker54-run01/result.json'
    failed=json.loads(failure.read_text());need(all(not failed['modes'][m]['component_acceptance']['passes_component_gate'] and failed['modes'][m]['component_acceptance']['negative_failure_frames']==801 for m in ['production','off']),'Retained54 failure binding changed')
    tracker=rename((OLD/'src/AdaptiveVoiceTracker.h').read_text())
    marker='#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55\n        // Only new observed crossings'
    start=tracker.index(marker);stop=tracker.index('        result_.selected = result_.confirmed.available ?',start)
    tracker=tracker[:start]+UPDATE+tracker[stop:]
    tracker=once(tracker,'    std::size_t guardedPeriod55Queries = 0;\n','    std::size_t guardedPeriod55Queries = 0;\n    std::uint64_t guardedPeriod55YinEvidenceSample = 0, guardedPeriod55CrossingEvidenceSample = 0;\n    double guardedPeriod55CrossingPeriodSamples = 0.;\n')
    tracker=once(tracker,'        y.estimateCadence = std::size_t(std::max(1., std::round(settings.sampleRate / 1500.)));\n','        y.estimateCadence = std::size_t(std::max(1., std::round(settings.sampleRate / 1500.)));\n#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55\n        guardedPeriod55YinCadence_ = y.estimateCadence;\n        guardedPeriod55MaxPairs_ = std::size_t(std::ceil(settings.sampleRate / 65.));\n#endif\n')
    tracker=once(tracker,'    bool close(double a, double b) const noexcept {\n',GUARD+'    bool close(double a, double b) const noexcept {\n')
    tracker=once(tracker,'    AdaptiveVoiceSettings settings_{};\n','    AdaptiveVoiceSettings settings_{};\n#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55\n    std::size_t guardedPeriod55YinCadence_ = 1, guardedPeriod55MaxPairs_ = 1;\n#endif\n')
    tracker=once(tracker,'// Default-off VoxShift period-support experiment; no altered YIN confidence.','// Default-off guarded full-range-YIN/crossing period-support experiment; legacy confirmation unchanged.')
    engine=rename((OLD/'src/LowLatencyVoiceEngine.h').read_text())
    engine=once(engine,'#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 || VOXSHIFT_TEST_SOURCE_CLOCK51 || VOXSHIFT_TEST_FRESH_ENTRY52 || VOXSHIFT_TEST_RELEASED_ENTRY53 || VOXSHIFT_TEST_PHYSICAL_PHASE54','#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 || VOXSHIFT_TEST_SOURCE_CLOCK51 || VOXSHIFT_TEST_FRESH_ENTRY52 || VOXSHIFT_TEST_RELEASED_ENTRY53 || VOXSHIFT_TEST_PHYSICAL_PHASE54 || VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54')
    (HERE/'src/AdaptiveVoiceTracker.h').write_text(tracker);(HERE/'src/LowLatencyVoiceEngine.h').write_text(engine)
    shutil.copyfile(OLD/'shared-patches/runtime_period_hints.hpp.patch',HERE/'shared-patches/runtime_period_hints.hpp.patch')
    probe=rename((OLD/'tracker-component54.cpp').read_text());probe=probe.replace('admission54','guarded55')
    start=probe.index('#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55\n        const auto& s=');stop=probe.index('#else\n        (void)noiseOnly;',start)
    probe=probe[:start]+OBSERVER+probe[stop:]
    a=probe.index('        std::vector<Case> cases{{"clean220"');b=probe.index('        std::cout<<std::setprecision',a)
    old=(DROP/'confidence-hysteresis04/confidence_release44.cpp').read_text();x=old.index('        std::vector<Case> cases{{"clean220"');z=old.index('        std::cout<<std::setprecision',x)
    probe=probe[:a]+old[x:z]+probe[b:]
    probe=once(probe,'unsigned count=0;for(double phase:{0.,.25})for(const auto& c:cases){','unsigned count=0;for(double rate:{44100.,48000.})for(double phase:{0.,.25})for(const auto& c:cases){')
    probe=once(probe,'runOld54(c,44100.,phase,','runOld54(c,rate,phase,')
    (HERE/'tracker-component55.cpp').write_text(probe)
    runner=(OLD/'tracker_component54.py').read_text()
    runner=runner.replace("HERE=Path(__file__).resolve().parent","HERE=Path(__file__).resolve().parent")
    runner=runner.replace("HERE/'source-plan.json'","HERE/'source-plan.json'").replace("HERE/'TRACKER_COMPONENT_PLAN.json'","HERE/'source-plan.json'")
    runner=runner.replace("source['revision']==2 and component['case_count']==28","source['revision']==1 and component['case_count']==76")
    runner=runner.replace('tracker-component54.cpp','tracker-component55.cpp').replace('tracker54.cpp','tracker55.cpp').replace('admission54','guarded55')
    runner=runner.replace('VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54','VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55')
    runner=runner.replace('period-shape54-on','guarded-period55-on').replace('case_count=28','case_count=76').replace("summary['case_count']==28 and len(summary['cases'])==28","summary['case_count']==76 and len(summary['cases'])==76")
    runner=runner.replace('complete_wall_bound_seconds=480','complete_wall_bound_seconds=600').replace('per_execute_bound_seconds=75','per_execute_bound_seconds=90')
    runner=runner.replace('same full68_still_required','same full68_still_required').replace('full_old68_still_required=True','full_old68_executed=True')
    runner=runner.replace('fixed28_component_completed','fixed76_component_completed')
    (HERE/'tracker_component55.py').write_text(runner)
    contract='''# Guarded period55: source proposal, not a qualified renderer\n\nThe shape-only54 route FAILED with801 newly routed known-component-invalid frames in each FP policy. Both the source and failure receipts remain unchanged. Guarded55 does not lower confidence, change the global search or tune a threshold to those failures. It uses the ordinary complete65–1000Hz raw YIN and selected-global YIN, each ready/voiced/RMS>1e-5/confidence>=.90, with the same current sample clock, same nonzero estimate identity and age strictly below the existing publication cadence. The selected global period includes below110Hz competition; a selected value below110 vetoes the alternative. Raw and global-selected frequency must agree within the existing35c. Nonfinite/negative CMNDF evidence cannot license this new route.\n\nCrossing intervals must have their existing support and consistency and agree with selected YIN within35c. Their source clock must be younger than their actual observed period. A fresh crossing or fresh YIN publication may trigger one bounded const shape query at the selected YIN period. Shape checks only current repeated-waveform/timing/amplitude support and never ranks the F0 candidates. Correlation>=.975 and both centered RMS>1e-5 are unchanged. The source labels this provisional period support with yinConfidence0; all old raw fields, CMNDF, stable counts, confirmation and selected fields remain unchanged. The engine uses the route only for Transpose while ordinary confirmation is absent; Quantize/Robot remain baseline.\n\nStore query, crossing and YIN source clocks separately. Cached eligibility expires at the earliest query-period, crossing-period or YIN-cadence boundary. Rejected fresh observations clear immediately. The required support is the union of full YIN history, crossing history and current query history; query freshness is not a claim that the older YIN window was newly measured. There is no old-frequency anchor renewal or known-F0 input. Reset/invalid input clears everything.\n\nThis cannot improve full-range cold readiness. It can only avoid the second stable publication after already-qualified full-range evidence; in the retained natural04/06 initial acquisitions that is at most29samples, approximately0.658ms at44.1k. It may have no useful benefit; that result must be accepted, not compensated by lower thresholds.\n\nThe component preserves the complete original68 recipes, samples, RNG order, both phases/rates, plus all eight44.1k new controls from failed54:76cases. The original/macro0/enabled roles and two FP policies remain. Every legacy field and published curve is compared directly; complete input and actual80Hz/10kHz-filtered streams are hashed. New wrong-F0, invalid known-component periods, silent support, noise-only and noise-contaminated counts remain separate. Any extra invalid/silent/noise-only route blocks promotion; correct early support on a declared positive is also required. A valid longer physical period is not correct F0. This is a tracker component; no rendered output, audio continuity, CPU/deadline, installed MPC or universal safety claim follows.\n\nThe query stays in an isolated DSP Lab source patch. Immutable publication/pin and maintained API/tests are mandatory before consumer integration. Root must review exact sources/plan before execution. No device/reference host/production/Git action is part of this proposal.\n'''
    (HERE/'CONTRACT.md').write_text(contract)
    plan=dict(schema='voxshift-guarded55-source-v1',revision=1,status='source_only_not_compiled_or_run',generator=ident(__file__),
        tracker=ident(HERE/'src/AdaptiveVoiceTracker.h'),engine=ident(HERE/'src/LowLatencyVoiceEngine.h'),probe=ident(HERE/'tracker-component55.cpp'),runner=ident(HERE/'tracker_component55.py'),
        shared_patch=ident(HERE/'shared-patches/runtime_period_hints.hpp.patch'),contract=ident(HERE/'CONTRACT.md'),failed_shape54_result=ident(failure),
        base54_plan=ident(OLD/'source-plan.json'),case_count=76,old68_unmodified=True,new_negative_controls_unchanged=True,
        selector='Existing full-range selected YIN including65Hz competition; no shape-based F0 ranking and no confidence reduction',
        positive_gate='At least one declared positive gains earlier correct observable-F0 support; no benefit stops axis',
        negative_gate='All prior wrong/silent/noise/weak-fundamental cases retained; any extra invalid known-component period, complete raw-support silence or pure-noise route blocks promotion',
        no_compile_run_device_reference_or_production_action=True)
    (HERE/'source-plan.json').write_text(json.dumps(plan,indent=2)+'\n');print(json.dumps(dict(source_plan=ident(HERE/'source-plan.json'))))

if __name__=='__main__':main()
