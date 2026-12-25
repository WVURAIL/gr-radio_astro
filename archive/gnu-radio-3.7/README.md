# GNU Radio 3.7 spectrometers

These two designs from the WVU RAIL lab archive show how to form a power spectrum from a stream of complex samples.
Both were started on June 14, 2018, and are in GNU Radio Companion's XML format.
They are here for reference. The repository's GNU Radio 3.10 checks cover the [current examples](../../examples/) only.

## Which file do I need?

- [spectrinter.grc](spectrinter.grc) was `vec.grc` in GNU Radio 3.7.12. It defines a hierarchical block with ID `spectrinter`.
  One complex stream goes in. Each output vector holds 2,048 power values in complex format.
  To observe and record with a LimeSDR, start with the [current polyphase spectrometer](../../examples/dspira/spectrometry/limesdr-polyphase-spectrometer.grc).
  It uses the same signal processing in a complete receiver program.
- [limesdr-dual-channel-spectrometer.grc](limesdr-dual-channel-spectrometer.grc) was `trs.grc` in GNU Radio 3.7.11.
  It uses a two-channel LimeSDR through gr-osmosdr and SoapySDR, with separate Qt displays for each channel.
  Each channel has its own copy of the processing blocks, so this graph can be inspected independently of `spectrinter`.
  For a cross-spectrum between channels, see the [DSPIRA multiplying interferometer](../../examples/dspira/interferometry/limesdr-multiplying.grc).

## What to check when porting

Both designs use a four-tap polyphase filter bank with a Hamming-windowed sinc, a shifted 2,048-point FFT and a product of each FFT bin with its complex conjugate.
Try a tone on one input at a time. Its peak should appear only in that channel's spectrum.

**The two-channel design cannot record as saved.** The HDF5 sink is enabled but has no input and its settings are blank.
For display alone, disable that block in a working copy. To record, configure the [current HDF5 sink](../../grc/radio_astro_hdf5_sink.block.yml), connect the spectra and verify the channel order and frequency scale before observing.

Both files retain the original block IDs and wiring. Only the unused recording directory prefix changed to `./` so the files no longer refer to a particular lab computer.
