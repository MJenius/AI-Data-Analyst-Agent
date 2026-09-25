"""Regenerate stratified and repair analyses from frozen Phase 10 artifacts."""
from __future__ import annotations

import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from agent_platform.experiments.evaluation_support import evaluate_selective_predictions


def group(rows: list[dict], key: str) -> dict[str, dict]:
    buckets: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        buckets[str(row.get(key) or "unknown")].append(row)
    return {
        name: {
            "n": len(items), "equivalent": sum(bool(x.get("equivalent_match")) for x in items),
            "equivalence_rate": sum(bool(x.get("equivalent_match")) for x in items) / len(items),
            "execution_success": sum(bool(x.get("sql_execution_success")) for x in items),
            "execution_rate": sum(bool(x.get("sql_execution_success")) for x in items) / len(items),
        }
        for name, items in sorted(buckets.items())
    }


def analyze(summary: dict, dataset: list[dict], repair: dict) -> dict:
    rows = summary["results"]
    types = {q["id"]: q.get("query_type", "unknown") for q in dataset}
    typed_rows = [{**r, "query_type": types.get(r["query_id"], "unknown")} for r in rows]
    latencies = [float(r["latency_seconds"]) for r in rows if r.get("latency_seconds") is not None]
    repair_counts = Counter(len(r.get("repair_events") or []) for r in rows)
    errors = Counter(str(r.get("error_category") or "unknown") for r in rows)
    triggered = [r for r in rows if r.get("repair_events")]
    untriggered = [r for r in rows if not r.get("repair_events")]
    transitions = repair.get("semantic_transitions", {})
    execution = repair.get("execution_transitions", {})
    counts = {
        "semantic_recovery": transitions.get("truly_recovered_count", 0),
        "syntactic_only_recovery": execution.get("syntactic_only_recovery", {}).get("count", 0),
        "no_meaningful_change": transitions.get("maintained_correct_count", 0) + transitions.get("remained_incorrect_count", 0),
        "semantic_regression": transitions.get("harmed_false_positive_count", 0),
        "execution_regression": execution.get("execution_regression", {}).get("count", repair.get("pre_repair_syntax_valid", 0) - repair.get("post_repair_syntax_valid", 0)),
        "failed_repair": transitions.get("remained_incorrect_count", 0),
    }
    total = repair.get("total_repair_triggered", len(triggered))
    denominator = len(rows)
    repair_rows = [{"class": name, "count": count, "rate_of_triggered": count / total if total else 0} for name, count in counts.items()]
    return {
        "schema_version": 1,
        "source": "frozen results/phase10/live_500_benchmark_run/summary.json",
        "query_count": len(rows),
        "by_query_type": group(typed_rows, "query_type"),
        "by_complexity": group(typed_rows, "difficulty"),
        "by_domain": group(typed_rows, "category"),
        "execution_correctness_gap": {
            "execution_success": sum(bool(r.get("sql_execution_success")) for r in rows),
            "execution_success_but_not_equivalent": sum(bool(r.get("sql_execution_success")) and not bool(r.get("equivalent_match")) for r in rows),
        },
        "error_categories": dict(sorted(errors.items())),
        "repair": {
            "triggered_queries": len(triggered), "untriggered_queries": len(untriggered), "fraction_of_benchmark": len(triggered) / denominator if denominator else 0,
            "triggered_equivalence_rate": sum(bool(r.get("equivalent_match")) for r in triggered) / len(triggered) if triggered else None,
            "untriggered_equivalence_rate": sum(bool(r.get("equivalent_match")) for r in untriggered) / len(untriggered) if untriggered else None,
            "event_count_distribution": dict(sorted(repair_counts.items())), "transition_counts": counts,
            "classification_rows": repair_rows,
            "recovery_rate": counts["semantic_recovery"] / total if total else 0,
            "regression_rate": counts["semantic_regression"] / total if total else 0,
            "net_semantic_effect": counts["semantic_recovery"] - counts["semantic_regression"],
        },
        "latency_seconds": {
            "n": len(latencies), "mean": statistics.mean(latencies) if latencies else None,
            "median": statistics.median(latencies) if latencies else None,
            "min": min(latencies) if latencies else None, "max": max(latencies) if latencies else None,
            "p95": _percentile(latencies, .95),
        },
        "confidence": {"available": any(r.get("confidence") is not None for r in rows), "selective_analysis": None},
        "stored_fields_audit": {
            "available_per_query": sorted(rows[0]) if rows else [],
            "not_stored_per_query": ["reference_sql", "result_sets", "validation_trace", "planner_output", "retrieval_scores", "confidence", "model_calls", "token_counts", "cost"],
        },
    }


def _percentile(values: list[float], percentile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def render(report: dict) -> str:
    lines = ["# Offline analysis of the frozen 500-query benchmark", "",
             "Generated exclusively from stored outputs. No model inference was performed.", "",
             "## Historical results breakdown", "",
             "| Group | Value | N | Equivalence | Execution |", "|---|---|---:|---:|---:|"]
    for label, key in (("Query type", "by_query_type"), ("Complexity", "by_complexity"), ("Domain", "by_domain")):
        for name, m in report[key].items():
            lines.append(f"| {label}: {name} | | {m['n']} | {m['equivalence_rate']:.1%} | {m['execution_rate']:.1%} |")
    lines += ["", "## Repair-triggered and non-triggered comparisons", "",
              "| Cohort | Queries | Equivalent | Rate |", "|---|---:|---:|---:|"]
    for label, field in (("Verifier/repair event present", "triggered"), ("No repair event", "untriggered")):
        n = report["repair"][f"{field}_queries"]
        rate = report["repair"][f"{field}_equivalence_rate"]
        eq = round((rate or 0) * n)
        lines.append(f"| {label} | {n} | {eq} | {rate:.1%} |" if rate is not None else f"| {label} | {n} | unavailable | unavailable |")
    lines += ["", "Repair-event count distribution (queries): " + ", ".join(f"{count} event(s): {n}" for count, n in report["repair"]["event_count_distribution"].items()) + ".",
              "", "Stored error-category counts: " + ", ".join(f"{name}: {count}" for name, count in report["error_categories"].items()) + "."]
    repair = report["repair"]
    lines += ["", "## Repair outcomes", "", "| Classification | Cases | Share of 101 triggered |", "|---|---:|---:|"]
    lines += [f"| {r['class'].replace('_', ' ')} | {r['count']} | {r['rate_of_triggered']:.1%} |" for r in repair["classification_rows"]]
    lines += ["", f"Repairs affected {repair['triggered_queries']}/{report['query_count']} queries ({repair['fraction_of_benchmark']:.1%}). Semantic recovery: {repair['transition_counts']['semantic_recovery']}; semantic regression: {repair['transition_counts']['semantic_regression']}; net semantic effect: {repair['net_semantic_effect']:+d}. The verified cache records 101 executable pre-repair and 97 executable post-repair, implying 4 execution regressions and no syntax-only recovery. 'Failed repair' is the 26 cases that remained semantically incorrect; categories overlap across execution and semantic dimensions.",
              "", "## Latency and execution/correctness gap", "",
              f"{report['execution_correctness_gap']['execution_success']} executions succeeded; {report['execution_correctness_gap']['execution_success_but_not_equivalent']} were not equivalent.",
              f"Latency seconds (stored per-query values): mean {report['latency_seconds']['mean']:.2f}, median {report['latency_seconds']['median']:.2f}, p95 {report['latency_seconds']['p95']:.2f}, min {report['latency_seconds']['min']:.2f}, max {report['latency_seconds']['max']:.2f}.",
              "", "## Availability limits", "", "Stored query rows do not contain reference SQL/result sets, validation traces, planner output, retrieval scores, calibrated confidence, model-call counts, tokens, or provider pricing data. No selective-risk, historical cost, or confidence analysis is reported.",
              "", "## Future work status", "", "Schema perturbation, selective prediction, and instrumentation interfaces are implemented for future runs; these experiments have not been freshly evaluated. The 500-query benchmark remains frozen.",
              "", '"The full 500-query benchmark was not rerun during this update because the existing benchmark is computationally expensive; this release performs offline analysis and infrastructure improvements around the frozen benchmark."', ""]
    return "\n".join(lines)


def main() -> None:
    summary = json.loads((ROOT / "results/phase10/live_500_benchmark_run/summary.json").read_text(encoding="utf-8"))
    dataset = json.loads((ROOT / "tests/evaluation/benchmark_dataset_500.json").read_text(encoding="utf-8"))
    repair = json.loads((ROOT / "results/phase10/repair_audit_cache.json").read_text(encoding="utf-8"))
    report = analyze(summary, dataset, repair)
    base = ROOT / "results/phase10"
    (base / "offline_analysis.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (base / "offline_analysis.md").write_text(render(report), encoding="utf-8")
    print(f"Wrote {base / 'offline_analysis.json'} and {base / 'offline_analysis.md'}")


if __name__ == "__main__":
    main()
