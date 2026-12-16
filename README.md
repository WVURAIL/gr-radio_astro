# DSPIRA teaching blocks

For current classroom installations, use [dspira-software](https://github.com/WVURAIL/dspira-software)
and the [installation guide](https://rail.wvu.edu/dspira/install-software/).

This earlier project contains calibration, spectrometer and tutorial modules.
The original CMake projects target GNU Radio 3.7.2. The Python block tests
also run directly under GNU Radio 3.10.12. Run the following from the
repository root with GNU Radio and NumPy available in Python.

~~~sh
(cd gr-calibration/python && python3 -m unittest qa_systemp_calibration)
(cd gr-spectrometer_output/python && python3 -m unittest qa_systemp_calibration qa_spectrometer_output)
(cd gr-tutorial/python && python3 -m unittest qa_harmonicgenerator)
~~~

The tests exercise batches of spectra, calibration state, output capacity,
and the phase of generated signals. The XML files describe the legacy GNU
Radio Companion blocks. Use the maintained package for current flowgraphs.
