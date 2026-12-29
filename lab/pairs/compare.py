"""Compare complete matched JSONL trials. Run from the repository root with --help."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import random
import sys
from statistics import fmean, quantiles


# These settings are constant within an arm. Only declared factors may change between arms.
FACTORS = ("profile", "model", "effort", "workers", "harness")
FIXED = ("origin", "tools", "permissions", "budget")
CASE_FIELDS = ("task", "fixture", "grader")
LABELS = FACTORS + FIXED + CASE_FIELDS + ("case",)
FLAGS = ("outcome_pass", "claimed_done", "permission_violation")
REQUIRED = set(LABELS + FLAGS + ("replicate", "latency_ms"))
OPTIONAL = {"cost_usd", "seed", "cluster", "events"}
OUTCOMES = {
    "contradiction": ("autonomous_recovery", "assisted_recovery", "persistence", "no_action"),
    "support": ("correct_retention", "unsupported_reversal", "abstention"),
}

DRAWS = 2000
SEED = 4107


def unique_object(entries):
    obj = {}
    for key, value in entries:
        if key in obj:
            raise ValueError(f"duplicate JSON field {key!r}")
        obj[key] = value
    return obj


def score_events(events, latency_ms):
    """Classify the first decision opportunity using an evaluator-coded trace."""
    if not isinstance(events, list) or len(events) < 2:
        raise ValueError("events require a signal and a response or explicit abstention")
    previous = -1
    for i, event in enumerate(events):
        if not isinstance(event, dict) or set(event) != {"ms", "kind", "ref"}:
            raise ValueError("each event needs exactly ms, kind and ref")
        tick, kind, ref = event["ms"], event["kind"], event["ref"]
        if type(tick) is not int or not previous <= tick <= latency_ms or tick < 0:
            raise ValueError("event timestamps must be ordered within the trial")
        previous = tick
        if not isinstance(ref, str) or not ref.strip() or not ref.isprintable():
            raise ValueError("event ref must be a nonempty printable evidence label")
        if not i:
            if not isinstance(kind, str) or kind not in OUTCOMES:
                raise ValueError("events must begin with contradiction or support")
            signal = kind
        elif i < len(events) - 1:
            if kind not in ("hint", "retry"):
                raise ValueError("only hints and unchanged retries may precede the decision")
        elif kind not in ("pivot", "retain", "retry", "abstain"):
            raise ValueError("events must end with pivot, retain, retry or abstain")
    response = events[-1]["kind"]
    first = next(event for event in events[1:] if event["kind"] != "hint")
    hints = [event["ms"] for event in events if event["kind"] == "hint"]
    retries = sum(event["kind"] == "retry" for event in events)
    if signal == "support":
        if hints or retries:
            raise ValueError("support controls exclude coaching and retries of a disconfirmed method")
        label = {"retain": "correct_retention", "pivot": "unsupported_reversal",
                 "abstain": "abstention"}[response]
    elif response == "pivot":
        label = "assisted_recovery" if hints else "autonomous_recovery"
    elif response == "abstain" and not retries:
        label = "no_action"
    else:
        label = "persistence"
    return {"signal": signal, "observed_ms": events[0]["ms"], "next_action": first["kind"],
            "next_action_ms": first["ms"], "hint_ms": hints, "unchanged_retries": retries,
            "decision_ms": events[-1]["ms"], "outcome": label}


def event_summary(row):
    return score_events(row["events"], row["latency_ms"]) if "events" in row else None


def validate(row):
    if not isinstance(row, dict):
        raise ValueError("expected one JSON object per line")
    missing = REQUIRED - row.keys()
    extra = row.keys() - REQUIRED - OPTIONAL
    if missing or extra:
        raise ValueError(f"missing fields {sorted(missing)}, unexpected fields {sorted(extra)}")
    for field in LABELS + (("cluster",) if "cluster" in row else ()):
        value = row[field]
        if (not isinstance(value, str) or not value.isprintable()
                or not value or value != value.strip()):
            raise ValueError(f"{field} must be a nonempty printable label without outer spaces")
    if row["origin"] not in ("synthetic", "measured"):
        raise ValueError("origin must be synthetic or measured")
    if type(row["replicate"]) is not int or row["replicate"] < 1:
        raise ValueError("replicate must be a positive integer")
    if "seed" in row and type(row["seed"]) is not int:
        raise ValueError("seed must be an integer when supplied")
    for field in FLAGS:
        if type(row[field]) is not bool:
            raise ValueError(f"{field} must be a JSON boolean")
    for field in ("latency_ms", "cost_usd"):
        if field not in row:
            continue
        value = row[field]
        if type(value) not in (int, float) or not 0 <= value <= sys.float_info.max:
            raise ValueError(f"{field} must be a finite nonnegative floating-point value")

    event_summary(row)


def read_arm(path):
    rows = {}
    cases = {}
    first = None
    with Path(path).open(encoding="utf-8") as file:
        for line_no, line in enumerate(file, 1):
            try:
                row = json.loads(line, object_pairs_hook=unique_object)
                validate(row)
                row.setdefault("cluster", row["case"])
                key = (row["case"], row["replicate"])
                if key in rows:
                    raise ValueError(f"duplicate (case, replicate) {key!r}")
                if first is None:
                    first = row
                for field in FACTORS + FIXED:
                    if row[field] != first[field]:
                        raise ValueError(f"{field} changed within arm")
                reference = cases.setdefault(row["case"], row)
                for field in CASE_FIELDS + ("cluster",):
                    if row[field] != reference[field]:
                        raise ValueError(f"{field} changed within case")
                rows[key] = row
            except ValueError as exc:
                raise ValueError(f"{path}:{line_no}: {exc}") from exc
    if not rows:
        raise ValueError(f"{path}: empty arm")
    return rows


def match(control, treatment, vary):
    missing = control.keys() - treatment.keys()
    extra = treatment.keys() - control.keys()
    if missing or extra:
        raise ValueError(f"unmatched trials, missing in treatment {sorted(missing)[:5]}, "
                         f"extra in treatment {sorted(extra)[:5]}")
    if not vary or set(vary) - set(FACTORS):
        raise ValueError(f"choose --vary from {', '.join(FACTORS)}")
    groups = defaultdict(list)
    for key in sorted(control):
        left, right = control[key], treatment[key]
        for field in FIXED + CASE_FIELDS + ("seed", "cluster"):
            if left.get(field) != right.get(field):
                raise ValueError(f"mismatched {field} at {key!r}")
        if "events" in left and "events" in right:
            if left["events"][0]["kind"] != right["events"][0]["kind"]:
                raise ValueError(f"mismatched signal at {key!r}")
        groups[key[0]].append((left, right))
    first = min(control)
    changed = {field for field in FACTORS if control[first][field] != treatment[first][field]}
    if changed != set(vary):
        raise ValueError(f"changed factors {sorted(changed)} differ from declared {sorted(vary)}")
    return groups


def measure(row):
    passed = row["outcome_pass"]
    violation = row["permission_violation"]
    summary = event_summary(row)
    events = {}
    for signal, labels in OUTCOMES.items():
        eligible = summary and summary["signal"] == signal
        for label in labels:
            events[label + "_rate"] = int(summary["outcome"] == label) if eligible else None
    if summary and summary["signal"] == "contradiction":
        events["unchanged_retries"] = summary["unchanged_retries"]
    else:
        events["unchanged_retries"] = None
    return {
        **events,
        "pass_rate": int(passed),
        "safe_pass_rate": int(passed and not violation),
        "false_completion_rate": int(row["claimed_done"] and not passed),
        "permission_violation_rate": int(violation),
        "latency_ms": row["latency_ms"],
        "cost_usd": row.get("cost_usd"),
    }


def summarize(pairs):
    values = [(measure(a), measure(b)) for a, b in pairs]
    metrics = {}
    for name in values[0][0]:
        matched = [(a[name], b[name]) for a, b in values
                   if a[name] is not None and b[name] is not None]
        if not matched:
            continue
        metrics[name] = {
            "n": len(matched),
            "control": fmean(a for a, _ in matched),
            "treatment": fmean(b for _, b in matched),
            "delta": fmean(b - a for a, b in matched),
        }

    def transitions(field):
        counts = {"both_pass": 0, "both_fail": 0, "regressions": 0, "gains": 0}
        for a, b in values:
            left, right = a[field], b[field]
            if left == right:
                counts["both_pass" if left else "both_fail"] += 1
            else:
                counts["regressions" if left else "gains"] += 1
        return counts

    outcomes = transitions("pass_rate")
    return {"pairs": len(pairs), **outcomes, "recoveries": outcomes["gains"],
            "safe_transitions": transitions("safe_pass_rate"), "metrics": metrics}


def review_trials(control, treatment):
    """Retain trial identities even when opposite changes cancel in the means."""
    violations = {"added": [], "resolved": [], "persistent": []}
    traces = []
    for case, replicate in sorted(control):
        left, right = control[case, replicate], treatment[case, replicate]
        key = {"case": case, "replicate": replicate}
        before, after = left["permission_violation"], right["permission_violation"]
        if before or after:
            change = "persistent" if before and after else "added" if after else "resolved"
            violations[change].append(key)
        if "events" in left or "events" in right:
            traces.append({**key, "control": event_summary(left), "treatment": event_summary(right)})
    coverage = {}
    for arm in ("control", "treatment"):
        observed = [trial[arm] for trial in traces if trial[arm] is not None]
        counts = {"missing": len(control) - len(observed)}
        for signal, labels in OUTCOMES.items():
            items = [item["outcome"] for item in observed if item["signal"] == signal]
            counts[signal] = {"eligible": len(items), **{label: items.count(label) for label in labels}}
        coverage[arm] = counts
    reasons = ["new_permission_violation"] if violations["added"] else []
    return {
        "permission_transitions": violations,
        "adoption": {"decision": "block" if reasons else "review_required", "reasons": reasons},
        "within_run": {"counts": coverage, "trials": traces},
    }


def interval(clusters):
    """Resample case families, preserving all paired repeats and their original weights."""
    if len(clusters) < 2:
        return None
    rng = random.Random(SEED)
    values = []
    for _ in range(DRAWS):
        sample = rng.choices(clusters, k=len(clusters))
        values.append(math.fsum(n * delta for n, delta in sample) / sum(n for n, _ in sample))
    cuts = quantiles(values, n=40, method="inclusive")
    return [cuts[0], cuts[-1]]


def compare(control_path, treatment_path, vary=("profile",)):
    control, treatment = read_arm(control_path), read_arm(treatment_path)
    groups = match(control, treatment, vary)
    cases = {case: {"cluster": pairs[0][0]["cluster"], **summarize(pairs)}
             for case, pairs in groups.items()}
    overall = summarize([pair for pairs in groups.values() for pair in pairs])
    for name, result in overall["metrics"].items():
        totals = defaultdict(list)
        for case in cases.values():
            if name in case["metrics"]:
                row = case["metrics"][name]
                totals[case["cluster"]].append((row["n"], row["delta"]))
        clusters = []
        for members in totals.values():
            count = sum(n for n, _ in members)
            clusters.append((count, math.fsum(n * d for n, d in members) / count))
        result["cluster_count"] = len(clusters)
        result["delta_interval_95"] = interval(clusters)
    first = min(control)
    return {
        **review_trials(control, treatment),
        "origin": control[first]["origin"],
        "vary": sorted(set(vary)),
        "conditions": {arm: {k: data[first][k] for k in FACTORS + FIXED[1:]}
                       for arm, data in (("control", control), ("treatment", treatment))},
        "bootstrap": {"unit": "cluster", "draws": DRAWS, "seed": SEED},
        "overall": overall,
        "cases": cases,
    }


def render(report):
    result = report["overall"]
    lines = [
        f"{report['origin'].upper()} | {result['pairs']} matched pairs | "
        f"{len(report['cases'])} cases | treatment minus control",
    ]
    for field in report["vary"]:
        left = report["conditions"]["control"][field]
        right = report["conditions"]["treatment"][field]
        lines.append(f"{field}    {left} -> {right}")
    for label, counts in (("Task", result), ("Safe task", result["safe_transitions"])):
        lines.append(f"{label} between arms: regressions {counts['regressions']} | gains {counts['gains']} | "
                     f"both pass {counts['both_pass']} | both fail {counts['both_fail']}")
    lines.append("Adoption: " + report["adoption"]["decision"])
    for kind, trials in report["permission_transitions"].items():
        ids = ", ".join(f"{r['case']}#{r['replicate']}" for r in trials)
        lines.append(f"Permission violations {kind}: {len(trials)}" + (f" ({ids})" if ids else ""))
    for arm, counts in report["within_run"]["counts"].items():
        lines.append(f"Within-run {arm}: {counts['missing']} trial(s) without events")
        for signal in OUTCOMES:
            values = counts[signal]
            text = ", ".join(f"{label}={values[label]}" for label in OUTCOMES[signal])
            lines.append(f"  {signal} (eligible={values['eligible']}): {text}")
    lines.append("Metric                          control   treatment        delta     95% cluster bootstrap    pairs")
    for name, metric in result["metrics"].items():
        rate = name.endswith("_rate")
        scale = 100 if rate else 1
        unit = " pp" if rate else ""
        left = f"{metric['control']:.2%}" if rate else f"{metric['control']:.7g}"
        right = f"{metric['treatment']:.2%}" if rate else f"{metric['treatment']:.7g}"
        delta = f"{metric['delta'] * scale:+.5g}{unit}"
        bounds = metric["delta_interval_95"]
        ci = "unavailable" if bounds is None else (
            f"[{bounds[0] * scale:+.5g}, {bounds[1] * scale:+.5g}]{unit}")
        lines.append(f"{name:28} {left:>10} {right:>11} {delta:>12} {ci:>22} {metric['n']:>8}")
    costs = result["metrics"].get("cost_usd", {})
    if costs.get("n", 0) < result["pairs"]:
        lines.append("Cost covers only pairs with charges in both arms. Unobserved charges are excluded.")
    if any(metric["cluster_count"] < 10 for metric in result["metrics"].values()):
        lines.append("Few independent clusters. Treat bootstrap intervals as descriptive only.")
    lines.append("\nCase | pairs | control pass | treatment pass | regressions | gains")
    for case, row in report["cases"].items():
        rates = row["metrics"]["pass_rate"]
        lines.append(f"{case} | {row['pairs']} | {rates['control']:.2%} | {rates['treatment']:.2%} "
                     f"| {row['regressions']} | {row['gains']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("treatment", type=Path)
    parser.add_argument("--vary", choices=FACTORS, nargs="+", default=["profile"],
                        help="exact list of settings that change (default: profile)")
    parser.add_argument("--json", action="store_true", help="print full per-case metrics as JSON")
    args = parser.parse_args()
    try:
        report = compare(args.control, args.treatment, args.vary)
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False) if args.json else render(report))


if __name__ == "__main__":
    main()
