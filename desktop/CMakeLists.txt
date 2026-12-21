cmake_minimum_required(VERSION 3.22)
project(FatstackDesktop VERSION 1.1.0 LANGUAGES C CXX)


# Runtime headers are a build dependency only; compiled plugins embed the code.
# An explicit DSPLab_DIR/CMAKE_PREFIX_PATH supports a Python-free C++ install.
find_package(DSPLab CONFIG QUIET)
if(NOT DSPLab_FOUND)
  find_package(Python3 COMPONENTS Interpreter REQUIRED)
  execute_process(COMMAND "${Python3_EXECUTABLE}" -c "from dsp_lab.cpp import cmake_dir; print(cmake_dir())"
    OUTPUT_VARIABLE _dsp_lab_cmake OUTPUT_STRIP_TRAILING_WHITESPACE RESULT_VARIABLE _dsp_lab_result)
  if(NOT _dsp_lab_result EQUAL 0)
    message(FATAL_ERROR "Install the pinned requirements-dsp-lab.txt or set DSPLab_DIR")
  endif()
  find_package(DSPLab CONFIG REQUIRED PATHS "${_dsp_lab_cmake}" NO_DEFAULT_PATH)
endif()

set(JUCE_DIR "" CACHE PATH "JUCE source checkout (tested with 8.0.12)")
set(MPC_SDK_DIR "" CACHE PATH "MPC Plugin SDK source checkout")
if(NOT EXISTS "${JUCE_DIR}/CMakeLists.txt" OR NOT EXISTS "${MPC_SDK_DIR}/framework/mpc_plugin.h")
    message(FATAL_ERROR "Set JUCE_DIR and MPC_SDK_DIR to their source checkouts")
endif()
add_subdirectory("${JUCE_DIR}" "${CMAKE_BINARY_DIR}/JUCE" EXCLUDE_FROM_ALL)
juce_add_plugin(FATSTACK
    COMPANY_NAME "FreqHeads"
    BUNDLE_ID "com.coreynolet.fatstack"
    PLUGIN_MANUFACTURER_CODE Cnlt
    PLUGIN_CODE CnFs
    FORMATS VST3
    PRODUCT_NAME "Fatstack"
    IS_SYNTH FALSE
    NEEDS_MIDI_INPUT FALSE
    NEEDS_MIDI_OUTPUT FALSE
    COPY_PLUGIN_AFTER_BUILD FALSE
    VST3_CATEGORIES Fx Distortion)
target_sources(FATSTACK PRIVATE PluginProcessor.cpp)
juce_add_bundle_resources_directory(FATSTACK_VST3 "${CMAKE_CURRENT_SOURCE_DIR}/../plugins/Fatstack/Content")
target_include_directories(FATSTACK PRIVATE "${MPC_SDK_DIR}/framework")
target_compile_features(FATSTACK PRIVATE cxx_std_17)
# Preserve the measured Float rounding boundaries in the SDK and processor.
if(CMAKE_CXX_COMPILER_ID MATCHES "Clang|GNU")
    target_compile_options(FATSTACK PRIVATE -fno-fast-math -fno-associative-math -ffp-contract=off)
endif()
target_compile_definitions(FATSTACK PUBLIC
    JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
target_link_libraries(FATSTACK PRIVATE DSPLab::runtime juce::juce_audio_utils
    PUBLIC juce::juce_recommended_config_flags juce::juce_recommended_warning_flags)

juce_add_console_app(FatstackValidate PRODUCT_NAME "FatstackValidate")
set_target_properties(FatstackValidate PROPERTIES EXCLUDE_FROM_ALL TRUE)
target_sources(FatstackValidate PRIVATE Validate.cpp)
target_compile_features(FatstackValidate PRIVATE cxx_std_17)
target_compile_definitions(FatstackValidate PRIVATE
    JUCE_PLUGINHOST_VST3=1 JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0)
target_link_libraries(FatstackValidate PRIVATE juce::juce_audio_utils)

juce_add_console_app(FatstackRender PRODUCT_NAME "FatstackRender")
set_target_properties(FatstackRender PROPERTIES EXCLUDE_FROM_ALL TRUE)
target_sources(FatstackRender PRIVATE OfflineRender.cpp)
target_compile_features(FatstackRender PRIVATE cxx_std_17)
target_compile_definitions(FatstackRender PRIVATE
    JUCE_PLUGINHOST_VST3=1 JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0)
target_link_libraries(FatstackRender PRIVATE juce::juce_audio_utils)

# Regression for saved plain Gain states and normalized transport. Excluded
# from normal plugin builds; run explicitly with an output JSON path.
juce_add_console_app(FatstackGainStateTest PRODUCT_NAME "FatstackGainStateTest")
set_target_properties(FatstackGainStateTest PROPERTIES EXCLUDE_FROM_ALL TRUE)
target_sources(FatstackGainStateTest PRIVATE GainStateTest.cpp)
target_include_directories(FatstackGainStateTest PRIVATE "${MPC_SDK_DIR}/framework")
target_compile_features(FatstackGainStateTest PRIVATE cxx_std_17)
if(CMAKE_CXX_COMPILER_ID MATCHES "Clang|GNU")
    target_compile_options(FatstackGainStateTest PRIVATE -fno-fast-math -fno-associative-math -ffp-contract=off)
endif()
target_compile_definitions(FatstackGainStateTest PRIVATE
    JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
target_link_libraries(FatstackGainStateTest PRIVATE DSPLab::runtime juce::juce_audio_utils)

# JUCE creates moduleinfo.json after its initial signature check. Include that
# final generated resource in the local ad-hoc signature.
if(APPLE)
    add_custom_command(TARGET FATSTACK_VST3 POST_BUILD
        COMMAND /usr/bin/codesign --force --sign - "$<TARGET_BUNDLE_DIR:FATSTACK_VST3>"
        VERBATIM)
endif()
