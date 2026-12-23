cmake_minimum_required(VERSION 3.16)
project(lightwork-software VERSION 1.0 LANGUAGES CXX)

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

find_package(Gnuradio "3.10" REQUIRED COMPONENTS runtime)
include(GrPython)
# GNU Radio's own pybind11, not one from an active Python environment such as conda
find_package(pybind11 REQUIRED NO_SYSTEM_ENVIRONMENT_PATH)
include(GrPybind)

set(CPP_BLOCKS detect vmedian)    # compiled into one Python module below
set(PYTHON_BLOCKS ra_ascii_sink ra_event_log ra_event_sink ra_integrate ra_vave ra_vmedian)
set(PYTHON_HELPERS __init__ angles filters jdutil radioastronomy)

foreach(block IN LISTS CPP_BLOCKS PYTHON_BLOCKS)
    set(definition radio_astro_${block}.block.yml)
    install(FILES grc/${definition} DESTINATION share/gnuradio/grc/blocks)
    # Companion reads a definition again only if the file is newer than its cache.
    install(CODE "file(TOUCH \"\$ENV{DESTDIR}\${CMAKE_INSTALL_PREFIX}/share/gnuradio/grc/blocks/${definition}\")")
endforeach()

# The build folder holds a complete copy of the package, which the tests use.
set(BUILD_PYTHON ${CMAKE_BINARY_DIR}/python)
set(python_files)
foreach(name IN LISTS PYTHON_HELPERS PYTHON_BLOCKS)
    configure_file(python/gnuradio/lightwork/${name}.py ${BUILD_PYTHON}/gnuradio/lightwork/${name}.py COPYONLY)
    list(APPEND python_files python/gnuradio/lightwork/${name}.py)
endforeach()
GR_PYTHON_INSTALL(FILES ${python_files} DESTINATION ${GR_PYTHON_DIR}/gnuradio/lightwork)

pybind11_add_module(lightwork_python lib/detect_impl.cc lib/vmedian_impl.cc lib/python_bindings.cc)
target_link_libraries(lightwork_python PRIVATE gnuradio::gnuradio-runtime)
set_target_properties(lightwork_python PROPERTIES LIBRARY_OUTPUT_DIRECTORY ${BUILD_PYTHON}/gnuradio/lightwork)
install(TARGETS lightwork_python LIBRARY DESTINATION ${GR_PYTHON_DIR}/gnuradio/lightwork)

enable_testing()
add_test(NAME blocks_and_programs
         COMMAND ${PYTHON_EXECUTABLE} -m unittest discover -s ${CMAKE_CURRENT_SOURCE_DIR}/tests)
set_tests_properties(blocks_and_programs PROPERTIES
    ENVIRONMENT "PYTHONPATH=${BUILD_PYTHON};PYTHONNOUSERSITE=1;MPLBACKEND=Agg")
