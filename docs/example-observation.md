# An example observation

Glen Langston observed the Milky Way on May 29, 2020 with a low-cost telescope: a NeSDR receiver, a Nooelec amplifier for the hydrogen line and a small metal horn.
This page comes from Glen's notes in the [wiki](https://github.com/WVURAIL/gr-radio_astro/wiki).

The program was `NsfIntegrate30`, which used an RTL-SDR with a bandwidth of 3 MHz at that time. Its window shows the spectra in raw counts:

<img src="images/pi10small-metal-horn-hot-cold.png" width="600" alt="Window of NsfIntegrate30 with raw spectra in counts">

After a calibration, it shows them in kelvin:

<img src="images/pi10small-metal-horn-kelvins.png" width="600" alt="Window of NsfIntegrate30 with spectra calibrated in kelvin">

## The data

The program saved the spectra as text files, named after the time of each one. They are in [example-spectra](../examples/nsf/example-spectra/).
Glen's [analysis programs](https://github.com/glangsto/analyze) made the list and the plots below. The command `S` lists the files:

```
S 20-05-29T170*

Count  Time    Az    El   G-Lon G-Lat  Frequency  BW   Gain    Filename
   1 17:03:20 180.0,-90.0 340.6,  9.5:  1420.00, 3.00  40.0 - 20-05-29T170320.hot
   3 17:04:04 180.0,-90.0 340.7,  9.4:  1420.00, 3.00  40.0 - 20-05-29T170404.hot
   1 17:05:06 180.0, 90.0 160.8, -9.2:  1420.00, 3.00  40.0 - 20-05-29T170506.ast
  14 17:09:50 180.0, 90.0 161.5, -8.6:  1420.00, 3.00  40.0 - 20-05-29T170950.ast
```

The `.hot` files are the hot load, the ground. The `.ast` files are the cold sky. `R 20-05-29T170*` plots them as they were recorded:

<img src="images/small-horn-hot-cold.png" width="600" alt="Raw spectra of the hot load and the sky, in counts, against frequency">

`T 120. 20-05-29T170*` plots the calibrated spectra:

<img src="images/small-horn-tcal.png" width="600" alt="Calibrated spectra, in kelvin, against velocity">

## A receiver without a telescope

These windows show what to expect when only a receiver is connected.

![NsfIntegrate30 with an RTL-SDR and no telescope](images/integrate30-receiver-only.png)

![NsfDetect30 with an RTL-SDR and no telescope](images/detect30-receiver-only.png)
