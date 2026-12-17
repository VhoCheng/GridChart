"""Recount corrected image, panel and support-set results from archived decisions.

Use python3 verify_new.py. Only the Python standard library is required. This
script does not run the extractors, refit curves or simulate new trials.
"""
from collections import Counter, defaultdict
from itertools import chain, product
from chart_tables import rows

checks = 0


def check(name, observed, expected):
    global checks
    if observed != expected:
        raise AssertionError(f"{name}: observed {observed!r}, expected {expected!r}")
    checks += 1


def compare(name, keys, columns, measured):
    """Compare every stratum, even those containing zero accepted queries."""
    source = list(rows(name))
    indexed = {tuple(r[k] for k in keys.split()): r for r in source}
    check(name + " unique keys", len(indexed), len(source))
    check(name + " complete strata", set(indexed), set(measured))
    for key, row in indexed.items():
        check((name, key), tuple(measured[key]), tuple(int(row[c]) for c in columns.split()))


def corrected():
    # n, readable, top-ranked target, correct, wrong, accepted after deletion
    anchors = {
        "LineFormer": [(30, 30, 29, 21, 0, 2), (30, 30, 19, 1, 0, 0)],
        "linear":     [(30, 30, 30, 30, 0, 2), (30, 30, 30, 27, 0, 1)],
        "guided":     [(30, 30, 30, 28, 0, 2), (30, 30, 30, 24, 0, 1)],
        "part1":      [(30, 30, 30, 28, 0, 0), (30, 30, 30, 19, 0, 1)],
        "part2":      [(30, 30, 30, 29, 0, 0), (30, 30, 29, 27, 0, 1)],
        "full":       [(30, 30, 30, 28, 0, 2), (30, 30, 30, 24, 0, 1)],
        "halves":     [(30, 30, 30, 27, 0, 0), (30, 30, 30, 19, 0, 0)],
    }
    items = list(chain(rows("corrected_color"), rows("corrected_lf")))
    records = {(r["event"], r["kind"], r["condition"], r["method"]): r for r in items}
    events = {r["event"] for r in items}
    check("corrected image roster", (len(events), len(items), len(records)), (30, 840, 840))
    panels = {e: int(records[e, "C", "intact", "linear"]["n_panels"]) for e in events}
    check("corrected subplot counts", Counter(panels.values()), {1: 8, 2: 9, 3: 13})
    check("common crop layout", all(int(r["n_panels"]) == panels[r["event"]] for r in items), True)
    for e, k, test in product(events, "CL", ("intact", "removed")):
        def answer(method):
            return records[e, k, test, method]["accepted"]
        full = answer("linear") if answer("linear") == answer("guided") else ""
        halves = full if full == answer("part1") == answer("part2") else ""
        if (full, halves) != (answer("full"), answer("halves")):
            raise AssertionError(f"Reader agreement mismatch for {e}, {k}, {test}")
    for method, refs in anchors.items():
        for k, ref in zip("CL", refs):
            x = [records[e, k, "intact", method] for e in events]
            check(("corrected", method, k), (
                len(x), sum(int(r["read"]) for r in x), sum(r["top"] == r["event"] for r in x),
                sum(r["accepted"] == r["event"] for r in x),
                sum(r["accepted"] not in ("", r["event"]) for r in x),
                sum(bool(records[e, k, "removed", method]["accepted"]) for e in events)), ref)
    return panels


def iso():
    seen = set()
    tab = defaultdict(Counter)
    fields = "n entered current_calls current_correct voltage_calls voltage_correct joint_calls joint_correct conflict"
    for r in rows("iso_trials"):
        addr = tuple(r[k] for k in "event t target style condition donor selector".split())
        if addr in seen:
            raise AssertionError(f"Duplicate ISO record {addr}")
        seen.add(addr)
        t = int(r["t"])
        i, v = r["current"], r["voltage"]
        joint = i if i and i == v and abs(int(r["current_start"]) - int(r["voltage_start"])) <= 1 else ""
        if r["joint"] != joint or (joint and r["joint_start"] != r["current_start"]):
            raise AssertionError(f"ISO pairing mismatch at {addr}")
        values = Counter(n=1, entered=int(r["entered"]), conflict=int(bool(i and v and i != v)))
        for col in ("current", "voltage", "joint"):
            values[col + "_calls"] = int(bool(r[col]))
            hit = (r[col] == r["target"] and r["pred"] == r["event"]
                   and abs(int(r["start"]) - t) <= 5 and abs(int(r[col + "_start"]) - t) <= 5)
            if int(hit) != int(r[col + "_correct"]) or (r[col] and not values["entered"]):
                raise AssertionError(f"ISO scoring mismatch at {addr}, {col}")
            values[col + "_correct"] = int(hit)
        for population in (["all", "ambiguous"] if int(r["size"]) > 1 else ["all"]):
            tab[r["style"], r["selector"], population, r["condition"]].update(values)
    check("ISO trials and strata", (len(seen), len(tab)), (16112, 64))
    compare("iso_summary", "style selector population condition", fields,
            {k: [v[c] for c in fields.split()] for k, v in tab.items()})
    for gate, ref in [("time_only", (363, 350, 143, 245)), ("aligned_stable", (144, 140, 44, 61))]:
        a = tab["clear", gate, "all", "paired"]
        b = tab["clear", gate, "all", "swap_I"]
        check(("ISO clear", gate), (a["entered"], a["current_correct"], a["joint_correct"], b["conflict"]), ref)


def event(x):
    return x.split("|")[0]


def schedule(labels, swap):
    # Berkeley substitutions are within-event. RTE uses adjacent release indices.
    by_event = defaultdict(list)
    for x in labels:
        by_event[event(x)].append(x)
    for x in labels:
        if not swap:
            yield x, x
        elif x.endswith("|RTE"):
            for offset in (-1, 1):
                for other in by_event.get(str(int(event(x)) + offset), []):
                    yield x, other
        else:
            for other in by_event[event(x)]:
                if other != x:
                    yield x, other


def panel_scores(name, panels):
    groups = defaultdict(dict)
    for r in rows(name):
        k, x = r["kind"], r["event"] + "|" + r["device"]
        method = r["method"]
        cap = 0.5 if method == "Linear" else 0.15
        for prefix in ("full", "deleted", "event_out"):
            best, second = (float(r[prefix + suffix]) for suffix in ("_best", "_second"))
            answer = r[prefix + "_top"] if best <= cap and second > 0 and best <= second / 2 else ""
            if answer != r[prefix + "_answer"]:
                raise AssertionError(f"Panel gate mismatch for {x}, {method}, {prefix}")
        if name == "original" and panels[r["event"]] != int(r["panels"]):
            raise AssertionError(f"Inconsistent number of panels for {x}")
        pops = ["all"]
        if name == "original" and int(r["panels"]) > 1:
            pops.append("multiple")
        if name in {"transfer","heldrank"} and r["unique"] == "1":
            pops.append("unique")
        for pop in pops:
            key = r["style"], pop, method, k
            if x in groups[key]:
                raise AssertionError(f"Duplicate panel {key}, {x}")
            groups[key][x] = r
    results, pairs = {}, {}
    for (style, pop, method, kind), data in groups.items():
        vals = list(data.values())
        results[style, pop, method, kind] = (
            len(vals), sum(r["full_top"] == x for x, r in data.items()),
            sum(r["full_answer"] == x for x, r in data.items()),
            sum(r["full_answer"] not in ("", x) for x, r in data.items()),
            sum(not r["full_answer"] for r in vals), sum(bool(r["deleted_answer"]) for r in vals),
            sum(bool(r["event_out_answer"]) for r in vals))
        if kind != "L":
            continue
        current = groups[style, pop, method, "C"]
        if set(data) != set(current):
            raise AssertionError("Different current and voltage panel rosters")
        for test in ("intact", "swap_current"):
            tally = Counter()
            for x, y in schedule(data, test != "intact"):
                i, v = current[y]["full_answer"], data[x]["full_answer"]
                if i and v:
                    label = "agree" if i == v else "conflict"
                else:
                    label = "one" if i or v else "none"
                tally[label] += 1
                tally["n"] += 1
                tally["wrong"] += label == "agree" and (x != y or i != x)
                tally["wrong_conflict"] += label == "conflict" and (i != y or v != x)
            pairs[style, pop, method, test] = [tally[k] for k in "n agree conflict one none wrong wrong_conflict".split()]
    check(name + " method strata", len(results), 20 if name == "original" else 40)
    compare(name + "_summary", "style population method kind",
            "n top correct wrong abstain deleted event_out", results)
    compare(name + "_pairs", "style population method test",
            "n agree conflict one none wrong wrong_conflict", pairs)


def classify(i, v, rule):
    if len(i) != 1 or not v or (rule == "single" and len(v) != 1):
        return "abstain"
    if i == v:
        return "agree"
    return "conflict" if i.isdisjoint(v) else "abstain"


def support(name, selected):
    entries = defaultdict(dict)
    for r in rows(name + "_support"):
        x = r["event"] + "|" + r["device"]
        candidates = entries[r["style"], r["kind"], x]
        if r["candidate"]:
            if r["candidate"] in candidates or not float(r["normalized"]) <= 0.15:
                raise AssertionError(f"Invalid support shortlist for {x}")
            candidates[r["candidate"]] = r
    counts, pairs = {}, {}
    numeric = "n agree conflict abstain wrong_agree wrong_conflict unsupported"
    settings = [("normalized", "0.15")] + list(product(("flat", "slope"), ("0.5", "1.0", "1.5", "2.0")))
    for style in {s for s, k, x in entries}:
        labels = sorted(x for s, k, x in entries if s == style and k == "C")
        voltage = sorted(x for s, k, x in entries if s == style and k == "L")
        check(style + " paired roster", labels, voltage)
        check(style + " query count", len(labels), 300 if name == "transfer" else 65)
        for method, cap in settings:
            channels = {}
            for k in "CL":
                panels = {x: {z for z, row in entries[style, k, x].items() if float(row[method]) <= float(cap)}
                          for x in labels}
                channels[k] = panels
                counts[style, k, method, cap] = (
                    len(panels), sum(x in v for x, v in panels.items()), sum(not v for v in panels.values()),
                    sum(len(v) > 1 for v in panels.values()), sum(v == {x} for x, v in panels.items()),
                    sum(len(v) == 1 and x not in v for x, v in panels.items()),
                    sum(len(v - {x}) == 1 for x, v in panels.items()),
                    sum(sum(event(t) != event(x) for t in v) == 1 for x, v in panels.items()))
            for rule, test in product(("single", "set"), ("intact", "swap")):
                stat = Counter()
                for x, y in schedule(labels, test == "swap"):
                    i, v = channels["C"][y], channels["L"][x]
                    label = classify(i, v, rule)
                    stat["n"] += 1
                    stat[label] += 1
                    stat["wrong_agree"] += label == "agree" and (x != y or i != {x})
                    stat["wrong_conflict"] += label == "conflict" and x == y
                    stat["unsupported"] += label == "conflict" and (y not in i or x not in v)
                pairs[style, method, cap, rule, test] = [stat[k] for k in numeric.split()]
            if (method, cap) == ("slope", "1.5"):
                selected[style] = channels
    compare(name + "_support_counts", "style kind method cap",
            "n covered empty ambiguous correct wrong deleted event_out", counts)
    compare(name + "_support_pairs", "style method cap rule test", numeric, pairs)


def matched(selected):
    by_event, donor_types = defaultdict(Counter), Counter()
    c = selected["original"]
    for x, y in schedule(c["C"], True):
        i, v = c["C"][y], c["L"][x]
        a, b = (classify(i, v, rule) == "conflict" for rule in ("single", "set"))
        by_event[event(x)].update(n=1, singleton=int(a), set_rule=int(b), gained=int(b) - int(a))
        if b and not a:
            donor_types[y.split("|")[1], tuple(sorted(z.split("|")[1] for z in v))] += 1
    cols = "n singleton set_rule gained"
    compare("paired_events", "event", cols,
            {(e,): [v[k] for k in cols.split()] for e, v in by_event.items()})
    check("Original swaps", tuple(sum(v[k] for v in by_event.values()) for k in cols.split()), (96, 38, 59, 21))
    check("Improved events", (sum(v["gained"] > 0 for v in by_event.values()), len(by_event)), (11, 22))
    check("Direction of incremental conflicts", donor_types, {("B90", ("FG", "FL")): 21})
    roster = {}
    fields = "n wrong_voltage ungated roster_check agreed wrong_agreed"
    for style in ("original", "jpeg90", "small"):
        c = selected[style]
        for test in ("none", "missing_V", "missing_other"):
            t = Counter()
            for x, i in c["C"].items():
                peers = sorted(z for z in c["L"] if event(z) == event(x))
                if test == "missing_other" and len(peers) == 1:
                    continue
                omit = {x} if test == "missing_V" else set()
                if test == "missing_other":
                    omit = {peers[(peers.index(x) + 1) % len(peers)]}
                v = c["L"][x] - omit
                label = classify(i, v, "set")
                t.update(n=1, wrong_voltage=int(len(v) == 1 and x not in v),
                         ungated=int(label == "conflict"), roster_check=int(label == "conflict" and i.isdisjoint(omit)),
                         agreed=int(label == "agree"), wrong_agreed=int(label == "agree" and x not in i))
            roster[style, test] = [t[k] for k in fields.split()]
    compare("roster", "style test", fields, roster)


if __name__ == "__main__":
    layout = corrected()
    iso()
    for dataset in ("original", "transfer", "heldrank"):
        panel_scores(dataset, layout)
    selected = {}
    for dataset in ("original", "transfer", "perturb"):
        support(dataset, selected)
    matched(selected)
    print(f"All {checks} new checks passed.")
