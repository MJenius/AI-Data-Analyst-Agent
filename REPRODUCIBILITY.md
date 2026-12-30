# Reproducibility Guide

This guide provides exact, deterministic instructions to reproduce all empirical evaluations, statistical analyses, figures, tables, and the manuscript package from a clean checkout.

---

## 1. Environment Setup

### System Requirements
- Python 3.11 or higher
- SQLite 3.35+
- (Optional for PDF generation) TeX Live / pdflatex

### Installation
```bash
# Clone the repository
git clone https://github.com/MJenius/AI-Data-Analyst-Agent.git
cd AI-Data-Analyst-Agent

# Create and activate virtual environment
python -m venv .venv
# On Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# On macOS/Linux:
source .venv/bin/activate

# Install package with research & evaluation dependencies
pip install -e ".[research,dev]"
```

---

## 2. Dataset Acquisition & Database Construction

The evaluation relies on the Brazilian E-Commerce Public Dataset by Olist (available on Kaggle under CC BY-NC-SA 4.0).

### Method A: Build from Source CSVs
1. Download the 9 CSV files from Kaggle:
   `https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce`
2. Place the unzipped CSV files into `data/olist/`.
3. Run the deterministic SQLite build script:
   ```bash
   python data/build_database.py
   ```
4. Build separately from the frozen benchmark database and verify the fresh-build checksum:
   ```bash
   python data/build_database.py --output data/analytics.rebuilt.db
   ```
   - Fresh-build SHA-256 (verified 2026-09-25): `6c7c3f35b57c91270065adb8e8dd2195dd79c5ce5511c69ff9ea29d1ea7d41c5`
   - Frozen Phase 10 benchmark database SHA-256: `8550c4cc6d670aa0441bc898e47a57a40001858fc3f13dc5cb16fb90ca11c130`
   - The rebuilt database is reproducible but differs from the frozen database; reproduce historical benchmark scores with the frozen database recorded in the experiment manifest.

---

## 3. Running Unit and Regression Tests

Run the full automated test suite:
```bash
pytest tests/ -v
```
All unit tests, including result-equivalence multiset checks, schema grounding tests, and error taxonomy classifications should pass with zero failures.

---

## 4. Benchmark Validation & Integrity Checks

Validate benchmark dataset consistency, foreign-key relationships, and SQL syntax:
```bash
python tests/evaluation/validate_500_dataset.py
```
- Expected benchmark path: `tests/evaluation/benchmark_dataset_500.json`
- Expected SHA-256: `0c9807d5867ff9cb6a9252437dab31660b62b2e6c9d09c5e54b1dfc7edc43e04`

- The historical benchmark hash above reflects the original Windows artifact. The current repository manifest canonicalizes UTF-8 text line endings to LF and hashes binary artifacts exactly, so Windows/Unix checkouts agree without accepting content changes.
- Verify the repository snapshot: `python tests/evaluation/verify_manifest.py`. To intentionally refresh it after reviewed changes, run `python tests/evaluation/generate_manifest.py` and commit the updated manifest. This does **not** rerun the benchmark or revise the historical external database checksum.

---

## 5. Running Evaluations

### A. Live Benchmark Evaluation (Requires LLM API Key)
Set your API key in `.env`:
```env
GROQ_API_KEY=your_key_here
GEMINI_API_KEY=your_key_here
LLM_PROVIDER=auto
```

Run the 500-query benchmark with configurable concurrency:
```bash
python tests/evaluation/run_benchmark_phase10.py --dataset tests/evaluation/benchmark_dataset_500.json --workers 4
```

### B. 4-Way Controlled Component Ablation Study (100 Queries)
Run all 4 configurations with strictly controlled verifier toggles:
```bash
python tests/evaluation/run_ablation_study.py --configs rag_only rag_planner rag_planner_verifier full_system --workers 4
```

### C. Offline Re-Scoring (Deterministic, No API Calls Needed)
To re-score raw stored executions with the exact multiset equivalence metric:
```bash
python tests/evaluation/rescore_500_benchmark.py
```

---

## 6. Regenerating Figures, Tables, and LaTeX Macros

Regenerate all publication artifacts from the latest evaluation summary:
```bash
python src/agent_platform/experiments/paper_generator.py --run-all
```
Outputs:
- Figures 1â€“7 in `docs/research_paper/figures/` (PDF, SVG, 300 DPI PNG)
- Tables in `docs/research_paper/tables/`
- LaTeX macros in `docs/research_paper/macros.tex`

### Offline evidence report

Historical outputs are frozen. Regenerate the derived subgroup/repair report and standard stored-result reports without model calls:

```bash
python tests/evaluation/run_final_research_validation.py
python tests/evaluation/generate_offline_analysis.py
python tests/evaluation/generate_ablation_report.py
```

"The full 500-query benchmark was not rerun during this update because the existing benchmark is computationally expensive; this release performs offline analysis and infrastructure improvements around the frozen benchmark."


Recompute headline, ablation statistics, repair transitions, robustness simulation, and failure taxonomy from the stored benchmark artifacts without calling an LLM:

```bash
python tests/evaluation/run_final_research_validation.py
python src/agent_platform/experiments/paper_generator.py --run-all
```

The stored robustness report is a deterministic degradation simulation, not a fresh run on perturbed schema context. For live perturbed-query inference, first generate a suite and pass it to the live runner (API credentials required):

```bash
python tests/evaluation/run_robustness_eval.py --source-dataset tests/evaluation/benchmark_dataset_v2.json --output-dataset results/phase10/ood_robustness_dataset.json
python tests/evaluation/run_benchmark_phase10.py --dataset results/phase10/ood_robustness_dataset.json --workers 1
```

These are optional future live-inference commands for question-text robustness. Schema perturbation generation and a score-based selective-evaluation interface are implemented in `src/agent_platform/experiments/evaluation_support.py`; neither has been run against fresh model outputs. Historical results contain no confidence or retrieval score, so selective-risk values are unavailable.

---

## 7. Compiling the LaTeX Manuscript

```bash
cd docs/research_paper/latex
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```
The compiled output `main.pdf` contains the full 13-section publication manuscript.
