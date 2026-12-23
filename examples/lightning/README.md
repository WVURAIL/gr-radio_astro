# Lightning detectors

Kevin Bandura made these flowgraphs in 2025 and 2026. They are experimental.
Each one saves the samples around a trigger as CSV files, in the folder where you start it.

| Flowgraph | Radio | Trigger |
| --- | --- | --- |
| [amplitude-threshold.grc](amplitude-threshold.grc) | Osmocom source, for example an RTL-SDR | The signal is stronger than a level |
| [standard-deviation.grc](standard-deviation.grc) | Osmocom source | The signal varies more than usual |
| [coincident-derivative.grc](coincident-derivative.grc) | LimeSDR, two antennas | A sudden change on both antennas |
| [cross-correlation-derivative.grc](cross-correlation-derivative.grc) | LimeSDR, two antennas | A sudden change in what the antennas have in common |

LimeSDR receivers need [their own driver](../../docs/receivers.md#limesdr).
