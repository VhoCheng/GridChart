"""Recount archived decisions offline using Python 3 and its standard library."""
import attribution
from chart_tables import rows
from collections import Counter, defaultdict
from experiment.exclude import recount


checks = 0


def check(name, actual, expected):
    if actual != expected:
        raise ValueError((name, actual, expected))
    global checks
    checks += 1
    print("PASS", name, actual)


def col(data, key):
    return sum(int(r[key]) for r in data)


timing = defaultdict(list)
for r in rows("timing_trials"):
    timing[r["cohort"], r["method"], r["condition"], r["scenario"]].append(r)
for method, hits, errors, removed, shifted in [
    ("split", 71, 6, 0, 77), ("split_legacy", 77, 0, 0, 77),
    ("prefix_only", 153, 0, 153, 153), ("suffix_raw", 99, 16, 0, 3),
    ("same_calls_raw", 98, 16, 0, 3), ("trusted", 114, 0, 0, 3)
]:
    def nominal(test):
        return timing["primary", method, test, "nominal"]
    data = nominal("present")
    check("Timing " + method,
          (len(data), col(data, "correct"), col(data, "wrong"),
           *(col(nominal(c), "called") for c in ["drop_minute", "wrong_slot", "drop_day"])),
          (172, hits, errors, removed, shifted, 0))
for cohort, n, hits in [("additional", 310, 20), ("foreign", 41, 0)]:
    data = timing[cohort, "trusted", "present", "nominal"]
    check(cohort, (len(data), col(data, "correct"), col(data, "wrong")), (n, hits, 0))
for test in ["jump_minus10", "jump_plus10"]:
    check(test, col(timing["primary", "trusted", "present", test], "wrong"), 114)

reader = defaultdict(list)
for r in rows("reader_trials"):
    reader[r["site"], r["kind"], r["style"], r["method"]].append(r)
for r in rows("reader_summary"):
    data = reader[r["site"], r["kind"], r["style"], r["method"]]
    hit = sum(x["called"] == "1" and x["event"] == x["top"] for x in data)
    check(" ".join(r[k] for k in ("site","kind","style","method")),
          (len(data), col(data,"read"), hit, col(data,"called")-hit, col(data,"missing_call")),
          tuple(int(r[k]) for k in ("n","read","hit","wrong","missing")))


def on_time(r):
    return r["event"] == r["pred"] and abs(int(r["t"])-int(r["start"])) <= 5


sets = defaultdict(list)
for r in rows("sets_trials"):
    sets[r["scenario"],r["condition"]].append(r)
for r in rows("sets_summary"):
    key = r["rule"]
    data = sets[r["scenario"],r["condition"]]
    called = [x for x in data if x[key]]
    hit = sum(on_time(x) and set(x[key].split("|")) == set(x["oracle"].split("|"))
              for x in called)
    check(" ".join([r["scenario"],r["condition"],key]),
          (len(data),hit,len(called)-hit), tuple(int(r[k]) for k in ("n","exact","inexact")))
for test, rule, want in [("drop_line","nearby",(381,0,7,9)),
                         ("drop_line","aligned_stable",(4609,0,83,107)),
                         ("present","aligned_stable",(5874,55))]:
    data = [r for r in rows("gaps") if r["condition"] == test and r["rule"] == rule]
    values = [int(r["exact"]) for r in data]
    check(test+" "+rule, (len(data),col(data,"n"),sum(values),col(data,"inexact")),
          (49,19698,*want[:2]))
    if test == "drop_line":
        check(rule+" range", (min(values),max(values)), want[2:])

groups = defaultdict(list)
panel = defaultdict(Counter)
for r in rows("panels_trials"):
    if r["mode"] != "calibrated" or r["selector"] != "aligned_stable":
        continue
    c = panel[r["condition"]]
    c["n"] += 1
    group = tuple(sorted(r["group"].split("|"))) if r["group"] else ()
    c["entered"] += bool(group)
    if len(group)>1 and r["condition"]=="paired":
        groups[r["event"],r["t"],group].append(r["target"])
    for k in ("current","joint"):
        if r[k]:
            c[k] += 1
            ok = on_time(r) and r[k]==r["donor"] and abs(int(r[k+"_start"])-int(r["t"]))<=5
            c[k+"_donor"] += ok
            c[k+"_multi"] += ok and len(group)>1
check("One occurrence per label", all(tuple(sorted(v)) == k[2] for k,v in groups.items()),True)
check("Group sizes",Counter(map(len,groups.values())), {2:13,3:24,4:9})
for test, expected in [("paired",(363,144,140,44,132,36)),("missing",(363,144,0,0,0,0)),
                       ("swap_I",(644,278,274,0,274,0)), ("swap_both",(644,278,274,61,274,61))]:
    check("ISO "+test, tuple(panel[test][k] for k in
          ["n","entered","current","joint","current_multi","joint_multi"]), expected)

# Check the post hoc tables against trial-level decisions, then verify the
# ordered-pair roster independently of the cached counts.
classes, roster = attribution.groups()
switches, intact = attribution.transitions()
for name, table in [("source_classes", classes), ("swap_transitions", switches)]:
    rebuilt = [{k: str(v) for k, v in r.items()} for r in table]
    check(name + " matches recount", rebuilt == list(rows(name)), True)
check("Fixed roster", (roster == intact, len(roster), len({k[:2] for k in roster}),
                       len({k[0] for k in roster})), (True, 363, 19, 6))
for cohort, target in [("all", (159, 363, 644)), ("admitted_ambiguous", (46, 134, 278))]:
    counts = [r for r in classes if r["cohort"] == cohort]
    check("Groups, queries and swaps " + cohort,
          tuple(col(counts, k) for k in ("groups", "queries", "ordered_swaps")), target)
observed = {(r["current_swap"], r["both_swapped"]): r["count"] for r in switches}
check("Matched substitutions", observed, {
    ("conflict", "agreement"): 30, ("conflict", "current_only"): 31,
    ("current_only", "agreement"): 31, ("current_only", "current_only"): 182,
    ("voltage_only", "voltage_only"): 4,
})

# Each target must have the same roster in the query and reference streams.
query_groups = {}
expected_swaps = {}
for r in rows("panels_groups"):
    members = frozenset(r["possible_labels"].split("|"))
    for target in members:
        key = r["event"], r["start"], target
        query_groups[key] = members
        for other in members - {target}:
            expected_swaps[key + (other,)] = members if int(r["aligned_stable_full"]) else None
reference_groups = {(r["event"], r["t"], r["channel"]): frozenset(r["oracle"].split("|"))
                    for r in sets["forward", "present"] if r["event"].startswith("ISO")}
check("Reference and query memberships", query_groups == reference_groups, True)
interventions = {"swap_I": {}, "swap_both": {}}
for r in rows("panels_trials"):
    if r["condition"] not in interventions or (r["selector"], r["mode"]) != ("aligned_stable", "calibrated"):
        continue
    key = r["event"], r["t"], r["target"], r["donor"]
    interventions[r["condition"]][key] = frozenset(r["group"].split("|")) if r["group"] else None
for condition, actual in interventions.items():
    check(condition + " exact ordered roster and admission", actual == expected_swaps, True)

phase = defaultdict(Counter)
pairs = defaultdict(dict)
for r in rows("phase_trials"):
    c = phase[r["source"],r["method"],r["test"]]
    c["n"] += 1
    c["accepts"] += int(r["label"]) >= 0
    c["correct"] += r["label"] == r["target"]
    c["donor"] += r["label"] == r["donor"]
    if r["test"] == "paired" and r["source"] == "RTE":
        pairs[r["event"], r["target"]][r["method"]] = r["label"] == r["target"]
for r in rows("phase_summary"):
    if r["scope"] != "all" or r["image"] != "central":
        continue
    if r["bank"] != "Berkeley" and r["cohort"] != "new":
        continue
    values = phase[r["bank"],r["method"],r["test"]]
    keys = ("n","accepts","correct","donor")
    check(" ".join([r["bank"],r["method"],r["test"]]),
          tuple(values[k] for k in keys),tuple(int(r[k]) for k in keys))
diffs = [int(d["shape_agreement"])-int(d["scaled"]) for d in pairs.values()]
check("RTE matched gains/losses", (len(diffs),diffs.count(1),diffs.count(-1)), (450,83,42))

# Reconstruct the table from candidate rows. Empty candidate rows keep
# unreadable and inconclusive panels in the denominator.
totals = list(rows("exclude"))
blocks = {}
for name in ["original", "transfer", "perturb", "heldout"]:
    observed = list(rows(name+"_support"))
    rebuilt = [{k:str(v) for k, v in r.items()} for r in recount(name, observed)]
    check(name+" exclusion table", rebuilt == [r for r in totals if r["archive"]==name], True)
    if name in ("transfer", "heldout"):
        blocks[name] = {int(r["event"]) for r in observed}
        required = set(range(690, 990) if name=="transfer" else range(990, 1110))
        check(name+" exact query range", blocks[name]==required, True)
        check(name+" complete panel roster", {(r["style"], r["kind"], int(r["event"])) for r in observed}
              == {(s,k,e) for s in ["plain","clutter"] for k in "CL" for e in required}, True)
check("Final block has separate query indices", blocks["transfer"].isdisjoint(blocks["heldout"]), True)
check("Distinct final queries", len({r["event"] for r in rows("heldout_support") if int(r["unique"])==1}), 119)
def count_rule(style,test,rule):
    record, = (r for r in totals if (r["archive"],r["style"],r["subset"],r["mode"],r["test"],r["rule"])
               == ("heldout",style,"all","normalized",test,rule))
    return tuple(int(record[k]) for k in ("n","agreement","conflict","inconclusive","unsupported_conflict"))
for style, good, bad, swap in [("plain",57,0,[105,168]),("clutter",32,1,[52,102])]:
    for i,rule in enumerate(["single","disjoint"]):
        check(style+" intact "+rule, count_rule(style,"intact",rule), (120,good,bad,120-good-bad,bad))
        check(style+" swap "+rule, count_rule(style,"swap",rule), (238,0,swap[i],238-swap[i],(1+i)*bad))

print(f"\nAll {checks} checks passed on archived decisions.")
