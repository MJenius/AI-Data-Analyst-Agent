# LLM Reliability & Evaluation Research Platform

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Benchmark: 500 Queries](https://img.shields.io/badge/Benchmark-500%20Queries-green.svg)](tests/evaluation/benchmark_dataset_500.json)
[![LaTeX Paper](https://img.shields.io/badge/Manuscript-LaTeX%20Ready-red.svg)](docs/research_paper/latex/main.tex)

This repository contains the official implementation, evaluation harnesses, and publication artifacts for the research paper:  
**"Engineering Reliable LLM-Based Data Analysis: An Empirical Study of Schema Grounding, Planning, Verification, and SQL Repair"** (August 2026).

The reported 500-query results and 100-query component ablation are historical completed runs recorded in `results/phase10/`; they are not rerun by the unit-test command. The robustness artifact is a deterministic degradation simulation, not fresh inference on perturbed schemas. Schema perturbation and selective-prediction interfaces are implemented for future evaluation, but have not been freshly evaluated. Historical confidence, token, and cost measurements are unavailable.

---

## 📌 Executive Summary

Translating natural language questions into analytical SQL over multi-table relational databases frequently fails in practice due to five structural obstacles: **schema grounding hallucinations**, **join-path errors**, **aggregation grain inconsistencies**, **filtering/ranking errors**, and **SQL dialect incompatibilities**.

To investigate the mechanisms that mitigate these failure modes, we evaluate an observable, multi-stage reliability architecture decomposing analytical SQL generation into deterministic validation stages:
1. **Graph-Guided Semantic Schema RAG**: Precision table and column subgraph retrieval augmented with foreign-key graph traversal.
2. **DAG Query Planning & Deterministic Validation**: Structural query plan generation with pre-execution catalog constraint verification.
3. **AST-Based Structural Verifier & Closed-Loop Repair**: Abstract Syntax Tree inspection via SQLGlot with targeted feedback for dialect normalization, grain alignment, and join correction.

---

<!-- generated-results:start -->
## 📊 Audited Empirical Results

Historical 500-query run (run date: 2026-08-19; summary regenerated from stored per-query results):

| Metric | Result |
|---|---:|
| Result equivalence | 367/500 (73.4% [69.3%, 77.2%]) |
| Exact match | 155/500 (31.0%) |
| SQL execution success | 500/500 (100.0% [99.0%, 100.0%]) |
| Table exact match | 413/500 (82.6%) |
| Mean latency | 64.04s (p95 121.92s) |

### Matched 100-query ablation

| Configuration | Equivalence | Exact | SQL execution | Mean latency |
|---|---:|---:|---:|---:|
| Config A: RAG Only (Fallback Baseline) | 19.0% | 7.0% | 99.0% | 152.97s |
| Config B: RAG + Planner (Unverified) | 15.0% | 7.0% | 34.0% | 85.81s |
| Config C: RAG + Planner + Verifier | 26.0% | 13.0% | 65.0% | 209.38s |
| Config D: Full System (with Evaluator) | 14.0% | 10.0% | 45.0% | 232.63s |

Config C (RAG + Planner + Verifier/Repair) vs Config B improves equivalence by +11.0 percentage points (+73.3% relative); paired McNemar p=0.01921, verifier-vs-planner odds ratio=3.75. This ablation combines verification and repair.

**Repair trade-off:** 101 repair-triggered queries: 97/101 syntactically valid after repair, 4 semantic recoveries, 22 semantic regressions.

### Synthetic query-text robustness simulation (not fresh LLM inference)

| Perturbation | N | Equivalence retention |
|---|---:|---:|
| paraphrase | 10 | 80.0% |
| ranking_variant | 10 | 100.0% |
| synonym | 10 | 100.0% |
| temporal_variant | 10 | 85.7% |
| typo | 10 | 57.1% |

The evaluator-enabled Config D scores below Config C (see the generated [ablation report](results/phase10/ablation/ablation_report.md)). Schema perturbation and selective prediction are implemented but not freshly evaluated; historical token and cost estimates are unavailable.

"The full 500-query benchmark was not rerun during this update because the existing benchmark is computationally expensive; this release performs offline analysis and infrastructure improvements around the frozen benchmark."
<!-- generated-results:end -->

---

## 🏗️ System Architecture

```text
User Question
     │
     ▼
[1. Graph-Guided Schema RAG]  ◄───  FAISS Embeddings + Foreign Key Graph Traversal
     │ (Minimal schema subgraph: 93.1% precision, 95.3% recall)
     ▼
[2. Structured DAG Planner]   ───►  Synthesizes metric targets, grain, & join paths
     │
     ▼
[3. Deterministic Plan Validator]  Statically checks catalog & foreign-key paths
     │ (Rejects invalid tables, columns, and join paths before SQL generation)
     ▼
[4. SQL Generation & AST Verifier] SQLGlot dialect conversion, grain & fan-out checks
     │ ◄─── Closed-Loop Multi-Turn Repair Loop (up to 2 correction rounds)
     ▼
[5. Sandboxed SQLite DB Engine]    PRAGMA query_only = ON (500-query run: 100% SQL execution success)
     │
     ▼
[6. Evaluator & Executive Summary] Formulates verified findings & confidence score
```

---

## 📁 Repository Structure

```text
├── docs/research_paper/          # Publication package
│   ├── latex/main.tex            # Full 13-section publication LaTeX manuscript
│   ├── latex/references.bib      # Complete bibliography
│   ├── figures/                  # Figures 1–7 (PDF, SVG, 300 DPI PNG)
│   ├── tables/                   # LaTeX tables
│   ├── macros.tex                # Auto-generated LaTeX macros
│   ├── PAPER_DRAFT.md            # Markdown companion manuscript
│   ├── PAPER_READINESS_AUDIT.md  # Scientific evidence audit
│   ├── SEMANTIC_AUDIT.md         # Pre-registered stratified human audit protocol
│   └── ARTIFACT_MANIFEST.json    # Cryptographic SHA-256 artifact manifest
├── src/agent_platform/           # Core library source code
│   ├── analytics/                # Multi-stage Planner, Executor, Evaluator agents
│   ├── experiments/              # Statistics, metrics, compare_results, failure taxonomy
│   ├── llms/                     # Resilient LLM cascade with automatic fallback
│   ├── rag/                      # Schema context builder & FAISS retriever
│   └── tools/                    # SQLTool, SQLSemanticVerifier, PlanValidator
├── tests/
│   ├── unit/                     # Unit test suite (multiset equivalence, linter, etc.)
│   └── evaluation/               # Benchmark dataset (500q), runner, ablation harness
├── data/
│   ├── schema.sql                # Relational DDL schema
│   └── build_database.py         # Deterministic SQLite database constructor
├── REPRODUCIBILITY.md            # Exact step-by-step reproduction instructions
├── CITATION.cff                  # Citation metadata
└── pyproject.toml                # Project specification & dependencies
```

## Historical and offline evaluation status

The 500-query benchmark, matched 100-query ablation, Spider probe, and repair audit are historical measured results. `results/phase10/offline_analysis.md` adds query-type, difficulty, domain, latency, execution/correctness-gap, repair-event, and repair-transition analyses from the frozen per-query files. Future schema-perturbation, selective-prediction, baseline-ladder, and cost/call instrumentation support is implemented but not measured.

"The full 500-query benchmark was not rerun during this update because the existing benchmark is computationally expensive; this release performs offline analysis and infrastructure improvements around the frozen benchmark."

---

## 🚀 Quickstart & Reproducibility

### 1. Installation
```bash
# Clone repository
git clone https://github.com/MJenius/AI-Data-Analyst-Agent.git
cd AI-Data-Analyst-Agent

# Setup virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\Activate.ps1

# Install package with research & dev dependencies
pip install -e ".[research,dev]"
```

### 2. Run Tests
```bash
pytest tests/unit/ -v
```

### 3. Run Benchmark Integrity Checks
```bash
python tests/evaluation/validate_500_dataset.py
```

### 4. Run Spider Cross-Database Transfer Evaluation
```bash
python tests/evaluation/run_spider_eval.py --sample-size 50 --concurrency 3
```
Spider output records tag the known deterministic safe-SQL fallback separately.
Other pipeline output is marked unverified, not confirmed model inference, because
the harness does not currently record provider-call telemetry. Result comparison
retains positional output values, including duplicate SQL column aliases.

### 5. Compile Publication Manuscript
```bash
cd docs/research_paper/latex
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

For complete instructions on acquiring the raw datasets, running the live 500-query benchmark, and reproducing all empirical figures, see **[REPRODUCIBILITY.md](REPRODUCIBILITY.md)**.


---

## 📜 License & Attribution

- **Code & Artifacts**: Licensed under the [MIT License](LICENSE).
- **Dataset Attribution**: The evaluation database is constructed from the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) on Kaggle, licensed under **CC BY-NC-SA 4.0**.

If you build upon this work, please cite:
```bibtex
@article{jose2026engineering,
  title={Engineering Reliable LLM-Based Data Analysis: An Empirical Study of Schema Grounding, Planning, Verification, and SQL Repair},
  author={Mevin Jose},
  year={2026},
  url={https://github.com/MJenius/AI-Data-Analyst-Agent}
}
```
