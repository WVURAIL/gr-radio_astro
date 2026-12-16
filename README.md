# DSPIRA classroom HDF5 export

Kevin Bandura contributed the [original converter](https://github.com/WVURAIL/dspira/commit/6e66db8b63d41c3af357b0d6dc724d9ee6c32784).
This copy preserves the [variable-width version and its tests](https://github.com/WVURAIL/dspira/commit/5bc428dbcc982ee3fda003ad55b142ba9ece2c55)
from the DSPIRA teaching site. Use the [maintained converter](https://github.com/WVURAIL/dspira-software/blob/main/data-processing/hdf5_to_csv.py)
for current work.

The input is an HDF5 file with a two-dimensional `spectrum` dataset, one
integration per row, plus `freq_start` and `freq_step` attributes. CSV rows
contain the channel frequency followed by a value for each integration.

Run the original tests from this directory with Python 3, h5py and NumPy.

```sh
python3 -m unittest discover -s _tests -v
```
