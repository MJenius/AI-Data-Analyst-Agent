# Phase 10: Scientific Ablation Study & Comparison Report

**Generated:** 2026-09-25T16:51:26.182104+05:30
**Dataset:** Frozen 100-Query Benchmark (`tests/evaluation/benchmark_dataset_100.json`)  
**Database:** Brazilian E-Commerce Dataset (`data/analytics.db`)  

---

## 1. Executive Summary & Component Breakdown

This 4-way ablation isolates the scientific contributions of each architectural tier in the autonomous data analyst pipeline:

| Configuration | Equivalent Match | Exact Match | SQL Execution Success | Table Accuracy | Mean Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Config A: RAG Only (Fallback Baseline)** | **19.0%** | 7.0% | 99.0% | 93.0% | 152.97s |
| **Config B: RAG + Planner (Unverified)** | **15.0%** | 7.0% | 34.0% | 32.3% | 85.81s |
| **Config C: RAG + Planner + Verifier** | **26.0%** | 13.0% | 65.0% | 60.8% | 209.38s |
| **Config D: Full System (with Evaluator)** | **14.0%** | 10.0% | 45.0% | 42.3% | 232.63s |

---

## 2. Scientific Impact Analysis

### A. The Planner Dilemma without Verification (Config B vs Config A)
- **Planner Equiv Delta:** `-4.0 pp` (19.0% → 15.0%)
- **SQL Execution Delta:** `-65.0 pp` (99.0% → 34.0%)
- **Observation:** The unverified planner configuration has lower execution success and result equivalence than the RAG-only configuration in this 100-query run.

### B. The Power of the SQL Semantic Verifier (Config C vs Config B)
- **Verifier Equiv Gain:** `+11.0 pp` (15.0% → 26.0%)
- **SQL Execution Gain:** `+31.0 pp` (34.0% → 65.0%)
- **Exact Match Change:** `+6.0 pp` (7.0% → 13.0%)
- **Relative Equivalence Change:** `+73.3%`
- **Observation:** This comparison measures the verifier plus its configured repairs; it does not isolate AST verification from repair.
- **Paired McNemar Test (Config C vs B):** N=100, p=0.01921, discordant=19, odds ratio=3.75

### C. Evaluator Overhead in Benchmark Mode (Config D vs Config C)
- **Evaluator Impact:** `-12.0 pp` (26.0% → 14.0%)
- **Observation:** The full configuration with evaluator has lower equivalence and execution success than Config C in the stored run; these results do not establish the cause of the drop.

---

## 3. Category & Domain Performance (Config C)

| Category | Queries | Equivalent Matches | Equiv Match Rate | SQL Execution Success |
| :--- | :---: | :---: | :---: | :---: |
| Customers | 15 | 3 | **20.0%** | 93.3% |
| Logistics & Delivery | 10 | 0 | **0.0%** | 30.0% |
| Orders & Transactions | 15 | 4 | **26.7%** | 73.3% |
| Payments | 10 | 2 | **20.0%** | 60.0% |
| Products & Categories | 15 | 4 | **26.7%** | 86.7% |
| Revenue & Sales | 15 | 5 | **33.3%** | 33.3% |
| Reviews & Satisfaction | 10 | 4 | **40.0%** | 70.0% |
| Sellers | 10 | 4 | **40.0%** | 60.0% |

---

## 4. Preserved Repair Findings

| Repair measure | Count |
|---|---:|
| Repair-triggered query cases | 101 |
| Post-repair syntactically valid | 97 |
| Semantic recoveries | 4 |
| Semantic regressions | 22 |

## 5. Dataset and scope

The current integrity artifact reports 500/500 executable ground-truth statements, 0 result-row-count mismatches, and 0 structural errors.

The stored schema robustness outcomes are a deterministic simulation, not fresh inference under altered schema contexts. No calibrated abstention result is available. The 500-query run, ablation, and repair audit are separate historical experiments; do not interpret the four-way ablation as an isolated estimate of AST verification alone.

Historical measured results and new offline analyses use frozen stored outputs. Future schema perturbation and selective-prediction interfaces are implemented but not freshly evaluated; per-query confidence, token, and cost data are absent.

"The full 500-query benchmark was not rerun during this update because the existing benchmark is computationally expensive; this release performs offline analysis and infrastructure improvements around the frozen benchmark."