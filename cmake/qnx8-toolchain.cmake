# CMake toolchain file for QNX SDP 8.0 (x86_64 or aarch64le).
# Usage:
#   source ~/qnx800/qnxsdp-env.sh
#   cmake -B build -DCMAKE_TOOLCHAIN_FILE=cmake/qnx8-toolchain.cmake -DQNX_ARCH=x86_64 ...
#   cmake -B build -DCMAKE_TOOLCHAIN_FILE=cmake/qnx8-toolchain.cmake -DQNX_ARCH=aarch64le ...

set(CMAKE_SYSTEM_NAME QNX)
set(CMAKE_SYSTEM_VERSION 8.0.0)

if(NOT DEFINED QNX_ARCH OR "${QNX_ARCH}" STREQUAL "")
    set(QNX_ARCH "x86_64" CACHE STRING "QNX target architecture (x86_64 or aarch64le)")
endif()

if("${QNX_ARCH}" STREQUAL "aarch64le")
    set(CMAKE_SYSTEM_PROCESSOR aarch64)
    set(QNX_C_TARGET   "gcc_ntoaarch64le")
    set(QNX_CXX_TARGET "gcc_ntoaarch64le_gpp")
    set(QNX_BIN_PREFIX "ntoaarch64")
else()
    set(CMAKE_SYSTEM_PROCESSOR x86_64)
    set(QNX_C_TARGET   "gcc_ntox86_64")
    set(QNX_CXX_TARGET "gcc_ntox86_64_gpp")
    set(QNX_BIN_PREFIX "ntox86_64")
endif()

set(QNX_HOST "$ENV{QNX_HOST}")
set(QNX_TARGET "$ENV{QNX_TARGET}")
if("${QNX_HOST}" STREQUAL "" OR "${QNX_TARGET}" STREQUAL "")
    message(FATAL_ERROR "QNX_HOST / QNX_TARGET not set. Run 'source ~/qnx800/qnxsdp-env.sh' first.")
endif()

set(CMAKE_C_COMPILER   "${QNX_HOST}/usr/bin/qcc")
set(CMAKE_C_COMPILER_TARGET   "${QNX_C_TARGET}")
set(CMAKE_CXX_COMPILER "${QNX_HOST}/usr/bin/q++")
set(CMAKE_CXX_COMPILER_TARGET "${QNX_CXX_TARGET}")
set(CMAKE_ASM_COMPILER "${QNX_HOST}/usr/bin/qcc")
set(CMAKE_ASM_COMPILER_TARGET "${QNX_C_TARGET}")
set(CMAKE_AR     "${QNX_HOST}/usr/bin/${QNX_BIN_PREFIX}-ar"     CACHE FILEPATH "ar")
set(CMAKE_RANLIB "${QNX_HOST}/usr/bin/${QNX_BIN_PREFIX}-ranlib" CACHE FILEPATH "ranlib")

# QNX headers expose POSIX + GNU extensions cleanly with _QNX_SOURCE / _POSIX_C_SOURCE
add_compile_definitions(_QNX_SOURCE)

set(CMAKE_FIND_ROOT_PATH "${QNX_TARGET}")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
