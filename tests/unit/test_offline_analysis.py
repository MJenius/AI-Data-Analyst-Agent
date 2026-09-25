import importlib.util
from pathlib import Path


MODULE = Path(__file__).resolve().parents[1] / "evaluation" / "generate_offline_analysis.py"
SPEC = importlib.util.spec_from_file_location("offline_analysis", MODULE)
offline = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(offline)


def test_offline_analysis_breaks_down_groups_and_keeps_missing_signals_unknown():
    summary = {"results": [
        {"query_id": "q1", "category": "sales", "difficulty": "easy", "sql_execution_success": True,
         "equivalent_match": True, "latency_seconds": 1.0, "repair_events": []},
        {"query_id": "q2", "category": "sales", "difficulty": "hard", "sql_execution_success": True,
         "equivalent_match": False, "latency_seconds": 3.0, "repair_events": [{"applied": True}]},
    ]}
    dataset = [{"id": "q1", "query_type": "aggregation"}, {"id": "q2", "query_type": "ranking"}]
    repair = {"total_repair_triggered": 1, "total_repair_applied": 1,
              "pre_repair_syntax_valid": 1, "post_repair_syntax_valid": 1,
              "semantic_transitions": {"truly_recovered_count": 0, "maintained_correct_count": 0,
                                        "harmed_false_positive_count": 0, "remained_incorrect_count": 1}}
    result = offline.analyze(summary, dataset, repair)
    assert result["by_domain"]["sales"]["n"] == 2
    assert result["by_query_type"]["aggregation"]["equivalent"] == 1
    assert result["execution_correctness_gap"]["execution_success_but_not_equivalent"] == 1
    assert result["confidence"]["available"] is False
    assert result["repair"]["net_semantic_effect"] == 0
