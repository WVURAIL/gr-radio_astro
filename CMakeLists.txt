cmake_minimum_required(VERSION 3.16)
project(dspira-software VERSION 1.1 LANGUAGES CXX)

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

find_package(Gnuradio "3.10" REQUIRED COMPONENTS runtime)
include(GrPython)
# GNU Radio's own pybind11, not one from an active Python environment such as conda
find_package(pybind11 REQUIRED NO_SYSTEM_ENVIRONMENT_PATH)
include(GrPybind)

set(DSPIRA_BLOCKS
    chart_recorder comparator correlate csv_filesink detect hdf5_sink integration
    png_print_spectrum power_spectrum ra_ascii_sink ra_event_log ra_event_sink
    ra_integrate ra_vave ra_vmedian running_norm_std systemp_calibration
    triggered_save_csv vector_moving_average vmedian)
# These two are C++ blocks, compiled into one Python module below.
set(DSPIRA_CPP_BLOCKS detect vmedian)
set(DSPIRA_PYTHON __init__.py _spectrum_file.py angles.py filters.py mjd.py radioastronomy.py)
foreach(block IN LISTS DSPIRA_BLOCKS)
    if(NOT block IN_LIST DSPIRA_CPP_BLOCKS)
        list(APPEND DSPIRA_PYTHON ${block}.py)
    endif()
    set(installed_block ${block})
    if(block STREQUAL "power_spectrum")
        set(installed_block powerSpectrum)
    endif()
    install(FILES grc/radio_astro_${block}.block.yml
            DESTINATION share/gnuradio/grc/blocks
            RENAME radio_astro_${installed_block}.block.yml)
    # Companion reads a definition again only if the file is newer than its cache.
    install(CODE "file(TOUCH \"\$ENV{DESTDIR}\${CMAKE_INSTALL_PREFIX}/share/gnuradio/grc/blocks/radio_astro_${installed_block}.block.yml\")")
endforeach()

# The build folder holds a complete copy of the package, which the tests use.
set(DSPIRA_BUILD_PYTHON ${CMAKE_BINARY_DIR}/python)
set(python_files)
foreach(file IN LISTS DSPIRA_PYTHON)
    configure_file(python/gnuradio/dspira/${file} ${DSPIRA_BUILD_PYTHON}/gnuradio/dspira/${file} COPYONLY)
    list(APPEND python_files python/gnuradio/dspira/${file})
endforeach()
GR_PYTHON_INSTALL(FILES ${python_files} DESTINATION ${GR_PYTHON_DIR}/gnuradio/dspira)

pybind11_add_module(dspira_python lib/detect_impl.cc lib/vmedian_impl.cc lib/python_bindings.cc)
target_link_libraries(dspira_python PRIVATE gnuradio::gnuradio-runtime)
set_target_properties(dspira_python PROPERTIES
    LIBRARY_OUTPUT_DIRECTORY ${DSPIRA_BUILD_PYTHON}/gnuradio/dspira)
install(TARGETS dspira_python LIBRARY DESTINATION ${GR_PYTHON_DIR}/gnuradio/dspira)

enable_testing()
add_test(NAME dspira_blocks
         COMMAND ${PYTHON_EXECUTABLE} -m unittest discover -s ${CMAKE_CURRENT_SOURCE_DIR}/tests/blocks -p "test_*.py")
add_test(NAME original_block_checks
         COMMAND ${PYTHON_EXECUTABLE} -m unittest discover -s ${CMAKE_CURRENT_SOURCE_DIR}/tests/blocks -p "qa_*.py")
add_test(NAME signal_source_exercises
         COMMAND ${PYTHON_EXECUTABLE} -m unittest discover -s ${CMAKE_CURRENT_SOURCE_DIR}/reference/signal-sources -p "qa_*.py")
set_tests_properties(signal_source_exercises PROPERTIES FAIL_REGULAR_EXPRESSION "Ran 0 tests")
set_tests_properties(dspira_blocks original_block_checks signal_source_exercises PROPERTIES
    ENVIRONMENT "PYTHONPATH=${DSPIRA_BUILD_PYTHON};PYTHONNOUSERSITE=1;MPLBACKEND=Agg")
