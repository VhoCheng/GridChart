# Set-Valued Source Attribution for Verifying Multi-Panel Power-Grid Charts

An ambiguous voltage plot can still exclude the meter indicated by a current plot.
We fit a common vertical axis across visible phase traces and retain every
candidate that meets the error criterion. Two nonempty disjoint sets contradict
a common archive key. Matching singleton sets support one key. All other
pairs remain inconclusive. No rule certifies the acquisition history.

| Block | Swaps flagged by two unique labels | Swaps flagged by disjoint sets | Intact pairs flagged by each rule |
|---|---:|---:|---:|
| Berkeley Lab original panels, pixel refinement | 38/96 | 59/96 | 0/65 |
| RTE final block, plain, normalized scores | 105/238 | 168/238 | 0/120 |
| RTE final block, clutter, normalized scores | 52/238 | 102/238 | 1/120 |

These columns hold the candidate sets fixed. A separate linear interpolation
ranker found 36/96 Berkeley swaps. In a retrospective comparison on the
final RTE block it detected 197/238 plain and 90/238 cluttered swaps with
zero intact conflicts. Disjoint sets underperformed that ranker on plain
plots and flagged one additional intact pair under clutter. See the
[decision history](experiment/STUDY_DESIGN.md) for the sequence of tests.

The Berkeley images were published alongside the measured traces. Pairings
were reassigned within each event. All 21 extra conflicts share one device
pattern across 11 events. RTE plots were rendered from real records and
paired across neighboring record indices. Styles share measurements.
The 120 final indices follow a 300-record development block. One final
trace exactly repeats earlier RMS data. The duplicate sensitivity analysis
keeps 119 intact pairs and 234 swaps. See the [table guide](data/README.md)
for all denominators, losses, omitted-source tests and interpretation.

## Check the archived results offline

Use a fresh checkout and Python 3.10 or newer with the standard lzma module.
Run from the directory containing this file with assertions enabled.

~~~sh
python3 -m unittest -v test_methods
python3 verify.py
python3 verify_new.py
python3 attribution.py
~~~

Eight unit tests exercise the decision logic. The two verifiers perform
222 and 631 checks respectively, including the complete conflict table,
query blocks, reader crops, selected scores and paired counts. These are
consistency checks of archived outputs. The final command prints the ISO
frequency group sizes and transitions for matched interventions. It relies
on the archived group memberships.

## Regenerate the six vector figures

~~~sh
python3 -m pip install -r requirements-figures.txt
python3 plot.py
~~~

The output directory is figures/. The paper uses identification, timing,
channels and exclusion in order. The supplement uses transitions and agreement.
The ISO example is drawn from simplified plot coordinates. Each repeat
overwrites the generated figures.

## Reproduce the new panel experiments

Follow [experiment/INPUTS.md](experiment/INPUTS.md) for input fingerprints,
working directories, computing requirements and command order. The reader
fits axes without consulting title names. The label map supplies evaluation
keys. The original, transfer, perturbation and final support tables can
be regenerated from the pinned publisher images, measurements and RMS arrays.
Use [SOURCES.md](SOURCES.md) for attribution and upstream terms.

The compact release includes the new panel scorer, pairing rules and
interventions. It also includes decision-level results for contextual timing,
ISO channel recovery, whole-image retrieval and known-record phase tests.
Those older paths require additional inputs and implementations to rerun
from scratch. No pretrained weights, full archives or private files are included.
AI assistance was used to write code, documentation and checks.
