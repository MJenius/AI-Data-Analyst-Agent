# Offline analysis of the frozen 500-query benchmark

Generated exclusively from stored outputs. No model inference was performed.

## Historical results breakdown

| Group | Value | N | Equivalence | Execution |
|---|---|---:|---:|---:|
| Query type: aggregated_table | | 43 | 32.6% | 100.0% |
| Query type: ranked_list | | 140 | 48.6% | 100.0% |
| Query type: single_value | | 268 | 90.3% | 100.0% |
| Query type: time_series | | 49 | 87.8% | 100.0% |
| Complexity: easy | | 114 | 88.6% | 100.0% |
| Complexity: hard | | 110 | 47.3% | 100.0% |
| Complexity: medium | | 276 | 77.5% | 100.0% |
| Domain: Customers & Geography | | 65 | 80.0% | 100.0% |
| Domain: Logistics & Operations | | 60 | 56.7% | 100.0% |
| Domain: Orders & Transactions | | 65 | 90.8% | 100.0% |
| Domain: Payments & Installments | | 60 | 71.7% | 100.0% |
| Domain: Products & Categories | | 65 | 76.9% | 100.0% |
| Domain: Revenue & Sales | | 65 | 70.8% | 100.0% |
| Domain: Reviews & Satisfaction | | 60 | 46.7% | 100.0% |
| Domain: Sellers & Fulfillment | | 60 | 91.7% | 100.0% |

## Repair-triggered and non-triggered comparisons

| Cohort | Queries | Equivalent | Rate |
|---|---:|---:|---:|
| Verifier/repair event present | 101 | 58 | 57.4% |
| No repair event | 399 | 309 | 77.4% |

Repair-event count distribution (queries): 0 event(s): 399, 1 event(s): 30, 2 event(s): 40, 3 event(s): 9, 4 event(s): 22.

Stored error-category counts: none: 500.

## Repair outcomes

| Classification | Cases | Share of 101 triggered |
|---|---:|---:|
| semantic recovery | 4 | 4.0% |
| syntactic only recovery | 0 | 0.0% |
| no meaningful change | 75 | 74.3% |
| semantic regression | 22 | 21.8% |
| execution regression | 4 | 4.0% |
| failed repair | 26 | 25.7% |

Repairs affected 101/500 queries (20.2%). Semantic recovery: 4; semantic regression: 22; net semantic effect: -18. The verified cache records 101 executable pre-repair and 97 executable post-repair, implying 4 execution regressions and no syntax-only recovery. 'Failed repair' is the 26 cases that remained semantically incorrect; categories overlap across execution and semantic dimensions.

## Latency and execution/correctness gap

500 executions succeeded; 133 were not equivalent.
Latency seconds (stored per-query values): mean 64.04, median 56.47, p95 121.92, min 14.15, max 234.06.

## Availability limits

Stored query rows do not contain reference SQL/result sets, validation traces, planner output, retrieval scores, calibrated confidence, model-call counts, tokens, or provider pricing data. No selective-risk, historical cost, or confidence analysis is reported.

## Future work status

Schema perturbation, selective prediction, and instrumentation interfaces are implemented for future runs; these experiments have not been freshly evaluated. The 500-query benchmark remains frozen.

"The full 500-query benchmark was not rerun during this update because the existing benchmark is computationally expensive; this release performs offline analysis and infrastructure improvements around the frozen benchmark."
