"""Small offline/future-run evaluation helpers; no model or provider calls."""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

BASELINE_LADDER = (
    "generation_only", "retrieval", "planning", "validation", "ast_verification", "repair", "full_system"
)


def perturb_schema(schema: dict[str, list[str]], seed: int = 42) -> list[dict[str, Any]]:
    """Return deterministic schema variants; these are contexts, not measured SQL outcomes."""
    rng = random.Random(seed)
    original = {table: list(columns) for table, columns in schema.items()}
    variants = [{"kind": "control", "schema": original}]
    shuffled = list(original.items())
    rng.shuffle(shuffled)
    variants.append({"kind": "ordering", "schema": dict(shuffled)})
    column_shuffled = {table: rng.sample(columns, len(columns)) for table, columns in original.items()}
    variants.append({"kind": "column_ordering", "schema": column_shuffled})
    aliases = {table: list(columns) for table, columns in original.items()}
    variants.append({"kind": "aliases", "schema": {f"{t} AS {t[:1]}_{i}": c for i, (t, c) in enumerate(aliases.items())}})
    variants.append({"kind": "noisy_descriptions", "schema": original,
                     "descriptions": {table: f"{table}: unrelated operational metadata and optional fields; {', '.join(cols)}" for table, cols in original.items()}})
    noisy = {table: columns + [f"irrelevant_{i}" for i in range(2)] for table, columns in original.items()}
    noisy["distractor_table"] = ["distractor_id", "unrelated_value"]
    variants.append({"kind": "irrelevant_elements", "schema": noisy})
    return variants


def evaluate_selective_predictions(records: list[dict[str, Any]], score_key: str, threshold: float) -> dict[str, Any]:
    """Compute coverage/risk from supplied scores; missing scores are not silently ranked."""
    scored = [r for r in records if isinstance(r.get(score_key), (int, float))]
    accepted = [r for r in scored if r[score_key] >= threshold]
    correct = sum(bool(r.get("equivalent_match")) for r in accepted)
    return {
        "score_key": score_key, "threshold": threshold, "total": len(records), "scored": len(scored),
        "accepted": len(accepted), "coverage": len(accepted) / len(records) if records else None,
        "abstention_rate": (len(records) - len(accepted)) / len(records) if records else None,
        "accepted_correctness": correct / len(accepted) if accepted else None,
        "selective_risk": (len(accepted) - correct) / len(accepted) if accepted else None,
    }


@dataclass
class ExperimentRecord:
    experiment_id: str
    config: dict[str, Any]
    dataset_sha256: str | None = None
    model: str | None = None
    status: str = "planned"
    result_schema_version: int = 1
    metrics: dict[str, Any] = field(default_factory=dict)
    instrumentation: dict[str, Any] = field(default_factory=lambda: {
        "model_calls": None, "retrieval_calls": None, "repair_iterations": None,
        "latency_seconds": None, "input_tokens": None, "output_tokens": None,
        "estimated_cost_usd": None,
    })

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def run_schema_perturbations(
    schema: dict[str, list[str]], evaluator: Callable[[dict[str, Any]], dict[str, Any]], seed: int = 42
) -> dict[str, Any]:
    """Future runner interface; evaluator is supplied by caller, never invoked by offline reporting."""
    records = [{**variant, "result": evaluator(variant)} for variant in perturb_schema(schema, seed)]
    return {"schema_version": 1, "seed": seed, "status": "evaluated", "results": records}
