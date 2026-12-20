# Active round state

Prior merge request completed: DSP Lab PR2 main254dfffac099455a81f8aa846ba305ecf7974abe; VoxShift PR2 mainade2518187690329da1399bca12a56c3420974aa. Main script/skinreorg preserved. AllCIpassed beforemerge. Do not redeploy working MPC.

New100-agent round: branchcodex/formant-100 at /private/tmp/voxshift-formant-100; environment /private/tmp/voxshift-formant-env/bin/python; DSP Lab published pin ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634. Sourcefieldmacrotemplate SHA687d600afdebb6bca05bccfdc5db92226320a10b945b5d81f683451d7345dfed mustnotchange during72Aworkers. Userexplicitlyrequested100NEWagents;30launched sofar, next031. Available4concurrency includesroot, so3workersatonce. Spawnnewdistinctagents withforknone andinstructionsfile; don'treuseexistingagents tocountasnew.

Allocation001–008setupcompleted;009–08072TrackAgridworkers;081–0888neutral-wetTrackBcandidates;089–0946correctnessreview;095–0984frozenfinalistvalidation/listening;099–1002independentreview. agents.jsonmaintainsactualresults. Commonworkerinstructions file hascommands/safetyconstraints. Eachworkeronecandidate and42existingreference reuses. Useexec timeout200000, not1000. Originalreference/vocalsall nowDEVELOPMENT. Freshvalidationat/private/tmp/voxshift-f100-private-validation/manifest.json prepared006:6inputs, private/read-only; nooptimizersmayreadit. Do not inspectnewvalidationuntilatmost3finalistssource/binaryfrozen.

Parentpending: neutralstartupgenerativemodel (noaudiodata hardcoding) andTrackBColor.himplementationfromagent004coefficients;39mechanismprobe optionallycapturefromagent002plan;sourcefiletemplate7andcontroller8complete. NormalreferenceI/Olicensedallowedrequireescalated; no protected-code/DRM/decryption/unpacking/runtimeextraction. Prior ordinarymetadatalabelspointgrains/epochs butcoreprotected; do not resumeprotectedcodeanalysis.

Model004offline u=F*x; y=z0+0.9648510192601224u+0.24084195433059702DCblock1Hz(u²). Fdelay2408,25tapFIR,DCpole.9950680977800199 in /private/tmp/voxshift-f100-agent004/summary.json. Itpredictsvocal0at39.06dBSNR,noise28.40, butz0measuredstartuptrace, notgenerative. Agent005neutralcapturespaths/private/tmp/voxshift-f100-agent005. OriginalPSOLAalreadydelays2048, so residualfilterdelay360+FIR~11 givesreferencepeak2419. TrackBlatency/dry/bypassmustbeexplicitandcorrect; don'tsilentlytreatneutralunchangedasidentity.

References: priorstudy /private/tmp/voxshift-formant-lab/measurements/formant-baseline-48000-128 (42); phaseprobe /private/tmp/voxshift-formant-lab/measurements/formant-period-phase-probe; oldvocal0/1 /Users/cnolet/Documents/ChatGPT/VoxShift Plugin/measurements/vocal-inputs. Newcoreprobeplan /private/tmp/voxshift-f100-agent002/probe-plan.json (39pairsmax54). AllgenericinfrastructureinDSP Lab; pluginadapters/matrix/equationslocal. Finish100roundboundedbudgetandonefreshvalidationpass; truthfullyreportnotidentityunlessevidenceestablishesit. Keepdefault/installedpluginunchangedwithoutnewexplicitdeployment.


UPDATE: unique agents001..075 plus081,082,083,084,090 launched=80; nextA076. 073..075currentlyrunning. Bv1ABIreportbugfixed inV2actualPluginInfo; use/private/tmp/voxshift-f100-wet-v2 projects/manifest. B081V2report, B082-v2(actual42byteequalaudioold), B083,B084completed. B084score−5.2292, B082−4.7584, B081−3.9031, B083−4.2927. Generatorcomparison/formant100_wet.py now DSPsha/writeimports. Color/startup paramsunchanged. B085..088needbestAselectedAFTERall72grid; commandgenerator --best-parent N. Agents089,091..100notlaunched. 090new39probeboardcompleteat/private/tmp/voxshift-f100-mechanism; reuseverified39pairs, sourceadaptercomparison/formant100_probes.py. Freshvalidationstillunread. Bothpreviousmergesdoneandlocalmainfastforwardedade2518.

## Completed after resume

All100distinct agents completed. All80declared development candidates scored.
Frozen finalists B088/B086/B087 each completed42fresh cases after source/binary
freeze; no tuning or post-validation reselection. Raw/fixed and nonzero results
are preserved in fresh-validation.json, with independent reconstruction of all12
aggregate scores. One launcher interruption preceded any candidate render; no
successfully rendered case repeated. Three blind32trial sessions are prepared;
no listener results exist. Independent100review recommends research-only.
All16plugin tests pass with actual native model builds. Skin tests4pass/4skip
(previousbuild/generatedassets unavailable in this isolated checkout). Default
and prior zero-macro PSOLA preservation checks pass. No new DSP Lab code was
needed; shared infrastructure and exact pin reused. Installed MPC unchanged.
Research source, scalar evidence and API documentation are ready for branch
publication. No sonic identity or hardware readiness claim is made.
