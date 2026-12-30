"""Tests for Spider provenance labels; no model client or inference is used."""

import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evaluation"))

from agent_platform.analytics.agents import AnalyticsExecutorAgent, SAFE_FALLBACK_SQL
from agent_platform.experiments.compare_results import compare_results
from run_spider_eval import (
    classify_generation_source,
    count_generation_sources,
    execute_sql_in_db,
)


def test_agent_safe_fallback_and_harness_classifier_stay_aligned():
    executor = AnalyticsExecutorAgent(None, None, MagicMock())

    fallback = executor._fallback_sql("show schema", "inspect schema", None)

    assert fallback == SAFE_FALLBACK_SQL
    assert classify_generation_source(fallback) == "safe_deterministic_fallback"


def test_known_safe_fallback_is_identified_across_whitespace_variants():
    sql = " SELECT  name,\n type FROM sqlite_master WHERE type='table' ORDER BY name; "

    assert classify_generation_source(sql) == "safe_deterministic_fallback"


def test_other_pipeline_sql_is_not_claimed_as_model_inference():
    assert classify_generation_source("SELECT COUNT(*) FROM teacher") == (
        "agent_pipeline_output_unverified"
    )


def test_missing_sql_is_marked_separately():
    assert classify_generation_source(None) == "no_sql"
    assert classify_generation_source("  ") == "no_sql"


def test_legacy_checkpoint_rows_get_conservative_source_labels():
    counts = count_generation_sources(
        [
            {"generated_sql": SAFE_FALLBACK_SQL},
            {"generated_sql": "SELECT COUNT(*) FROM teacher"},
            {"generated_sql": None},
        ]
    )

    assert counts == {
        "safe_deterministic_fallback": 1,
        "agent_pipeline_output_unverified": 1,
        "no_sql": 1,
    }


def test_spider_comparison_preserves_duplicate_output_columns():
    database = ":memory:"

    generated = execute_sql_in_db("SELECT 2 AS value, 1 AS value", database)
    gold = execute_sql_in_db("SELECT 1 AS value", database)

    assert generated["rows"] == [(2, 1)]
    assert gold["rows"] == [(1,)]
    assert not compare_results(generated["rows"], gold["rows"])["equivalent_match"]
