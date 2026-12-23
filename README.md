# DSPIRA software

Software for classroom radio telescopes and DSPIRA lessons.
Start with the [website guide](https://rail.wvu.edu/dspira/software/) or [installation instructions](docs/installation.md).
Watch demonstrations on [DSPIRA's YouTube channel](https://www.youtube.com/@dspira).

## Find what you need

| Folder | Contents |
| --- | --- |
| [applications](applications/) | Telescope programs, grouped by observing task |
| [applications/nsf](applications/nsf/) | Glen Langston's NSF programs for hydrogen spectra and event detection |
| [examples](examples/) | 29 teaching flowgraphs, grouped by DSP topic |
| [data-processing](data-processing/) | Calibration, sky maps, coordinate conversion, CSV export, and power plots |
| [python/gnuradio/dspira](python/gnuradio/dspira/) | Python code of the 20 GNU Radio blocks |
| [lib](lib/) | C++ code of two of those blocks |
| [grc](grc/) | GNU Radio Companion definitions for those blocks |
| [docs](docs/) | Installation, receivers, compatibility, block reference, and file locations |
| [tests](tests/) | Processing-block and observation-data checks |
| [scripts](scripts/) | Catalog and flowgraph validation tools |
| [licenses](licenses/) | Original notices for teaching examples |
| [reference](reference/) | Two exercises on timing across sample batches, a clock set-up for several telescopes, and two earlier helper scripts |

Applications and processing blocks install together from this repository.
The calibrated spectrometer is in `applications/spectrometry/calibrated-spectrometer.grc`.
The NSF programs, such as `NsfIntegrate24.py`, are in `applications/nsf`.
Review [compatibility and hardware checks](docs/compatibility.md) before classroom use.

Physical designs belong in [dspira-hardware](https://github.com/WVURAIL/dspira-hardware).
Lessons, worksheets, and sample datasets belong in [dspira-site](https://github.com/WVURAIL/dspira-site).
See [contribution instructions](CONTRIBUTING.md) for software changes.

## Naming and earlier paths

Folders, documentation, and flowgraphs use descriptive lowercase names with hyphens.
Python files and GRC definition files use lowercase names with underscores.
Standard names such as `README.md`, `LICENSE`, and `CMakeLists.txt` follow their tool conventions.
The NSF programs keep their original names, because lessons and memos use them.
Saved GRC identifiers and existing Python entry points remain compatible.

The [file map](docs/file-map.json) lists earlier paths and their current replacements.
Earlier import records remain available in Git history.
The signal source exercises retain the sample advancement corrections from the older `gr-dspira` project.
