// VoxShift-specific load/close checks through the existing SDK dynamic loader.
// SPDX-License-Identifier: MIT
#define main voxshift_unused_sdk_main
#include "../scripts/host-sim/host_sim.cpp"
#undef main
#include <array>
#include <stdexcept>
#if !defined(_WIN32)
#include <sys/resource.h>
#endif

namespace {
constexpr int profileMagic = ('V' << 24) | ('x' << 16) | ('H' << 8) | 'p';
void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}
VstIntPtr profile(Plug& plugin, int field) {
    return disp(plugin.e, effVendorSpecific, profileMagic, field);
}
void check(Plug& plugin, bool enabled, int sessions, bool active) {
    require(plugin.e->uniqueID == (('F' << 24) | ('z' << 16) | ('h' << 8) | 'R'), "Native UID changed");
    require(plugin.e->numParams == 14 && plugin.e->numPrograms == 7, "Native14/7 schema changed");
    // The dynamic ABI exposes names/order, while the compiled native probe
    // separately checks the original thirteen stable IDs and appended live ID.
    constexpr std::array<const char*,14> names{"Output","Pitch","Formant","Link","Mode","Drive","Mix","Bypass",
        "Output Meter L","Output Meter R","Preset","Output Clip L","Output Clip R","Live"};
    for(std::size_t index=0;index<names.size();++index)
        require(getStr(plugin.e,effGetParamName,VstInt32(index))==names[index],"Native parameter name/order changed");
    require(getParam(plugin.e,13)==0.f,"Appended native Live must default off");
    require(disp(plugin.e,effCanBeAutomated,13)==0,"Appended native Live must remain non-automatable");
    require(profile(plugin, 0) == (enabled ? 1 : 0), "Profile capability differs");
    if (!enabled) return;
    require(profile(plugin, 1) == (active ? 1 : 0), "Profile readiness differs");
    require(profile(plugin, 11) == sessions, "Session count differs");
    for (int field : {2, 3, 4, 5, 6, 7, 16, 17, 18})
        require(profile(plugin, field) == 0, "No-audio load sequence reported callbacks/errors/collisions");
}
}

int main(int argc, char** argv) {
    try {
        require(argc == 3, "Supply native library and profile-enabled 0/1");
        const bool enabled = std::string(argv[2]) == "1";
#if !defined(_WIN32)
        const rlimit noCore{0, 0};
        require(setrlimit(RLIMIT_CORE, &noCore) == 0, "Could not disable core dumps");
#endif
        installCrashHandlers();
        Report report;
        report.print = false;
        int totalSessions = 0;
        constexpr int cycles = 32;
        for (int cycle = 0; cycle < cycles; ++cycle) {
            Plug plugin;
            plugin.path = argv[1];
            const int variant = cycle % 4;
            int sessions = 0;
            try {
                if (variant == 0) {
                    // Construction followed by close, without effOpen or prepare.
                    plugin.lib = openLibrary(plugin.path);
                    require(plugin.lib.entry, "Library entry missing");
                    plugin.e = plugin.lib.entry(&hostCallback);
                    require(plugin.e, "Factory failed");
                    g.effect = plugin.e;
                    check(plugin, enabled, 0, false);
                } else {
                    require(mpcLoad(plugin, report, 44100., 128), "SDK load failed");
                    sessions = 1;
                    check(plugin, enabled, sessions, true);
                    if (variant == 2) {
                        mpcPrepare(plugin, 44100., 128);
                        check(plugin, enabled, sessions, true);
                        for (int block : {256, 128}) {
                            mpcReprepare(plugin, block);
                            check(plugin, enabled, ++sessions, true);
                        }
                    } else if (variant == 3) {
                        for (int repeat = 0; repeat < 3; ++repeat) {
                            disp(plugin.e, effMainsChanged, 0, 0);
                            check(plugin, enabled, sessions, false);
                            disp(plugin.e, effMainsChanged, 0, 1);
                            ++sessions;
                            // Repeated open/resume must not create another worker.
                            disp(plugin.e, effOpen);
                            disp(plugin.e, effMainsChanged, 0, 1);
                            check(plugin, enabled, sessions, true);
                        }
                    }
                }
                totalSessions += enabled ? sessions : 0;
                mpcClose(plugin); // SDK stop/suspend/close and dlclose; no later plugin access.
                require(!plugin.e && !plugin.lib.handle && !g.effect, "SDK teardown retained a host handle");
            } catch (...) {
                if (plugin.e) mpcClose(plugin);
                else closeLibrary(plugin.lib);
                throw;
            }
        }
        require(report.fails == 0, "SDK loader reported failures");
        std::printf("{\"passed\":true,\"cycles\":%d,\"profile_enabled\":%s,\"expected_final_sessions\":%d,"
                    "\"audio_callbacks\":0,\"core_dumps_enabled\":false,\"sdk_loader_used\":true,"
                    "\"dlclose_requested_each_cycle\":true,\"actual_mapping_unload_verified\":false,"
                    "\"hardware_or_timing_claim\":false}\n", cycles, enabled ? "true" : "false", totalSessions);
        return 0;
    } catch (const std::exception& error) {
        std::fprintf(stderr, "VoxShift loader lifecycle: %s\n", error.what());
        return 1;
    }
}
