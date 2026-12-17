"""Post hoc counts for the full fixed archive and paired substitutions.

Run with python3 attribution.py to print the two CSV tables. The group
assignments are archived, not estimated by this script.
"""
import csv
import sys
from collections import Counter
from chart_tables import rows


def groups():
    """Count groups by multiplicity and verify the scheduled roster."""
    totals, selected = Counter(), Counter()
    labels = set()
    for r in rows("panels_groups"):
        k = int(r["size"])
        members = r["possible_labels"].split("|")
        if (sorted(members) != sorted(r["scheduled_labels"].split("|"))
                or len(set(members)) != k or int(r["scheduled"]) != k
                or int(r["complete"]) != 1):
            raise ValueError("Incomplete group")
        for member in members:
            key = r["event"], r["start"], member
            if key in labels:
                raise ValueError("Repeated target")
            labels.add(key)
        totals[k] += 1
        if int(r["aligned_stable_full"]):
            selected[k] += 1
    table = []
    for tag, counts in [("all", totals), ("admitted_ambiguous", selected)]:
        for k in sorted(totals):
            n = counts[k]
            table.append(dict(cohort=tag, size=k, groups=n, queries=k*n,
                              ordered_swaps=k*(k-1)*n))
    return table, labels


def outcome(r):
    i, v, pair = r["current"], r["voltage"], r["joint"]
    if not i or not v:
        if pair:
            raise ValueError("Agreement without two accepted panels")
        return "current_only" if i else "voltage_only" if v else "neither"
    if i != v:
        if pair:
            raise ValueError("Agreement with conflicting labels")
        return "conflict"
    return "agreement" if pair == i else "time_disagreement"


def transitions():
    """Link interventions by event, time, target and donor before counting."""
    paired, single, double = {}, {}, {}
    for r in rows("panels_trials"):
        if (r["selector"], r["mode"]) != ("aligned_stable", "calibrated"):
            continue
        key = r["event"], r["t"], r["target"]
        if r["condition"] == "paired":
            if key in paired:
                raise ValueError("Duplicate intact query")
            paired[key] = r
        elif r["condition"] in ("swap_I", "swap_both") and r["group"]:
            target = single if r["condition"] == "swap_I" else double
            address = key + (r["donor"],)
            if address in target:
                raise ValueError("Duplicate substitution")
            target[address] = r
    if set(single) != set(double):
        raise ValueError("Mismatched intervention keys")
    counts = Counter()
    for key, first in single.items():
        second = double[key]
        donor = paired[key[:2] + (key[-1],)]
        for col in ("pred", "start", "group", "current", "current_start",
                    "voltage", "voltage_start", "joint", "joint_start"):
            if second[col] != donor[col]:
                raise ValueError("Double swap differs from its intact donor")
        if first["current"] != second["current"] or first["voltage"] != paired[key[:3]]["voltage"]:
            raise ValueError("Panel decision mismatch")
        counts[outcome(first), outcome(second)] += 1
    result = [dict(current_swap=a, both_swapped=b, count=n)
              for (a,b),n in sorted(counts.items())]
    return result, set(paired)


if __name__ == "__main__":
    for fn in [groups, transitions]:
        table, _ = fn()
        out = csv.DictWriter(sys.stdout, fieldnames=list(table[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(table)
