# Inputs for panel attribution

Run these commands in order from a fresh copy of the repository root on a
Linux CPU host. Keep the source archives outside the repository. CSV files
are written in the current directory and are replaced on a repeat run.
Use standard Python with assertions enabled. Input preparation needs NumPy.
Scoring uses SciPy, Pillow with `Image.Resampling`, Matplotlib and the
`fork` start method. The examples pass four workers to the parallel scripts.

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
~~~

## Berkeley Lab publisher images

Use the [pinned event library](https://github.com/LBNL-ETA/pmu_event_library/tree/87765a5daef19e4a5809c0db18500e95ebb2db81).
Save the [commit ZIP](https://codeload.github.com/LBNL-ETA/pmu_event_library/zip/87765a5daef19e4a5809c0db18500e95ebb2db81)
as `../lbnl.zip`. The study's original [master ZIP](https://codeload.github.com/LBNL-ETA/pmu_event_library/zip/refs/heads/master)
had the same commit in its ZIP comment and SHA-256
`57c256e80016515b05a41c0c4adc05f95421082e504dcf6be9409ed37766e737`.
The branch can move. A commit ZIP can also have a different outer directory
and archive digest. If the archive digest differs, the loader requires the
pinned commit in the ZIP comment, a recognized directory name and the exact
file manifest. Keep the checks enabled and stop on a mismatch.
The reference manifest digest is
`07a6e74ecb3cfc6462c11792363acbea89baa44bcb9ae6cc94b7613256248dba`.
The helper below checks the ZIP comment and root and hashes the sorted
list of 125 input hashes and paths relative to that root. Use the ZIP as
downloaded if the printed digest matches.

~~~sh
python3 -c "from transfer_input import berkeley_digest; print(berkeley_digest('../lbnl.zip'))"
~~~

The input consists of 30 event folders, each with `C.png` and `L.png`, plus
65 device recordings ending in `_raw_data.csv`. Keep `labels.csv` beside
`panel_fit.py` for evaluating panel identities.

~~~sh
python3 experiment/panel_fit.py ../lbnl.zip original.csv 4
python3 experiment/support.py ../lbnl.zip original_support.csv 4
python3 experiment/perturb.py ../lbnl.zip perturb_support.csv 4
~~~

The full RGB charts are split into 1, 3 or 2 panels for original widths of
800, 2000 or 3000 pixels respectively. Each panel competes against 65
event–device records of its measurement type. The two perturbations use
JPEG quality 90 with 4:2:0 subsampling and a separate 75% Lanczos resize.
Both act on the original complete chart before splitting. Device names
in the headers provide the evaluation labels.

## French transmission recordings

Get [DATA_S.npz](https://media.githubusercontent.com/media/rte-france/digital-fault-recording-database/main/DATA_S.npz)
from the [RTE database](https://github.com/rte-france/digital-fault-recording-database)
under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
The [Git LFS pointer](https://raw.githubusercontent.com/rte-france/digital-fault-recording-database/main/DATA_S.npz)
specifies 2,046,096,841 bytes and SHA-256
`e6bb851a89f58f6874df1788641204fcc60a2666d8e3b13c038676a56cd94056`.
Supply the complete binary file. Choose a new output path for the array.

~~~sh
python3 transfer_input.py ../DATA_S.npz ../rte990.npy --records 990
python3 transfer_input.py ../DATA_S.npz ../rte1110.npy --records 1110
python3 experiment/panel_fit.py ../rte990.npy transfer.csv 4
python3 experiment/support.py ../rte990.npy transfer_support.csv 4
python3 experiment/heldout.py ../rte1110.npy heldout_support.csv 4
python3 experiment/heldrank.py ../rte1110.npy heldrank.csv 4
~~~

The script verifies the archive and reads the requested number of records from
`DATA_S.npy` sequentially. It keeps cycles 22 through 141, each with 128
samples. It scales channels 3–5 by 4.314 and channels 0–2 by 18.310 before
computing RMS, using zero-based indices. The array has shape
`(N, 2, 3, 120)` in record, measurement (current then voltage), phase and
cycle order. The following SHA-256 digests cover the C-order little-endian
float64 values, excluding the NPY header.

| N | RMS digest |
|---|---|
| 990 | `acf027eeb077b05e63cd8a49b4d2f181860591d2c367ee0caff769888450a3d1` |
| 1110 | `01f8d22f6196dbd57db6f8cdf1ce184aa1a82ad08ffcbdb9141ade3106714180` |

The first transfer block uses records 690–989 for queries and the bank.
The final block queries records 990–1109 against all 420 records from
690 through 1109. The scorer checks exact RMS repeats against all earlier
indices. Filtering repeats leaves the retrieval bank intact. Both styles
reuse the same measurements. The reference for each chart is the original
RMS series used to draw it.

## Counts and corroboration

~~~sh
python3 experiment/tally.py original.csv transfer.csv heldrank.csv
python3 experiment/audit_support.py original_support.csv transfer_support.csv perturb_support.csv heldout_support.csv
python3 experiment/exclude.py original_support.csv transfer_support.csv perturb_support.csv heldout_support.csv
python3 experiment/paired_stats.py
~~~

* `tally.py` reports panel retrieval under five ranking methods. It also
  evaluates removal of the correct record or event. Each result stem gets
  separate summary, pair and link tables.
* `support.py` keeps candidates passing a normalized four-fold shared-axis
  score of 0.15 and records flat and slope-adjusted geometric residuals.
  `audit_support.py` counts empty, ambiguous, correct and wrong singleton
  outcomes across thresholds. Its link tables use a geometric tolerance of
  1.5 and a singleton current anchor.
* `exclude.py` writes `exclude.csv` for the singleton, current-anchor and
  disjoint-set conflict rules. All require identical singleton sets for
  agreement. Ordered substitutions compare different devices within a
  Berkeley event or adjacent RTE query indices in both directions. The
  complete blocks yield 96, 598 and 238 substitutions per style. The final
  block tests disjoint normalized sets as the primary rule after examining
  the first transfer block. Repeated donors and styles share observations.
* `paired_stats.py` reads the original and perturbed Berkeley link files.
  It checks the original conflict counts, resamples 22 multi-device events
  20,000 times with seed 1630 and compares complete and incomplete voltage
  rosters. It writes `paired_events.csv` and `roster.csv`.

## Environment and limits

The replay used Linux, Python 3.10.8, NumPy 1.24.1, SciPy 1.15.3, Pillow 9.4.0
and Matplotlib 3.6.3. The study ran with up to 32 CPU workers. Rendering
versions, fonts and resampling libraries can affect pixel values. Compare
the output tables to data/ after decompression with Python's lzma module.
The replay used the source Berkeley archive and the saved RTE RMS arrays
with the two digests above. The original arrays were obtained by streaming
a prefix of the archive. The full-download preparation utility is provided
as a portable alternative. Its full-file path was not used in the replay.
The scripts do not fetch third-party files automatically.

The table suffix _support_pairs uses set for the current-anchor rule.
Use exclude.csv for the general disjointness rule and final block in the paper.
The complete evidence collection also retains the individual control scores.
