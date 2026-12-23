find_package(PkgConfig)

PKG_CHECK_MODULES(PC_GR_RAIL gnuradio-rail)

FIND_PATH(
    GR_RAIL_INCLUDE_DIRS
    NAMES gnuradio/rail/api.h
    HINTS $ENV{RAIL_DIR}/include
        ${PC_RAIL_INCLUDEDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/include
          /usr/local/include
          /usr/include
)

FIND_LIBRARY(
    GR_RAIL_LIBRARIES
    NAMES gnuradio-rail
    HINTS $ENV{RAIL_DIR}/lib
        ${PC_RAIL_LIBDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/lib
          ${CMAKE_INSTALL_PREFIX}/lib64
          /usr/local/lib
          /usr/local/lib64
          /usr/lib
          /usr/lib64
          )

include("${CMAKE_CURRENT_LIST_DIR}/gnuradio-railTarget.cmake")

INCLUDE(FindPackageHandleStandardArgs)
FIND_PACKAGE_HANDLE_STANDARD_ARGS(GR_RAIL DEFAULT_MSG GR_RAIL_LIBRARIES GR_RAIL_INCLUDE_DIRS)
MARK_AS_ADVANCED(GR_RAIL_LIBRARIES GR_RAIL_INCLUDE_DIRS)
