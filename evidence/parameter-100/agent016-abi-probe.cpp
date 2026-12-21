#include <cstddef>
#include <iostream>
#include "mpc_vst2_abi.h"
#include "Parameter100Engine.h"
int main(){
std::cout << "{\"version\":1,\"pointer_bytes\":" << sizeof(void*) << ",\"observation_bytes\":" << sizeof(vox::P100Observation) << ",\"observation_alignment\":" << alignof(vox::P100Observation) << ",\"effect_bytes\":" << sizeof(AEffect) << ",\"effect_object_offset\":" << offsetof(AEffect,object) << ",\"effect_object_semantics\":\"mpc::Plugin*\",\"fields\":{";
std::cout << "\"version\":{\"offset\":" << offsetof(vox::P100Observation,version) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->version) << "}";
std::cout << ",\"bytes\":{\"offset\":" << offsetof(vox::P100Observation,bytes) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->bytes) << "}";
std::cout << ",\"samples\":{\"offset\":" << offsetof(vox::P100Observation,samples) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->samples) << "}";
std::cout << ",\"sourceTicks\":{\"offset\":" << offsetof(vox::P100Observation,sourceTicks) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->sourceTicks) << "}";
std::cout << ",\"counterOverflowResets\":{\"offset\":" << offsetof(vox::P100Observation,counterOverflowResets) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->counterOverflowResets) << "}";
std::cout << ",\"analysisCrossings\":{\"offset\":" << offsetof(vox::P100Observation,analysisCrossings) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->analysisCrossings) << "}";
std::cout << ",\"synthesisCrossings\":{\"offset\":" << offsetof(vox::P100Observation,synthesisCrossings) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->synthesisCrossings) << "}";
std::cout << ",\"seeds\":{\"offset\":" << offsetof(vox::P100Observation,seeds) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->seeds) << "}";
std::cout << ",\"grainContributions\":{\"offset\":" << offsetof(vox::P100Observation,grainContributions) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->grainContributions) << "}";
std::cout << ",\"qualifiedSamples\":{\"offset\":" << offsetof(vox::P100Observation,qualifiedSamples) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->qualifiedSamples) << "}";
std::cout << ",\"fallbackSamples\":{\"offset\":" << offsetof(vox::P100Observation,fallbackSamples) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->fallbackSamples) << "}";
std::cout << ",\"acquisitionSamples\":{\"offset\":" << offsetof(vox::P100Observation,acquisitionSamples) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->acquisitionSamples) << "}";
std::cout << ",\"unvoicedSamples\":{\"offset\":" << offsetof(vox::P100Observation,unvoicedSamples) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->unvoicedSamples) << "}";
std::cout << ",\"unsupportedSamples\":{\"offset\":" << offsetof(vox::P100Observation,unsupportedSamples) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->unsupportedSamples) << "}";
std::cout << ",\"lowWeightSamples\":{\"offset\":" << offsetof(vox::P100Observation,lowWeightSamples) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->lowWeightSamples) << "}";
std::cout << ",\"divisionGuards\":{\"offset\":" << offsetof(vox::P100Observation,divisionGuards) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->divisionGuards) << "}";
std::cout << ",\"staleReads\":{\"offset\":" << offsetof(vox::P100Observation,staleReads) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->staleReads) << "}";
std::cout << ",\"futureReads\":{\"offset\":" << offsetof(vox::P100Observation,futureReads) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->futureReads) << "}";
std::cout << ",\"negativePrehistoryReads\":{\"offset\":" << offsetof(vox::P100Observation,negativePrehistoryReads) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->negativePrehistoryReads) << "}";
std::cout << ",\"capacityFailures\":{\"offset\":" << offsetof(vox::P100Observation,capacityFailures) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->capacityFailures) << "}";
std::cout << ",\"anchorAgeFailures\":{\"offset\":" << offsetof(vox::P100Observation,anchorAgeFailures) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->anchorAgeFailures) << "}";
std::cout << ",\"invalidRateSamples\":{\"offset\":" << offsetof(vox::P100Observation,invalidRateSamples) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->invalidRateSamples) << "}";
std::cout << ",\"generationMismatches\":{\"offset\":" << offsetof(vox::P100Observation,generationMismatches) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->generationMismatches) << "}";
std::cout << ",\"sourceTimeDiscontinuities\":{\"offset\":" << offsetof(vox::P100Observation,sourceTimeDiscontinuities) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->sourceTimeDiscontinuities) << "}";
std::cout << ",\"activeGrains\":{\"offset\":" << offsetof(vox::P100Observation,activeGrains) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->activeGrains) << "}";
std::cout << ",\"maximumGrains\":{\"offset\":" << offsetof(vox::P100Observation,maximumGrains) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->maximumGrains) << "}";
std::cout << ",\"historySamples\":{\"offset\":" << offsetof(vox::P100Observation,historySamples) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->historySamples) << "}";
std::cout << ",\"inputClock\":{\"offset\":" << offsetof(vox::P100Observation,inputClock) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->inputClock) << "}";
std::cout << ",\"sourceClock\":{\"offset\":" << offsetof(vox::P100Observation,sourceClock) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->sourceClock) << "}";
std::cout << ",\"minimumRead\":{\"offset\":" << offsetof(vox::P100Observation,minimumRead) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->minimumRead) << "}";
std::cout << ",\"maximumRead\":{\"offset\":" << offsetof(vox::P100Observation,maximumRead) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->maximumRead) << "}";
std::cout << ",\"rate\":{\"offset\":" << offsetof(vox::P100Observation,rate) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->rate) << "}";
std::cout << ",\"delay\":{\"offset\":" << offsetof(vox::P100Observation,delay) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->delay) << "}";
std::cout << ",\"halfSupport\":{\"offset\":" << offsetof(vox::P100Observation,halfSupport) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->halfSupport) << "}";
std::cout << ",\"maximumAnchorAge\":{\"offset\":" << offsetof(vox::P100Observation,maximumAnchorAge) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->maximumAnchorAge) << "}";
std::cout << ",\"minimumQualifiedWeight\":{\"offset\":" << offsetof(vox::P100Observation,minimumQualifiedWeight) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->minimumQualifiedWeight) << "}";
std::cout << ",\"maximumWeight\":{\"offset\":" << offsetof(vox::P100Observation,maximumWeight) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->maximumWeight) << "}";
std::cout << ",\"latestP\":{\"offset\":" << offsetof(vox::P100Observation,latestP) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->latestP) << "}";
std::cout << ",\"latestF\":{\"offset\":" << offsetof(vox::P100Observation,latestF) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->latestF) << "}";
std::cout << ",\"latestAnalysisHz\":{\"offset\":" << offsetof(vox::P100Observation,latestAnalysisHz) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->latestAnalysisHz) << "}";
std::cout << ",\"latestAnchorAge\":{\"offset\":" << offsetof(vox::P100Observation,latestAnchorAge) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->latestAnchorAge) << "}";
std::cout << ",\"maximumKernelAbsOffset\":{\"offset\":" << offsetof(vox::P100Observation,maximumKernelAbsOffset) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->maximumKernelAbsOffset) << "}";
std::cout << ",\"maximumReadExcursion\":{\"offset\":" << offsetof(vox::P100Observation,maximumReadExcursion) << ",\"bytes\":" << sizeof(((vox::P100Observation*)nullptr)->maximumReadExcursion) << "}";
std::cout << "}}\n";
}
