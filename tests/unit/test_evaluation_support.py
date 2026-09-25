from agent_platform.experiments.evaluation_support import (
    BASELINE_LADDER, ExperimentRecord, evaluate_selective_predictions,
    perturb_schema, run_schema_perturbations,
)


def test_schema_perturbations_are_reproducible_and_cover_requested_dimensions():
    schema = {"orders": ["order_id", "customer_id"], "items": ["order_id", "price"]}
    first = perturb_schema(schema, seed=7)
    assert first == perturb_schema(schema, seed=7)
    assert {v["kind"] for v in first} == {"control", "ordering", "column_ordering", "aliases", "noisy_descriptions", "irrelevant_elements"}
    assert "distractor_table" in first[-1]["schema"]
    assert "irrelevant_0" in first[-1]["schema"]["orders"]
    assert "descriptions" in first[4]


def test_selective_metrics_require_scores_and_are_not_fabricated():
    result = evaluate_selective_predictions([
        {"score": .9, "equivalent_match": True},
        {"score": .2, "equivalent_match": False},
        {"equivalent_match": False},
    ], "score", .5)
    assert result["accepted"] == 1
    assert result["scored"] == 2
    assert result["coverage"] == 1 / 3
    assert result["selective_risk"] == 0


def test_experiment_record_has_optional_cost_and_call_instrumentation():
    record = ExperimentRecord("smoke", {"baseline": BASELINE_LADDER[0]})
    assert record.to_dict()["instrumentation"]["input_tokens"] is None
    assert record.to_dict()["status"] == "planned"


def test_schema_runner_calls_only_the_provided_evaluator():
    seen = []
    result = run_schema_perturbations({"orders": ["id"]}, lambda case: seen.append(case["kind"]) or {"ok": True})
    assert seen == ["control", "ordering", "column_ordering", "aliases", "noisy_descriptions", "irrelevant_elements"]
    assert result["status"] == "evaluated"
