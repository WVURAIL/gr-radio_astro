find_package(PkgConfig)

PKG_CHECK_MODULES(PC_GR_RADIO_ASTRO gnuradio-radio_astro)

FIND_PATH(
    GR_RADIO_ASTRO_INCLUDE_DIRS
    NAMES gnuradio/radio_astro/api.h
    HINTS $ENV{RADIO_ASTRO_DIR}/include
        ${PC_GR_RADIO_ASTRO_INCLUDEDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/include
          /usr/local/include
          /usr/include
)

FIND_LIBRARY(
    GR_RADIO_ASTRO_LIBRARIES
    NAMES gnuradio-radio_astro
    HINTS $ENV{RADIO_ASTRO_DIR}/lib
        ${PC_GR_RADIO_ASTRO_LIBDIR}
    PATHS ${CMAKE_INSTALL_PREFIX}/lib
          ${CMAKE_INSTALL_PREFIX}/lib64
          /usr/local/lib
          /usr/local/lib64
          /usr/lib
          /usr/lib64
          )

include("${CMAKE_CURRENT_LIST_DIR}/gnuradio-radio_astroTarget.cmake")

INCLUDE(FindPackageHandleStandardArgs)
FIND_PACKAGE_HANDLE_STANDARD_ARGS(GR_RADIO_ASTRO DEFAULT_MSG GR_RADIO_ASTRO_LIBRARIES GR_RADIO_ASTRO_INCLUDE_DIRS)
MARK_AS_ADVANCED(GR_RADIO_ASTRO_LIBRARIES GR_RADIO_ASTRO_INCLUDE_DIRS)
