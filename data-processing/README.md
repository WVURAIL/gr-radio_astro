# Reducing observation data

These six scripts turn recorded telescope spectra into sky maps, calibration files, spreadsheets, and power plots.
They are maintained here with the telescope applications and processing blocks.
The [Observations lesson](https://rail.wvu.edu/dspira/Observations/) explains the analysis workflow.

They read the HDF5 files written by the `hdf5_sink` block in
[dspira-software](https://github.com/WVURAIL/dspira-software). If you saved with a
plain file sink instead, the reshaping recipe in the
[Observations lesson](https://rail.wvu.edu/dspira/Observations/) covers
that case.

## What you need

Install the Python dependencies, then enter this folder from the repository root:

```bash
sudo apt install python3-numpy python3-h5py python3-matplotlib python3-ephem
cd data-processing
```

Run the commands below from `data-processing/`.
GNU Radio is needed to collect observations, but these scripts can process saved files without it.
On other systems, install these dependencies with pip inside a Python virtual environment.
The scripts do not use `astropy` or `numba`.

## The order to run them in

```
    spectrometer  ──>  *.h5 files
                         │
        ┌────────────────┼─────────────────────┐
        │                │                     │
   (calibrate)      (make a map)         (look at one thing)
        │                │                     │
convert_to_temperature   map_hydrogen_drift   plot_total_power
        │                │                   hdf5_to_csv
   gain + Tsys csv ──────┤                   az_el_to_galactic
                         │
                  h1map + hitmap csv
                         │
                   map_from_csv  ──>  gal_map.pdf
```

### 1. Calibrate: `convert_to_temperature.py`

Point at the ground for a "hot" reference and at empty sky for a "cold" one,
save each, then:

```bash
python3 convert_to_temperature.py -g gnd.h5 -s sky.h5 -o tsys.pdf
```

Writes four files named after `-o` without its extension. Both `-o tsys.pdf` and `-o tsys` produce:

| File | What it is |
|---|---|
| `tsys_gain.csv` | gain per channel, passed to `-g` below |
| `tsys_Tsys.csv` | system temperature per channel, passed to `-t` below |
| `tsys_gain.pdf`, `tsys_Tsys.pdf` | the same, plotted |

It assumes a ground temperature of 300 K and a sky temperature of 10 K (`T_HOT` and `T_COLD` at the top of the file).
Channels with nearly equal ground and sky power, such as dead channels and band edges, produce a warning.
Their calibration values are meaningless and appear as spikes.

The script does not check that the calibration and the observation used the same tuning.
The csv files carry no frequency axis, so a gain solution from a different tuning goes undetected.
Calibrate at the tuning you observe with.

### 2. Make a sky map: `map_hydrogen_drift.py`

```bash
python3 map_hydrogen_drift.py -d ~/my_observation/ -n -79.872 -l 39.659 \
        -g tsys_gain.csv -t tsys_Tsys.csv
```

`-n` is longitude, negative west; `-l` is latitude. Both default to Green Bank.
`-g` and `-t` are optional. Without them the map is in uncalibrated units.

Writes `h1map_drift.csv` and `hitmap_drift.csv` into the current directory.
`h1map` is the summed signal and `hitmap` counts samples in each pixel, so the map is `h1map / hitmap`.

> **Set the radio you used.** This setting picks the script's frequency windows.
> At 10 MHz, an Airspy covers about ±700 km/s around the line.
> At 2.4 MHz, an RTL-SDR covers about ±230 km/s.
> Edit `SDR = "airspy"` near the top of `map_hydrogen_drift.py`, or pass `--sdr airspy` on the command line.
> The other values are `airspy-mini`, `lime`, `pluto`, and `rtlsdr`. Each preset matches the [source block settings page](https://rail.wvu.edu/dspira/Spectrometer_sourceblock_settings).
> The historical per-radio flowgraphs use GNU Radio 3.7.
> GNU Radio Companion can import their XML format, but some blocks need compatibility updates.
> Three archived flowgraphs also used different tunings. If the windows do not match a file, the script reports it.
>
> **If a map comes out empty, check the tuning first.** An RTL-SDR needs both `samp_rate` 2.4e6 and `freq` 1420.5e6.
> With `samp_rate` 2.4e6 and the default `freq`, the band runs from 1417.8 to 1420.2 MHz.
> The hydrogen line at 1420.4058 MHz is about 0.2 MHz outside it, so the recording has no hydrogen.
> The RTL-SDR lesson instructions gave only the sample rate change until August 2026.
> When the line is outside a file's band, the script reports the band in MHz and km/s and skips the file.
>
> RTL-SDR users: the narrow band clips both ends of the line.
> No region is guaranteed free of hydrogen for baseline fitting, so treat the values as indicative.
> This tuning puts the radio's central spurious tone 0.1 MHz from the line, and the script blanks a 120 kHz strip there.
> For a synthetic line this loses 26% of the intensity: 1177.6 K·km/s against the analytic 1587.2 K·km/s.
> Retuning to 1420.8 MHz brings the error to 1.2%. Narrowing `DC_MASK_HALFWIDTH_HZ` would also reduce it.
> Neither change has been tested against real observations, so the default is unchanged.
> The comment on that constant lists these figures.
>
> Maps from different radios or `vec_length` settings can be combined.
> The script integrates over velocity, so the same sky gives the same result at any channel width.
> Calibrated data is in **kelvin·km/s**, the standard integrated-intensity unit.
> Window coverage still differs between radios. The RTL-SDR's narrow band clips the line wings and slightly underestimates wide lines.

> **Fill in the pointing.** The script reads the telescope's pointing from the `hdf5_sink` block's free-text **pointing** box.
> Write azimuth then elevation in degrees, for example `A180E40`, before you start observing.
>
> The block ships with the placeholder `AZ,EL` in that box.
> A file saved with it cannot be mapped. The script reports it and skips the file.

### 3. Turn the map into a picture: `map_from_csv.py`

```bash
mkdir ~/my_maps && cp h1map_drift.csv hitmap_drift.csv ~/my_maps/
python3 map_from_csv.py -d ~/my_maps/
```

Opens the map in galactic coordinates and saves `gal_map.pdf`.
csv files from several observations in the same directory, with distinct names, are combined into one map.

Unobserved pixels have zero hits, so `h1map/hitmap` is undefined there. They are masked and appear blank.
A partial map has holes.

### The other three

| Script | What it does |
|---|---|
| `hdf5_to_csv.py` | Converts one HDF5 file to one csv with frequency in the first column, for opening a spectrum in a spreadsheet. |
| `plot_total_power.py` | Plots **band-average power** against time for a directory of files. This is the average over the whole band, not the hydrogen line. Writes `total_power.csv` and `times.csv` and opens a plot in time order. Use it to watch the system during a drift scan. |
| `az_el_to_galactic.py` | Converts one azimuth/elevation and a time into galactic longitude and latitude. `--help` explains the arguments. Useful for planning. |

## Results from older copies

The copies of these scripts in the original `dspira` repository had the errors below.
These copies correct them. They were found by running the scripts on synthetic HDF5 files that match `hdf5_sink` output.

- **Elevation.** The old parser dropped the last character, so `A180E40` gave elevation 4 with no warning.
  An intermediate parser read labelled strings wrongly (`Data 5 A180E40` gave azimuth 5).
  The parser accepts only unambiguous strings, checks their ranges, and reports and skips anything else.
  `tests/data-processing/test_parse_pointing.py` covers 30 cases, including the failures of both parsers.
- **Repeated timestamps.** The sink repeats one timestamp for every vector in a work() call, so the first two timestamps are often equal.
  This produced a blank map with no error. The cadence comes from the full span of the observation.
  If nothing can be mapped, the script exits with an error and writes no map files, because an all-zero map looks like empty sky.
- **RFI mask.** The SDR's spurious tone falls at the band center. The script computes that position from each file.
  The old fixed mask assumed one tuning and missed the spike in the shipped flowgraph.
  With the radio tuned to the hydrogen line, it would have counted the spike as hydrogen.
- `map_from_csv.py` uses `nearest` interpolation. Gaussian interpolation blurred empty pixels into observed ones and erased much of a sparse map.
  Pixels are drawn at their true coordinates (the old map was offset by half a pixel), and galactic longitude increases to the left, as in published maps.
- `hdf5_to_csv.py` uses the file's own vector length. The old copy assumed 4096. `plot_total_power.py` processes files in time order.
- **Channel width.** The old script summed channels, so the result scaled with `vec_length`: 4096 to 8192 doubled it, and an RTL-SDR read 4.2 times an Airspy.
  A synthetic 20 K line gave 308, 616, and 1232 for three channelizations, against an analytic 317.4 K·km/s.
  The script multiplies by the channel width in km/s to integrate over velocity. All three channelizations return 317.431.
- **NumPy 2.** The timestamp dataset has shape `(n, 1)`. The old script applied `int()` to a one-element array, which NumPy 2 rejects.

## Known limitations

- **RTL-SDR has no clean baseline region.** Its 2.4 MHz band lies entirely within ±250 km/s of the line.
  The baseline regions are the best available but are not guaranteed line-free, so faint high-velocity emission can be subtracted with the continuum.
- **Absolute values have not been validated against a known observation.**
  The windows come from each radio's recorded band, not from a calibrated comparison.
  Maps show where the Milky Way is; treat the numbers as indicative.
- Complex IO and multiple inputs get no special handling. Complex data becomes real with only a warning. Multiple inputs are averaged together.

## What has not been checked

These scripts have been tested end to end on synthetic HDF5 files that match `hdf5_sink` output, but not on real telescope data.
Reprocessing an earlier season's drift scan and comparing the maps would check them.
Pointing strings such as `A180E40` matter most here, because the old parser read those elevations at one tenth of their value.

## Checks and source

Run the pointing parser and pipeline checks from the repository root:

```bash
python3 tests/data-processing/test_parse_pointing.py
MPLBACKEND=Agg python3 tests/data-processing/test_pipeline.py
```

The scripts came from `dspira/code/observations`.
Their original MIT notice is in [LICENSE](LICENSE).
