// Native/VST3 Live engine composition. SPDX-License-Identifier: MIT
#pragma once

// Explicit rolling and alternate-formant research builds retain their declared
// build-time engine. Ordinary Studio builds provide the runtime Live switch.
#ifndef VOXSHIFT_RUNTIME_LIVE_ENGINE
#define VOXSHIFT_RUNTIME_LIVE_ENGINE (VOXSHIFT_STUDIO_RENDERER && VOXSHIFT_EXPERIMENTAL_FORMANT == 0)
#endif
#if VOXSHIFT_RUNTIME_LIVE_ENGINE != 0 && VOXSHIFT_RUNTIME_LIVE_ENGINE != 1
#error Runtime_live_engine_requires_0_or_1
#endif
#if VOXSHIFT_RUNTIME_LIVE_ENGINE && (!VOXSHIFT_STUDIO_RENDERER || VOXSHIFT_EXPERIMENTAL_FORMANT != 0)
#error Runtime_live_engine_requires_standard_Studio_composition
#endif

#if VOXSHIFT_RUNTIME_LIVE_ENGINE
#include "VoxShiftRollingSettings.h"
#include <memory>
#endif
