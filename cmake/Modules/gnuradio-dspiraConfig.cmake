find_package(PkgConfig)

PKG_CHECK_MODULES(PC_GR_DSPIRA gnuradio-dspira)

FIND_PATH(
    GR_DSPIRA_INCLUDE_DIRS
    NAMES gnuradio/dspira/api.h
    HINTS $ENV{DSPIRA_DIR}/include
        ${PC_DSPIRA_INCLUDEDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/include
          /usr/local/include
          /usr/include
)

FIND_LIBRARY(
    GR_DSPIRA_LIBRARIES
    NAMES gnuradio-dspira
    HINTS $ENV{DSPIRA_DIR}/lib
        ${PC_DSPIRA_LIBDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/lib
          ${CMAKE_INSTALL_PREFIX}/lib64
          /usr/local/lib
          /usr/local/lib64
          /usr/lib
          /usr/lib64
          )

include("${CMAKE_CURRENT_LIST_DIR}/gnuradio-dspiraTarget.cmake")

INCLUDE(FindPackageHandleStandardArgs)
FIND_PACKAGE_HANDLE_STANDARD_ARGS(GR_DSPIRA DEFAULT_MSG GR_DSPIRA_LIBRARIES GR_DSPIRA_INCLUDE_DIRS)
MARK_AS_ADVANCED(GR_DSPIRA_LIBRARIES GR_DSPIRA_INCLUDE_DIRS)
