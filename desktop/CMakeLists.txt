cmake_minimum_required(VERSION 3.22)
project(VoxShiftDesktop VERSION 0.2.1 LANGUAGES C CXX)

option(VOXSHIFT_STUDIO_RENDERER "Build Studio with the Live adaptive-engine switch; OFF selects rolling-only development" ON)
option(VOXSHIFT_GUIDED_STEREO_RENDERER "Use independent guided stereo instead of the common rolling tracker" OFF)
option(VOXSHIFT_HYBRID_ANALYSIS_WORKER "Experimental detached YIN worker; requires common rolling paired-session" OFF)
if(VOXSHIFT_STUDIO_RENDERER AND VOXSHIFT_GUIDED_STEREO_RENDERER)
    message(FATAL_ERROR "Guided stereo requires VOXSHIFT_STUDIO_RENDERER=OFF")
endif()

set(VOXSHIFT_PROCESSOR_SOURCE "" CACHE FILEPATH
    "Optional experimental VoxShift processor .cpp; empty selects the canonical processor")
include(cmake/VoxShiftRuntimePolicy.cmake)
if(VOXSHIFT_HYBRID_ANALYSIS_WORKER)
    if(VOXSHIFT_STUDIO_RENDERER OR VOXSHIFT_GUIDED_STEREO_RENDERER OR
       NOT VOXSHIFT_RUNTIME_POLICY STREQUAL "paired-session" OR
       NOT "${VOXSHIFT_PROCESSOR_SOURCE}" STREQUAL "")
        message(FATAL_ERROR "Hybrid analysis requires canonical common rolling and VOXSHIFT_RUNTIME_POLICY=paired-session")
    endif()
    list(APPEND _voxshift_runtime_definitions VOXSHIFT_HYBRID_ANALYSIS_WORKER=1
        VOXSHIFT_RESEARCH_PITCH_BACKEND=6 VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1)
endif()
if(NOT "${VOXSHIFT_PROCESSOR_SOURCE}" STREQUAL "")
    get_filename_component(_voxshift_processor_source "${VOXSHIFT_PROCESSOR_SOURCE}" ABSOLUTE
        BASE_DIR "${CMAKE_CURRENT_SOURCE_DIR}")
    if(NOT EXISTS "${_voxshift_processor_source}" OR IS_DIRECTORY "${_voxshift_processor_source}")
        message(FATAL_ERROR "VOXSHIFT_PROCESSOR_SOURCE must name an existing processor source file")
    endif()
    set(_voxshift_default_processor 0)
    message(STATUS "VoxShift experimental processor: ${_voxshift_processor_source}")
else()
    if(VOXSHIFT_STUDIO_RENDERER)
        set(_voxshift_default_processor 1)
        message(STATUS "VoxShift explicit Studio processor")
    else()
        set(_voxshift_default_processor 0)
        if(VOXSHIFT_GUIDED_STEREO_RENDERER)
            message(STATUS "VoxShift independent guided rolling processor (zero output queue)")
        else()
            message(STATUS "VoxShift common-tracker rolling processor (zero output queue)")
        endif()
    endif()
endif()

set(JUCE_DIR "" CACHE PATH "JUCE 8.0.12 source checkout")
if(NOT EXISTS "${JUCE_DIR}/CMakeLists.txt")
    message(FATAL_ERROR "Set JUCE_DIR to a JUCE 8.0.12 source checkout")
endif()
find_package(DSPLab CONFIG QUIET)
if(NOT DSPLab_FOUND)
    find_package(Python3 COMPONENTS Interpreter REQUIRED)
    execute_process(COMMAND "${Python3_EXECUTABLE}" -c
        "from dsp_lab.cpp import cmake_dir; print(cmake_dir())"
        OUTPUT_VARIABLE _dsp_lab_cmake OUTPUT_STRIP_TRAILING_WHITESPACE
        RESULT_VARIABLE _dsp_lab_result)
    if(NOT _dsp_lab_result EQUAL 0)
        message(FATAL_ERROR "Install requirements-dsp-lab.txt in Python3_EXECUTABLE or set DSPLab_DIR")
    endif()
    find_package(DSPLab CONFIG REQUIRED PATHS "${_dsp_lab_cmake}" NO_DEFAULT_PATH)
endif()

voxshift_check_runtime_headers()
add_subdirectory("${JUCE_DIR}" "${CMAKE_BINARY_DIR}/JUCE" EXCLUDE_FROM_ALL)
juce_add_plugin(VoxShift
    COMPANY_NAME "FreqHeads"
    BUNDLE_ID "com.freqheads.voxshift"
    PLUGIN_MANUFACTURER_CODE FqHd
    PLUGIN_CODE FzhR
    FORMATS VST3
    PRODUCT_NAME "VoxShift"
    IS_SYNTH FALSE
    NEEDS_MIDI_INPUT FALSE
    NEEDS_MIDI_OUTPUT FALSE
    COPY_PLUGIN_AFTER_BUILD FALSE
    VST3_CATEGORIES Fx Pitch\ Shift)
target_sources(VoxShift PRIVATE PluginProcessor.cpp)
set(_voxshift_notices "${CMAKE_CURRENT_BINARY_DIR}/Content")
file(MAKE_DIRECTORY "${_voxshift_notices}")
configure_file("${CMAKE_CURRENT_SOURCE_DIR}/../LICENSE" "${_voxshift_notices}/VoxShift-MPC-SDK-LICENSE.txt" COPYONLY)
configure_file("${CMAKE_CURRENT_SOURCE_DIR}/../plugins/VoxShift/LICENSE" "${_voxshift_notices}/VoxShift-LICENSE.txt" COPYONLY)
configure_file("${CMAKE_CURRENT_SOURCE_DIR}/licenses/DSP-Lab-LICENSE.txt" "${_voxshift_notices}/DSP-Lab-LICENSE.txt" COPYONLY)
configure_file("${JUCE_DIR}/LICENSE.md" "${_voxshift_notices}/JUCE-LICENSE.md" COPYONLY)
configure_file("${CMAKE_CURRENT_SOURCE_DIR}/THIRD_PARTY_NOTICES.md" "${_voxshift_notices}/THIRD_PARTY_NOTICES.md" COPYONLY)
juce_add_bundle_resources_directory(VoxShift_VST3 "${_voxshift_notices}")
target_include_directories(VoxShift PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/../framework")
target_compile_features(VoxShift PRIVATE cxx_std_17)
# Match the MPC's production arithmetic. In particular do not enable fast-math,
# forced contraction changes, or LTO in this first desktop integration.
if(CMAKE_CXX_COMPILER_ID MATCHES "Clang|GNU")
    target_compile_options(VoxShift PRIVATE -O2 -fno-fast-math)
endif()
target_compile_definitions(VoxShift PUBLIC
    JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
target_compile_definitions(VoxShift PRIVATE VOXSHIFT_DEFAULT_PROCESSOR=${_voxshift_default_processor}
    VOXSHIFT_STUDIO_RENDERER=$<BOOL:${VOXSHIFT_STUDIO_RENDERER}>
    VOXSHIFT_GUIDED_STEREO_RENDERER=$<BOOL:${VOXSHIFT_GUIDED_STEREO_RENDERER}>
    ${_voxshift_runtime_definitions})
if(NOT "${VOXSHIFT_PROCESSOR_SOURCE}" STREQUAL "")
    target_compile_definitions(VoxShift PRIVATE VOXSHIFT_PROCESSOR_SOURCE="${_voxshift_processor_source}")
endif()
target_link_libraries(VoxShift PRIVATE DSPLab::runtime juce::juce_audio_utils
    PUBLIC juce::juce_recommended_config_flags juce::juce_recommended_warning_flags)
if(APPLE)
    # JUCE emits final VST3 metadata after the initial link/sign step.
    add_custom_command(TARGET VoxShift_VST3 POST_BUILD
        COMMAND /usr/bin/codesign --force --sign - "$<TARGET_BUNDLE_DIR:VoxShift_VST3>"
        VERBATIM)
endif()

include(CTest)
if(BUILD_TESTING)
    juce_add_console_app(VoxShiftAdapterTests PRODUCT_NAME "VoxShiftAdapterTests")
    target_sources(VoxShiftAdapterTests PRIVATE AdapterTests.cpp)
    target_include_directories(VoxShiftAdapterTests PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/../framework" "${JUCE_DIR}/modules")
    target_compile_features(VoxShiftAdapterTests PRIVATE cxx_std_17)
    if(CMAKE_CXX_COMPILER_ID MATCHES "Clang|GNU")
        target_compile_options(VoxShiftAdapterTests PRIVATE -O2 -fno-fast-math)
    endif()
    target_compile_definitions(VoxShiftAdapterTests PRIVATE
        JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0 JUCE_GLOBAL_MODULE_SETTINGS_INCLUDED=1
        VOXSHIFT_DEFAULT_PROCESSOR=${_voxshift_default_processor}
        VOXSHIFT_STUDIO_RENDERER=$<BOOL:${VOXSHIFT_STUDIO_RENDERER}>
        VOXSHIFT_GUIDED_STEREO_RENDERER=$<BOOL:${VOXSHIFT_GUIDED_STEREO_RENDERER}>
        ${_voxshift_runtime_definitions})
    if(NOT "${VOXSHIFT_PROCESSOR_SOURCE}" STREQUAL "")
        target_compile_definitions(VoxShiftAdapterTests PRIVATE VOXSHIFT_PROCESSOR_SOURCE="${_voxshift_processor_source}")
    endif()
    target_link_libraries(VoxShiftAdapterTests PRIVATE VoxShift DSPLab::runtime)
    add_test(NAME VoxShiftAdapter COMMAND VoxShiftAdapterTests)
endif()
