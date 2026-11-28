cmake_minimum_required(VERSION 3.20)
project(DevToolsDependencyConsumer LANGUAGES C CXX)
# Extract the generated native.zip into KIT_ROOT first. No FetchContent/restore.
set(KIT_ROOT "" CACHE PATH "Extracted reviewed source kit")
set(VENDOR "${KIT_ROOT}/development/vendor")
if(NOT EXISTS "${VENDOR}/cjson/cJSON.c")
  message(FATAL_ERROR "KIT_ROOT must identify the extracted reviewed native.zip")
endif()
add_executable(dependency-consumer consumer.cpp "${VENDOR}/cjson/cJSON.c")
target_compile_features(dependency-consumer PRIVATE cxx_std_17)
target_include_directories(dependency-consumer PRIVATE
  "${VENDOR}/doctest" "${VENDOR}/cjson" "${VENDOR}/uthash/src"
  "${VENDOR}/qoi" "${VENDOR}/nlohmann-json/single_include")
enable_testing()
add_test(NAME dependency-roundtrips COMMAND dependency-consumer)
add_test(NAME failure-detection COMMAND dependency-consumer --intentional-failure)
set_tests_properties(failure-detection PROPERTIES WILL_FAIL TRUE)
