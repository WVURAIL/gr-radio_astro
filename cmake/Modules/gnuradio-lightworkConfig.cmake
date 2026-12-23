find_package(PkgConfig)

PKG_CHECK_MODULES(PC_GR_LIGHTWORK gnuradio-lightwork)

FIND_PATH(
    GR_LIGHTWORK_INCLUDE_DIRS
    NAMES gnuradio/lightwork/api.h
    HINTS $ENV{LIGHTWORK_DIR}/include
        ${PC_LIGHTWORK_INCLUDEDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/include
          /usr/local/include
          /usr/include
)

FIND_LIBRARY(
    GR_LIGHTWORK_LIBRARIES
    NAMES gnuradio-lightwork
    HINTS $ENV{LIGHTWORK_DIR}/lib
        ${PC_LIGHTWORK_LIBDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/lib
          ${CMAKE_INSTALL_PREFIX}/lib64
          /usr/local/lib
          /usr/local/lib64
          /usr/lib
          /usr/lib64
          )

include("${CMAKE_CURRENT_LIST_DIR}/gnuradio-lightworkTarget.cmake")

INCLUDE(FindPackageHandleStandardArgs)
FIND_PACKAGE_HANDLE_STANDARD_ARGS(GR_LIGHTWORK DEFAULT_MSG GR_LIGHTWORK_LIBRARIES GR_LIGHTWORK_INCLUDE_DIRS)
MARK_AS_ADVANCED(GR_LIGHTWORK_LIBRARIES GR_LIGHTWORK_INCLUDE_DIRS)
