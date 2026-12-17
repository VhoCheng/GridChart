# Decision tables

Files with an added .xz suffix use lossless XZ compression. chart_tables.py reads both forms directly. case_vertices.json supplies the illustrative vector traces. See [source notes](../SOURCES.md).

This folder contains selected archived outcomes. Event identifiers denote public
records or experimental cases. No source images, waveforms, weights or private
author information are included. The data support recounting decisions. Extracting
curves, reconstructing candidate archives and fitting thresholds require the
underlying study inputs and implementation.

The 52 tables are CSV files. A blank label generally indicates abstention.
Tables contain overlapping strata. Keep one method, cohort, perturbation and
denominator at a time. Reused windows, alternate styles, shifts and substitutions
are correlated. A zero observed count gives no guarantee about future cases.

References below are to the main paper. In the supplement, Tables 1, 2 and 3
use timing_summary.csv, panels_summary.csv and phase_pairs.csv respectively.

## Table 3 and Fig. 4  |  Image panels and common-source exclusions

The 60 Berkeley images contain 65 current and 65 voltage panels. Split
widths 800, 2000 and 3000 into one, three and two panels, respectively.
C denotes current and L voltage. A key combines event and device with a
vertical bar. Multiple keys in a support link are separated by semicolons.
The RTE key combines the zero-based recording index and RTE. French plots
are controlled renders. The substitutions are assigned panel pairs, with
the original voltage and a different current. No naturally falsified
documents are assumed.

Start with exclude.csv. For the main comparisons choose subset=all and
test=intact or swap. Use archive=original with mode=geometry for the
Berkeley charts and archive=heldout with mode=normalized for the final
French comparison. Perturbations (perturb) use the Berkeley events.
Transfer is the earlier French development block (indices 690 to 989).
Heldout uses indices 990 to 1109 against all 420 candidates. Subset=unique
removes queries and donors with exact repeats while preserving the bank.

* single requires two unique sources. anchor requires unique current.
  disjoint allows both sets to contain several sources. Conflict always
  requires nonempty disjoint sets. Agreement always requires the same
  singleton. The remaining pairs are inconclusive.
* neither_unique counts conflicts with ambiguity on both sides.
  unsupported_conflict counts flagged pairs for which at least one source
  was excluded from its own set. A correct swap decision can have that
  defect. wrong_agree counts agreements inconsistent with the assigned pair.
* original.csv, transfer.csv and heldrank.csv contain ranker trials.
  The last is a retrospective comparison on the final French block. For each prefix,
  _summary gives outcomes by method, _pairs gives paired counts, and
  _links records the Shared ranker on the full population. full, deleted and event_out retain
  everything, remove the true device and remove its event, respectively.
  For _pairs, wrong_conflict counts conflicts with one or both retrieved
  labels incorrect. Use intact conflict to count false alarms.
  The first four rows of Table 3 use Linear, PerPhase, InSample and Shared.
  Filled is an additional imputation control. Rank and acceptance differ.
* original_support.csv, perturb_support.csv, transfer_support.csv and
  heldout_support.csv use one row per candidate passing the normalized
  limit 0.15. A blank candidate preserves an empty set. For geometry,
  also require slope at most 1.5. Both scores minimize over phase orders.
  For the first three files, _counts gives threshold checks, _pairs tests
  single and set (the current-anchor variant), and _links gives individual
  decisions at slope 1.5 for that variant. Use exclude.csv for full
  disjointness. Berkeley original refined current is always unique.
* paired_events.csv lists gains for all 22 Berkeley events with more than
  one device. roster.csv tests removal of the correct or another voltage
  record. Missing coverage of the correct source can induce false conflicts.
  Reused donors, styles, device patterns and events limit generalization.

## Supplement Table 4  |  Whole-image event retrieval

corrected_color.csv and corrected_lf.csv use the audited Berkeley layout for
every reader. Match event, kind and condition. For intact images, top is the
raw proposed event and accepted the returned event. For removed, every
nonempty acceptance is an error. full requires linear and guided agreement,
and halves adds both guided half checks. These agreement rows retain the
initial linear top. This task identifies an event across a complete chart.
It has 30 queries per type and does not identify individual panels.
reader_summary.csv and reader_trials.csv contain separate rendered controls
for Córdoba and RTE. In those tables score responses only when called or
missing_call is set. These sources have different acquisition conditions.

## Fig. 3b  |  Retrospective ISO controls

iso_trials.csv and iso_summary.csv compare time_only with channel filtering.
Use clear, all, paired for the 363 intact current and voltage queries.
The 644 ordered swaps and the deletion controls have separate denominators.

Table 1 and Fig. 2  |  Time localization
----------------------------------------
timing_summary.csv and timing_trials.csv give counts and minute decisions.
Use Primary pooled / nominal / present for the 172 scored minutes from eight
previously examined charts. The primary, additional and foreign cohorts in the
trials distinguish these from three additional plots and two foreign controls.
A correct match requires the same day and a start within five seconds of the
chosen chart clock. The May 2021 convention follows Polish civil time. Values
of offset and lag are in seconds. A blank output indicates abstention.

The table rows in order are split, split_legacy (at least two anchors),
prefix_only, suffix_raw, same_calls_raw and trusted. The last method applies
context and clock calibration. The fallback row retains raw choices when
calibration fails. Use called for drop_minute, wrong_slot, drop_day and reverse.
The common shifts affect the archive clock. The jump tests change the later
clock labels. timing_exploratory.csv separates the post hoc two_clocks test
from the original trusted_replay. timing_rebin.csv varies columns per minute
and bin phase for the same April 2025 trace. All 20 additional hits came from
that chart. The remaining 290 minutes produced no confirmations.

Table 2 and Fig. 3a  |  Frequency-equivalent sets
---------------------------------------------------
sets_summary.csv and sets_trials.csv cover clear renderings. Use forward
with present and drop_line for the main comparison. The six method columns
follow table order. nearby refers to nearby windows. The reverse split swaps
samples used for the query and reference. In trial files t and start are the
reference target time and estimated time in seconds. pred is the selected
event. A vertical bar separates labels. A blank answer denotes abstention.
An exact set must equal oracle in full at the correct event within five seconds.
The oracle retains the original roster after deletion. The inexact count
includes every other nonempty answer. gaps.csv reports results by starting
second of a 12-second gap. Each of 49 placements repeats the same 402 cases.

Fig. 1 and Fig. 3b  |  Individual labels and panel substitutions
----------------------------------------------------------------
panels_example.csv contains the four decisions for ISO1 line 20 at 120 seconds.
panels_trials.csv supplies the clear-panel records. panels_summary.csv uses
all for the full set of 363 paired queries or 644 ordered swaps, complete for
fully represented ambiguous groups selected by each rule, and shared_entry for
overlapping admissions. The calibrated and centered rules compare RMSE with
adaptive scale and after centering, respectively. absolute uses ordinary RMSE,
and level uses the mean. A blank current, voltage or joint label is abstention.

Read panels_admission.csv for frequency selection and panels_groups.csv for
the query roster. In each event-minute, every channel in possible_labels occurs
once in scheduled_labels. The roster includes line and generator channels.
The full-archive assignments can be checked against oracle in the forward,
present rows of the ISO records in sets_trials.csv.

The post hoc source_classes.csv counts groups of size k, with k queries and
k(k-1) ordered substitutions per group. The all rows count 159 groups across
363 queries in 19 windows of six events. Group sizes 1 to 4 occur 52, 31, 55
and 21 times. Under a fixed archive, no additional source cues and equal query
weights, a single-label rule has expected fraction correct at most 159/363.
The archived group assignments supply the equal-frequency premise.

The admitted_ambiguous rows restrict this count to the 46 complete groups
with at least two members admitted by aligned_stable. They contain 134 queries
and 278 ordered substitutions. The conditional bound is 46/134. See
panels_bound.csv for the related selector subsets. Ten additional admitted
queries were singletons. Table 2's 134 exact answers after channel removal
come from a separate experiment on 402 queries. Never apply the bound to a
search where each deletion may reveal the target.

paired keeps both auxiliary panels, missing deletes their target references,
swap_I changes current, and swap_both changes both panels. original and donor
count matches to the original and substituted labels. wrong scores against the
original. Correct donor retrieval need not establish common acquisition.

For Supplement Fig. 1, swap_transitions.csv cross-tabulates
swap_I (rows) and swap_both (columns), using aligned_stable and calibrated.
Match records by event, t, target and donor. Frequency selection admits
278 of 644 ordered swaps. Only nonzero cells are listed. A conflict requires
two distinct accepted labels. An agreement requires a joint decision. An
outcome of current_only or voltage_only supplies insufficient evidence for
either conclusion. Of 61 conflicts after replacing current, 30 lead to
agreement after also replacing voltage. Another 31 agreements follow a
current_only result. The 217 one-panel outcomes in each condition concern
different sets of cases. The same donor may recur across ordered pairs.

Supplement Fig. 2  |  Phase verification within known recordings
------------------------------------------------------
phase_summary.csv covers development and additional experiments. Select RTE,
new, all, central for the 150 additional records (540 through 689). RTE30
uses a wider candidate pool. unique filters repeated RMS records and reversed
exchanges the sample split. phase_trials.csv gives central decisions for
Berkeley development and additional RTE and RTE30 tests. The other controls
are summarized only. Negative labels indicate abstention. Target and donor
are identifiers within the experiment.

scaled denotes direct RMSE, level compares means, B8 uses the eighth-order
residual, and B8_center centers it. shape_I, shape_V and shape_agreement add
a centered ranking check on current, voltage or both. For paired tests count
correct as hits and accepts minus correct as errors. For missing, swap_I and
mean_swap count every acceptance as a false agreement, including agreements
with the original label. mean_swap shifts replacement current to the original
mean. In swap_both use donor to count matches to the new pair.

phase_pairs.csv contrasts shape_agreement with each comparator on matched
intact queries. Change and interval endpoints are proportions. The archived
95% intervals resample whole records 20,000 times. The primary comparison
with scaled gains 83 hits and loses 42. The shape check also loses 46 hits
against B8 while reducing shifted false agreements from 262 to 21 of 900.
