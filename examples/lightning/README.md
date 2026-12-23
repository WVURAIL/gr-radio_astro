# Lightning detectors

Kevin Bandura made these flowgraphs in 2025 and 2026. They are experimental.
Each one saves the samples around a trigger as CSV files, in the folder where you start it. A recording takes about 220 MB for each antenna.

| Flowgraph | Radio | Trigger |
| --- | --- | --- |
| [amplitude-threshold.grc](amplitude-threshold.grc) | Airspy | The signal is stronger than a level |
| [standard-deviation.grc](standard-deviation.grc) | Airspy | The signal varies more than usual |
| [coincident-derivative.grc](coincident-derivative.grc) | LimeSDR, two antennas | A sudden change on both antennas |
| [cross-correlation-derivative.grc](cross-correlation-derivative.grc) | LimeSDR, two antennas | A sudden change in what the antennas have in common |

LimeSDR receivers need [their own driver](../../docs/receivers.md#limesdr).

To use another receiver instead of the Airspy, change **Device Arguments** in the osmocom Source and the variable `samp_rate`. For an RTL-SDR, set them to `rtl=0` and `2400000`.
`bias=1` in **Device Arguments** sends power for an amplifier up the antenna cable. Change it to `bias=0` if yours has its own power.
