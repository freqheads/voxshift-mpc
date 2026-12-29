// Syntax-only positive; set version BEFORE engine include.
#define VOXSHIFT_TARGET_POWER58_OBSERVER_API 1
#define VOXSHIFT_TARGET_POWER59_OBSERVER_VERSION 1
#include <LowLatencyVoiceEngine.h>
#include <ostream>
namespace vox {struct RealtimeEngineTestAccess {
#include "power59_observer.inc"
};}
static_assert(vox::RealtimeEngineTestAccess::Power59Columns==40,"40 columns required");
static_assert(vox::RealtimeEngineTestAccess::Power59Reasons==11,"11 counters required");
int main(){return 0;}
