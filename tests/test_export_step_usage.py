import json
import subprocess
import sys
from pathlib import Path

from llm_cost_profiler import CostProfiler
from llm_cost_profiler.langgraph_integration import profile_node

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "export_step_usage.py"


def test_export_keeps_each_model_call_and_omits_node_timing(tmp_path):
    path = tmp_path / "agent.jsonl"
    prof = CostProfiler(path)

    @profile_node("generate", profiler=prof)
    def generate():
        prof.record_call("gpt-4.1", 10, 2, 0.1, tags={"account": "private"})
        prof.record_call("gpt-4.1", 20, 3, 0.2)

    generate()
    prof.record_call("gpt-4.1", 90, 5, 0.3, step="review")
    output = subprocess.check_output([sys.executable, EXAMPLE, path, "generate"])
    assert json.loads(output) == {
        "requests": [
            {"model": "gpt-4.1", "input": 10, "output": 2},
            {"model": "gpt-4.1", "input": 20, "output": 3},
        ]
    }


def test_export_rejects_step_with_only_timing_data(tmp_path):
    path = tmp_path / "agent.jsonl"
    prof = CostProfiler(path)
    prof.record_call("__node__", 0, 0, 0.1, step="retrieve")
    result = subprocess.run(
        [sys.executable, EXAMPLE, path, "retrieve"], check=False, capture_output=True
    )
    assert result.returncode != 0
    assert not result.stdout
    assert b"No model calls" in result.stderr


def test_export_does_not_emit_a_partial_sample_when_usage_is_missing(tmp_path):
    path = tmp_path / "agent.jsonl"
    prof = CostProfiler(path)
    prof.record_call("gpt-4.1", 20, 3, 0.1, step="generate")
    prof.record_call("gpt-4.1", 0, 0, 0.2, step="generate")
    result = subprocess.run(
        [sys.executable, EXAMPLE, path, "generate"], check=False, capture_output=True
    )
    assert result.returncode != 0
    assert not result.stdout
    assert b"line 2" in result.stderr
