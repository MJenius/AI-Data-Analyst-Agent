"""Phase 10 Comprehensive Ablation & Comparison Report Generator."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from agent_platform.experiments.stat_analysis import mcnemar_test

ABLATION_DIR = ROOT / "results" / "phase10" / "ablation"
REPORT_PATH = ABLATION_DIR / "ablation_report.md"
COMPARISON_REPORT_PATH = ROOT / "results" / "phase10" / "phase10_comparison_report.md"
DATA_VALIDATION_PATH = ROOT / "results" / "phase10" / "benchmark_500_validation_report.json"
REPAIR_AUDIT_PATH = ROOT / "results" / "phase10" / "repair_audit_cache.json"
VALIDATION_REPORT_PATH = ROOT / "results" / "phase10" / "final_research_validation_report.json"
README_PATH = ROOT / "README.md"

CONFIG_LABELS = {
    "rag_only": "Config A: RAG Only (Fallback Baseline)",
    "rag_planner": "Config B: RAG + Planner (Unverified)",
    "rag_planner_verifier": "Config C: RAG + Planner + Verifier",
    "full_system": "Config D: Full System (with Evaluator)",
}

CONFIG_ORDER = ["rag_only", "rag_planner", "rag_planner_verifier", "full_system"]


def generate_report():
    summaries = {}
    for cfg in CONFIG_ORDER:
        summary_file = ABLATION_DIR / cfg / "summary.json"
        if summary_file.exists():
            with open(summary_file, "r", encoding="utf-8") as f:
                summaries[cfg] = json.load(f)

    data_validation = json.loads(DATA_VALIDATION_PATH.read_text(encoding="utf-8")) if DATA_VALIDATION_PATH.exists() else None
    repair_audit = json.loads(REPAIR_AUDIT_PATH.read_text(encoding="utf-8")) if REPAIR_AUDIT_PATH.exists() else None
    validation_report = json.loads(VALIDATION_REPORT_PATH.read_text(encoding="utf-8")) if VALIDATION_REPORT_PATH.exists() else None

    report_lines = [
        "# Phase 10: Scientific Ablation Study & Comparison Report",
        "",
        f"**Generated:** {datetime.now().astimezone().isoformat()}",
        "**Dataset:** Frozen 100-Query Benchmark (`tests/evaluation/benchmark_dataset_100.json`)  ",
        "**Database:** Brazilian E-Commerce Dataset (`data/analytics.db`)  ",
        "",
        "---",
        "",
        "## 1. Executive Summary & Component Breakdown",
        "",
        "This 4-way ablation isolates the scientific contributions of each architectural tier in the autonomous data analyst pipeline:",
        "",
        "| Configuration | Equivalent Match | Exact Match | SQL Execution Success | Table Accuracy | Mean Latency |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]

    for cfg in CONFIG_ORDER:
        if cfg in summaries:
            s = summaries[cfg]
            lbl = CONFIG_LABELS.get(cfg, cfg)
            equiv = s.get("equivalent_match_rate", 0) * 100
            exact = s.get("exact_match_rate", 0) * 100
            sql_ok = s.get("sql_execution_success_rate", 0) * 100
            tbl_acc = s.get("average_table_accuracy", 0) * 100
            lat = s.get("average_latency_seconds", 0)
            report_lines.append(f"| **{lbl}** | **{equiv:.1f}%** | {exact:.1f}% | {sql_ok:.1f}% | {tbl_acc:.1f}% | {lat:.2f}s |")

    # Component impact analysis
    a_equiv = summaries.get("rag_only", {}).get("equivalent_match_rate", 0) * 100
    b_equiv = summaries.get("rag_planner", {}).get("equivalent_match_rate", 0) * 100
    c_equiv = summaries.get("rag_planner_verifier", {}).get("equivalent_match_rate", 0) * 100
    d_equiv = summaries.get("full_system", {}).get("equivalent_match_rate", 0) * 100

    a_sql = summaries.get("rag_only", {}).get("sql_execution_success_rate", 0) * 100
    b_sql = summaries.get("rag_planner", {}).get("sql_execution_success_rate", 0) * 100
    c_sql = summaries.get("rag_planner_verifier", {}).get("sql_execution_success_rate", 0) * 100
    b_exact = summaries.get("rag_planner", {}).get("exact_match_rate", 0) * 100
    c_exact = summaries.get("rag_planner_verifier", {}).get("exact_match_rate", 0) * 100

    b_results = {r.get("query_id"): r for r in summaries.get("rag_planner", {}).get("results", [])}
    c_results = {r.get("query_id"): r for r in summaries.get("rag_planner_verifier", {}).get("results", [])}
    paired_ids = sorted(b_results.keys() & c_results.keys())
    paired_test = mcnemar_test(
        [bool(b_results[q].get("equivalent_match")) for q in paired_ids],
        [bool(c_results[q].get("equivalent_match")) for q in paired_ids],
    ) if paired_ids else None
    verifier_odds_ratio = (
        paired_test.details.get("c_only_b_correct", 0) / paired_test.details.get("b_only_a_correct", 1)
        if paired_test and paired_test.details.get("b_only_a_correct", 0) else None
    )

    report_lines.extend([
        "",
        "---",
        "",
        "## 2. Scientific Impact Analysis",
        "",
        "### A. The Planner Dilemma without Verification (Config B vs Config A)",
        f"- **Planner Equiv Delta:** `{b_equiv - a_equiv:+.1f} pp` ({a_equiv:.1f}% → {b_equiv:.1f}%)",
        f"- **SQL Execution Delta:** `{(b_sql - a_sql):+.1f} pp` ({a_sql:.1f}% → {b_sql:.1f}%)",
        "- **Observation:** The unverified planner configuration has lower execution success and result equivalence than the RAG-only configuration in this 100-query run.",
        "",
        "### B. The Power of the SQL Semantic Verifier (Config C vs Config B)",
        f"- **Verifier Equiv Gain:** `{c_equiv - b_equiv:+.1f} pp` ({b_equiv:.1f}% → {c_equiv:.1f}%)",
        f"- **SQL Execution Gain:** `{c_sql - b_sql:+.1f} pp` ({b_sql:.1f}% → {c_sql:.1f}%)",
        f"- **Exact Match Change:** `{c_exact - b_exact:+.1f} pp` ({b_exact:.1f}% → {c_exact:.1f}%)",
        f"- **Relative Equivalence Change:** `{((c_equiv - b_equiv) / b_equiv * 100) if b_equiv else 0:+.1f}%`",
        "- **Observation:** This comparison measures the verifier plus its configured repairs; it does not isolate AST verification from repair.",
        f"- **Paired McNemar Test (Config C vs B):** N={len(paired_ids)}, p={paired_test.p_value:.4g}, discordant={paired_test.details.get('discordant_total', 'n/a')}, odds ratio={verifier_odds_ratio:.2f}" if paired_test and verifier_odds_ratio is not None else "- **Paired McNemar Test:** unavailable (no shared query IDs or no Config C wins).",
        "",
        "### C. Evaluator Overhead in Benchmark Mode (Config D vs Config C)",
        f"- **Evaluator Impact:** `{d_equiv - c_equiv:+.1f} pp` ({c_equiv:.1f}% → {d_equiv:.1f}%)",
        "- **Observation:** The full configuration with evaluator has lower equivalence and execution success than Config C in the stored run; these results do not establish the cause of the drop.",
        "",
        "---",
        "",
        "## 3. Category & Domain Performance (Config C)",
        "",
        "| Category | Queries | Equivalent Matches | Equiv Match Rate | SQL Execution Success |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ])

    # Category breakdown for Config C
    if "rag_planner_verifier" in summaries:
        c_results = summaries["rag_planner_verifier"].get("results", [])
        by_cat = {}
        for r in c_results:
            cat = r.get("category", "Other")
            if cat not in by_cat:
                by_cat[cat] = {"total": 0, "equiv": 0, "sql_ok": 0}
            by_cat[cat]["total"] += 1
            if r.get("equivalent_match"):
                by_cat[cat]["equiv"] += 1
            if r.get("sql_execution_success"):
                by_cat[cat]["sql_ok"] += 1

        for cat, data in sorted(by_cat.items()):
            tot = data["total"]
            eq = data["equiv"]
            sql_ok = data["sql_ok"]
            eq_rate = (eq / tot * 100) if tot else 0
            sql_rate = (sql_ok / tot * 100) if tot else 0
            report_lines.append(f"| {cat} | {tot} | {eq} | **{eq_rate:.1f}%** | {sql_rate:.1f}% |")

    report_lines.extend([
        "",
        "---",
        "",
        "## 4. Preserved Repair Findings",
        "",
        "| Repair measure | Count |",
        "|---|---:|",
        f"| Repair-triggered query cases | {repair_audit.get('total_repair_triggered', 'unavailable') if repair_audit else 'unavailable'} |",
        f"| Post-repair syntactically valid | {repair_audit.get('post_repair_syntax_valid', 'unavailable') if repair_audit else 'unavailable'} |",
        f"| Semantic recoveries | {repair_audit.get('semantic_transitions', {}).get('truly_recovered_count', 'unavailable') if repair_audit else 'unavailable'} |",
        f"| Semantic regressions | {repair_audit.get('semantic_transitions', {}).get('harmed_false_positive_count', 'unavailable') if repair_audit else 'unavailable'} |",
        "",
        "## 5. Dataset and scope",
        "",
        f"The current integrity artifact reports {data_validation.get('sql_executable_count', 'unavailable')}/{data_validation.get('total_queries', 'unavailable')} executable ground-truth statements, {data_validation.get('ground_truth_mismatch_count', 'unavailable')} result-row-count mismatches, and {data_validation.get('error_count', 'unavailable')} structural errors." if data_validation else "Dataset integrity artifact unavailable; run `python tests/evaluation/validate_500_dataset.py`.",
        "",
        "The stored schema robustness outcomes are a deterministic simulation, not fresh inference under altered schema contexts. No calibrated abstention result is available. The 500-query run, ablation, and repair audit are separate historical experiments; do not interpret the four-way ablation as an isolated estimate of AST verification alone.",
        "",
        "Historical measured results and new offline analyses use frozen stored outputs. Future schema perturbation and selective-prediction interfaces are implemented but not freshly evaluated; per-query confidence, token, and cost data are absent.",
        "",
        '"The full 500-query benchmark was not rerun during this update because the existing benchmark is computationally expensive; this release performs offline analysis and infrastructure improvements around the frozen benchmark."',
    ])

    report_content = "\n".join(report_lines)
    REPORT_PATH.write_text(report_content, encoding="utf-8")
    COMPARISON_REPORT_PATH.write_text(report_content, encoding="utf-8")
    if validation_report:
        write_readme_results(summaries, repair_audit, validation_report, paired_test, verifier_odds_ratio)
    print(f"Report successfully written to {REPORT_PATH} and {COMPARISON_REPORT_PATH}")


def write_readme_results(summaries, repair_audit, validation_report, paired_test, verifier_odds_ratio):
    start = "<!-- generated-results:start -->"
    end = "<!-- generated-results:end -->"
    readme = README_PATH.read_text(encoding="utf-8")
    start_at, end_at = readme.index(start), readme.index(end)
    head = validation_report["headline_metrics"]
    latency = head["latency_profile"]
    ablation_rows = []
    for cfg in CONFIG_ORDER:
        if cfg not in summaries:
            continue
        row = summaries[cfg]
        ablation_rows.append(
            f"| {CONFIG_LABELS[cfg]} | {row['equivalent_match_rate']:.1%} | {row['exact_match_rate']:.1%} | "
            f"{row['sql_execution_success_rate']:.1%} | {row['average_latency_seconds']:.2f}s |"
        )

    transitions = repair_audit["semantic_transitions"] if repair_audit else {}
    repair_text = "unavailable"
    if repair_audit:
        repair_text = (
            f"{repair_audit['total_repair_triggered']} repair-triggered queries: "
            f"{repair_audit['post_repair_syntax_valid']}/{repair_audit['total_repair_triggered']} syntactically valid after repair, "
            f"{transitions['truly_recovered_count']} semantic recoveries, "
            f"{transitions['harmed_false_positive_count']} semantic regressions."
        )

    robustness_rows = []
    for metric in validation_report["ood_robustness"]["degradation_metrics"].values():
        robustness_rows.append(
            f"| {metric['perturbation_type']} | {metric['sample_size']} | {metric['retention_rate']:.1%} |"
        )

    generated = "\n".join([
        start,
        "## 📊 Audited Empirical Results",
        "",
        f"Historical 500-query run (run date: {validation_report['timestamp_utc'][:10]}; summary regenerated from stored per-query results):",
        "",
        "| Metric | Result |",
        "|---|---:|",
        f"| Result equivalence | {head['equivalent_matches']}/{head['total_queries']} ({head['equivalent_ci_wilson_95']['formatted']}) |",
        f"| Exact match | {head['exact_matches']}/{head['total_queries']} ({head['exact_rate']:.1%}) |",
        f"| SQL execution success | {head['sql_execution_successes']}/{head['total_queries']} ({head['sql_success_ci_wilson_95']['formatted']}) |",
        f"| Table exact match | {head['table_exact_matches']}/{head['total_queries']} ({head['table_exact_accuracy']:.1%}) |",
        f"| Mean latency | {latency['mean']:.2f}s (p95 {latency['p95']:.2f}s) |",
        "",
        "### Matched 100-query ablation",
        "",
        "| Configuration | Equivalence | Exact | SQL execution | Mean latency |",
        "|---|---:|---:|---:|---:|",
        *ablation_rows,
        "",
        f"Config C (RAG + Planner + Verifier/Repair) vs Config B improves equivalence by {(summaries['rag_planner_verifier']['equivalent_match_rate'] - summaries['rag_planner']['equivalent_match_rate']) * 100:+.1f} percentage points "
        f"({((summaries['rag_planner_verifier']['equivalent_match_rate'] / summaries['rag_planner']['equivalent_match_rate']) - 1) * 100:+.1f}% relative); "
        f"paired McNemar p={paired_test.p_value:.4g}, verifier-vs-planner odds ratio={verifier_odds_ratio:.2f}. This ablation combines verification and repair.",
        "",
        f"**Repair trade-off:** {repair_text}",
        "",
        "### Synthetic query-text robustness simulation (not fresh LLM inference)",
        "",
        "| Perturbation | N | Equivalence retention |",
        "|---|---:|---:|",
        *robustness_rows,
        "",
        "The evaluator-enabled Config D scores below Config C (see the generated [ablation report](results/phase10/ablation/ablation_report.md)). Schema perturbation and selective prediction are implemented but not freshly evaluated; historical token and cost estimates are unavailable.",
        "",
        '"The full 500-query benchmark was not rerun during this update because the existing benchmark is computationally expensive; this release performs offline analysis and infrastructure improvements around the frozen benchmark."',
        end,
    ])
    README_PATH.write_text(readme[:start_at] + generated + readme[end_at + len(end):], encoding="utf-8")


if __name__ == "__main__":
    generate_report()
