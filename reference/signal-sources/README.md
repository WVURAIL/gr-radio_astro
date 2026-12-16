# Sample timing across GNU Radio batches

A scheduler can ask a source for several items at once. To keep a sine wave
continuous, the next call must start at the sample after the last one emitted.
These two historical DSPIRA exercises illustrate how to count items when the
output is a stream of samples or a stream of vectors.

Use them directly from this folder with Python 3, GNU Radio 3.10 and NumPy.
The classroom package installs its [twelve processing blocks](../../docs/block-reference.md)
separately. These demonstrations need no receiver, GUI or hardware.

## Trace the sample indices

| Exercise | Output item | First call | Second call |
| --- | --- | --- | --- |
| [Scalar sinusoid](spectrometer_output.py) | One sample | Seven samples, indices 1 through 7 | Five samples, indices 8 through 12 |
| [Harmonic generator](harmonicgenerator.py) | A vector of four samples per port | Three vectors, indices 4 through 15 | Two vectors, indices 16 through 23 |

The table uses the original starting phases and test settings.
The scalar example retains its original name, `spectrometer_output`. It generates
a sine wave. For recording telescope spectra, use the
[calibrated spectrometer](../../applications/spectrometry/) instead.

1. Read the [scalar test](qa_spectrometer_output.py). Its 1 Hz sinusoid is sampled
   at 20 samples per second with amplitude 2. At sample 5 the value is 2.
2. In the [vector test](qa_harmonicgenerator.py), the two output ports carry the
   fundamental and third harmonic. At 40 samples per second these frequencies are
   1 and 3 Hz. The ports share the same sample indices.
3. Predict the first sample of each second call. Change the batch lengths and
   adjust the expected index range to check that splitting the same total number
   of samples another way gives the same waveform.

From the repository root, run all four tests with

```sh
python3 -m unittest discover -v -s reference/signal-sources -p 'qa_*.py'
```

The tests call each block's `work` method with explicit buffer sizes.
They also check that an empty output buffer leaves the sample index unchanged.

## Source and license

John Makous wrote the original exercises for `WVURAIL/gr-dspira` in 2018.
Dylan Gormley's revision `0e30b479cb1dbabfe4b7d42bf285a099727d1d19`
corrected batched sample advancement and added the test cases.
The original paths were `gr-tutorial/python/` and
`gr-spectrometer_output/python/`, with the filenames retained here.

This edition keeps the original sample indexing, computations and assertions.
It removes commented-out prototypes and unused test setup and uses Python's
standard test runner. The source files carry the original GNU GPL version 3
or later notices. See the [license text](../../LICENSE).
