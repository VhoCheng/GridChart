"""Decision rules for precomputed chart matches and sampled waveforms.

These primitives omit digitization, archive searches, enrollment and evaluation.
Use positive physical units per vertical pixel. Decisions return None on abstention.
"""

from math import fsum, isfinite, sqrt
from statistics import median, stdev
from typing import NamedTuple

CAP = 0.018034400408632516  # Hz


class Match(NamedTuple):
    """Best minute match, with an optional independent split-test result."""

    day: str
    start: int  # seconds since midnight
    rmse: float
    split: bool = False


def _consensus(votes, span):
    """Return the winning day and origins, if sufficiently supported."""
    def cluster(points):
        choices = ((d, [x for a, x in points if a == d and s <= x <= s + span])
                   for d, s in points)
        return min(choices, key=lambda p: (-len(p[1]), max(p[1]) - min(p[1]),
                                           p[0], min(p[1])))

    if votes:
        day, times = cluster(votes)
        lo, hi = min(times), max(times)
        rest = [(d, t) for d, t in votes if d != day or not lo <= t <= hi]
        rival = len(cluster(rest)[1]) if rest else 0
        if len(times) >= max(3, 2 * rival):
            return day, times


def contextual_time(matches, target, clock):
    """Return (day, corrected second) for a zero-based suffix minute.

    Pass one Match per minute, or None below 85% coverage. Use separate
    interpolation before and after the first third. Clock is the printed
    origin in seconds. Set split=True only if the best error is at most half
    the best disjoint or other-day error and independent half searches each
    recover the day and expected half start within five seconds.
    """
    cut = len(matches) // 3
    if not cut <= target < len(matches):
        raise ValueError("target must be in the scored suffix")
    local = matches[target]
    if local is None or not 0 <= local.rmse <= CAP:
        return None

    def vote(indices, span):
        origins = []
        for i in indices:
            m = matches[i]
            if m is not None and 0 <= m.rmse <= CAP:
                origins.append((m.day, m.start - 60 * i))
        return _consensus(origins, span)

    prefix = vote(range(cut), 2)
    if not prefix or prefix[0] != local.day:
        return None
    offsets = [t - clock for t in prefix[1]]
    if max(map(abs, offsets)) > 15:
        return None
    suffix = vote((i for i in range(cut, len(matches)) if abs(i - target) > 1), 4)
    if suffix:
        expected = round(median(suffix[1])) + 60 * target
        if suffix[0] != local.day or abs(expected - local.start) > 2:
            return None
    elif not local.split:
        return None
    return local.day, local.start - round(median(offsets))


def _beats(q, u, v, blocks):
    """Check projection, both halves and dispersion against one rival."""
    gap = [fsum((q[i] - v[i]) ** 2 - (q[i] - u[i]) ** 2 for i in block)
           for block in blocks]
    separation = fsum((u[i] - v[i]) ** 2 for block in blocks for i in block)
    margin = fsum(gap)
    return (separation > 0 and margin > separation / 2
            and all(fsum(g for g, b in zip(gap, blocks) if b[0] // 150 == h) > 0
                    for h in (0, 1))
            and margin > 3 * sqrt(len(blocks)) * stdev(gap))


def stable_group(query, groups, pixel, native_rate):
    """Select a group at an already corroborated common start (forward split).

    Map each disjoint tuple of enrolled labels to one complete 300-point
    5 Hz reference. Supply None if no member is complete or members disagree.
    Query gaps may be NaN. The block comparison is a stability heuristic.
    """
    if len(query) != 300 or native_rate not in (10, 30):
        raise ValueError("expected 300 samples and 10 or 30 Hz native rate")
    if len(groups) < 2:
        return None
    blocks = [[i for i in range(j, j + 25) if isfinite(query[i])]
              for j in range(0, 300, 25)]
    if any(sum(len(b) >= 13 for b in half) < 3 for half in (blocks[:6], blocks[6:])):
        return None
    blocks = [b for b in blocks if len(b) >= 13]
    if len(blocks) < 8:
        return None
    valid = [i for b in blocks for i in b]
    aligned = {}
    for group, r in groups.items():
        if not group or r is None or len(r) != 300 or not all(map(isfinite, r)):
            return None
        aligned[group] = [x + (r[max(0, i - 1)] - x) * (5 / native_rate)
                          for i, x in enumerate(r)]
    scores = {g: fsum((query[i] - u[i]) ** 2 for i in valid) for g, u in aligned.items()}
    best, second = sorted(scores, key=scores.get)[:2]
    if len(best) > 4 or scores[best] == scores[second]:
        return None
    if sqrt(scores[best] / len(valid)) > max(0.0015, 1.5 * pixel):
        return None
    if all(_beats(query, aligned[best], v, blocks) for g, v in aligned.items() if g != best):
        return best


def b8_residual(query, reference):
    """Return 112 signed eighth differences with query samples at even indices."""
    if len(query) != 60 or len(reference) != 60:
        raise ValueError("expected 60 samples per stream")
    z = [x for pair in zip(query, reference) for x in pair]
    if not all(map(isfinite, z)):
        raise ValueError("B8 requires complete streams")
    weights = (1, -8, 28, -56, 70, -56, 28, -8, 1)
    return [(-1) ** j * fsum(w * z[j + k] for k, w in enumerate(weights)) / 128
            for j in range(112)]


def panel_winner(query, references, pixel, centered=True):
    """Rank label-to-reference entries at known time by B8 RMS.

    With centered=True the winner must also uniquely minimize centered RMS.
    The ratio and calibrated cap apply only to the uncentered score.
    """
    if len(references) < 2:
        return None
    scores, shape = {}, {}
    for label, ref in references.items():
        r = b8_residual(query, ref)
        mean = fsum(r) / len(r)
        scores[label] = sqrt(fsum(x * x for x in r) / len(r))
        shape[label] = fsum((x - mean) ** 2 for x in r)
    best, second = sorted(scores, key=scores.get)[:2]
    ref = references[best]
    cap = max(1.5 * pixel, 2 * median(abs(a - b) for a, b in zip(ref, ref[1:])))
    if scores[second] <= 0 or scores[best] > min(cap, 0.4 * scores[second]):
        return None
    if centered and any(shape[g] <= shape[best] for g in shape if g != best):
        return None
    return best


def paired_label(current, voltage):
    """Compare two (query, references, pixel) triples. Agreement cannot prove origin."""
    a = panel_winner(*current)
    b = panel_winner(*voltage)
    return a if a == b else None
