# Compatibility and test status

All seven classroom applications and Glen Langston's 42 NSF flowgraphs generate successfully with GNU Radio 3.10.9.2 and the blocks in this repository.
The generated Python also passes syntax checks. These checks do not start a receiver or verify calibration.

## Corrections to the migration report

The unconnected-port errors in the migration report came from missing Osmocom and LimeSDR block definitions in the test environment.
The receiver connections are present in the saved flowgraphs.
Both LimeSDR interferometers were missing a save-toggle option; it has a default value.

The spectrometer and interferometer outputs go to the current user's home directory, with a separate filename prefix for each output.
Set `DSPIRA_OUTPUT_DIR` to an existing writable directory to choose another location.
The experimental lightning detectors write triggered files to their working directory.

## Reproduced generation environment

Checked September 25, 2026:

| Component | Version or revision |
| --- | --- |
| Ubuntu | 24.04 |
| GNU Radio | 3.10.9.2 |
| gr-osmosdr block definitions | Ubuntu package 0.2.5-2.1build3 |
| gr-limesdr block definitions | Ubuntu package 3.0.1.10.69-3build6 |
| DSPIRA processing blocks | Included here; calibration and CSV batching corrected during the lesson audit |

The receiver definitions came from Ubuntu packages. Loading those definitions does not test their drivers or hardware.
CI repeats generation and syntax checks for all applications and names any missing definitions.
Block tests cover exports, averaging, reference retention, capture, and distinct spectra delivered in scheduler batches.
All 29 teaching examples also generate. Eighteen software-only examples passed brief runtime checks with an offscreen Qt display.
Audio sources, audio sinks, and receivers need device tests. Generating the moving-average hierarchy does not exercise it on its own.
The example catalog records which checks ran.

## NSF programs

Checked December 22, 2026, on Ubuntu 22.04, 24.04 and 26.04 (GNU Radio 3.10.1, 3.10.9 and 3.10.12):

- The 19 Airspy and RTL-SDR programs ran with a simulated receiver. They saved spectra and events with the right frequency and bandwidth, and each event file had the peak of its own event.
- All 42 flowgraphs generate. The PlutoSDR and SDRplay programs have not been run with these blocks.
- `gr-radio_astro` and this package work on the same computer, also in one program.

The simulated receiver does not test drivers, gains or calibration.

## Hardware tests needed

- Install DSPIRA software and the appropriate receiver driver, then verify acquisition with the intended SDR.
- Check receiver settings, sample rates, gains, recording, and saved data.
- Validate hot-load and cold-sky calibration against the documented sequence.
- Record the tested receiver, amplifier, operating system, dependency versions, and test date.

The two interferometers and four lightning detectors remain experimental pending equipment tests.
A successful generation check is not a classroom-ready certification.
Share the settings, results and any problems in a [hardware test report](https://github.com/WVURAIL/dspira-software/issues/new).

## Multi-vector processing

Calibration processes each spectrum in order and keeps separate output rows and the latest hot and cold references.
The CSV sink processes every row and keeps its integration counter across scheduler calls.
Manual capture saves the first processed spectrum after a request, once per request.
CSV timestamps include microseconds, and files are created exclusively so an earlier capture is never overwritten.
Repeated timestamps advance by a microsecond until the filename is available.
Tests compare batched calibration with individual calls and run a finite GNU Radio recording flowgraph.
See the [calibration and CSV regression tests](../tests/blocks/test_spectrum_batches.py).

The [integration tests](../tests/blocks/qa_integration.py) check that each complete
group of spectra produces its own mean. The [correlation tests](../tests/blocks/qa_correlate.py)
check that each time step uses its own input vectors and that the GNU Radio Companion
definition constructs the block with matching port sizes.

## Teaching examples

The XML examples retain their author and license information and import into GNU Radio 3.10.
The lesson audit corrected window constants, FFT sizes, integer decimation, and HDF5 input types.
The FM receivers convert 2.5 MHz to 250 kHz, then 240 kHz, then 48 kHz audio.
The Pluto example uses GNU Radio's included IIO source at 1421 MHz with a 3.5 MHz sample rate.
Its gain is fixed at 64 dB.
The LimeSDR demonstration uses the first LimeSDR found.
Spectrometer examples use `DSPIRA_OUTPUT_DIR` for output. Their HDF5 pointing field must be filled in before observing.
