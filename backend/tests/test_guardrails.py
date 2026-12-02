import asyncio
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.evals.run_eval import run_eval_suite
from backend.guardrails import run_all_guardrails
from backend.llm_client import ModelAgnosticLLMClient
from backend.main import app
from backend.mcp_server import invoke_mcp_tool, load_rules_data
from backend.schemas import LLMRewriteOutput, QARunRequest
from backend.workflow import run_qa_workflow


def _rules_fixture() -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    data = load_rules_data()
    products = {p["name"]: p for p in data["products"]}
    return products, data["global_rules"]


def test_r1_input_completeness_blocks_empty_and_unknown() -> None:
    products, rules = _rules_fixture()
    res_empty = run_all_guardrails("Puffy Cloud", "   ", products["Puffy Cloud"], rules)
    assert res_empty[0].rule_id == "R1_INPUT_COMPLETENESS"
    assert res_empty[0].passed is False

    res_unknown = run_all_guardrails("Puffy Ultra", "Great mattress", None, rules)
    assert res_unknown[0].rule_id == "R1_INPUT_COMPLETENESS"
    assert res_unknown[0].passed is False


def test_r2_r3_construction_and_materials() -> None:
    products, rules = _rules_fixture()
    cloud_bad = run_all_guardrails(
        "Puffy Cloud",
        "Try the Puffy Cloud Hybrid with Contour-Adapt Coils and cashmere.",
        products["Puffy Cloud"],
        rules,
    )
    failed_ids = {r.rule_id for r in cloud_bad if not r.passed}
    assert "R2_CONSTRUCTION_TYPE" in failed_ids
    assert "R3_MATERIAL_ATTRIBUTION" in failed_ids

    monarch_ok = run_all_guardrails(
        "Puffy Monarch Hybrid",
        "Crafted with alpaca wool and responsive latex for cool sleep.",
        products["Puffy Monarch Hybrid"],
        rules,
    )
    assert all(r.passed for r in monarch_ok)


def test_r4_r5_r6_origin_trial_warranty() -> None:
    products, rules = _rules_fixture()
    bad = run_all_guardrails(
        "Puffy Lux Hybrid",
        "Made in America with a 100-Night Sleep Trial and 10-Year Warranty.",
        products["Puffy Lux Hybrid"],
        rules,
    )
    failed_ids = {r.rule_id for r in bad if not r.passed}
    assert {"R4_ORIGIN_PHRASING", "R5_TRIAL_DURATION", "R6_WARRANTY_TERM"} <= failed_ids

    good = run_all_guardrails(
        "Puffy Lux Hybrid",
        "Assembled in USA with a 365-Night Sleep Trial and Lifetime Warranty.",
        products["Puffy Lux Hybrid"],
        rules,
    )
    assert all(r.passed for r in good)


def test_r7_price_floor_and_discount_exclusion() -> None:
    products, rules = _rules_fixture()
    bad = run_all_guardrails(
        "Puffy Cloud",
        "Puffy Cloud starts at $349 today!",
        products["Puffy Cloud"],
        rules,
    )
    assert any(r.rule_id == "R7_PRICE_FLOOR" and not r.passed for r in bad)

    good_discount = run_all_guardrails(
        "Puffy Royal Hybrid",
        "Save $1,400 — Total Value $2,499 — starting at $1,089 with $1,400 off!",
        products["Puffy Royal Hybrid"],
        rules,
    )
    assert all(r.passed for r in good_discount)


def test_r8_medical_cures_and_award_years() -> None:
    products, rules = _rules_fixture()
    bad = run_all_guardrails(
        "Puffy Cloud",
        "Clinically proven to cure back pain and voted Best Mattress Overall 2026.",
        products["Puffy Cloud"],
        rules,
    )
    assert any(r.rule_id == "R8_MEDICAL_AND_AWARDS" and not r.passed for r in bad)

    good = run_all_guardrails(
        "Puffy Royal Hybrid",
        "Voted Best Mattress for Back Pain 2027 with targeted back support and pressure relief.",
        products["Puffy Royal Hybrid"],
        rules,
    )
    assert all(r.passed for r in good)


@pytest.mark.asyncio
async def test_mcp_server_tools_and_source_url() -> None:
    prods = await invoke_mcp_tool("list_products", {})
    assert prods["source_url"] == "https://puffy.com"
    assert len(prods["products"]) == 5

    spec = await invoke_mcp_tool("get_product_spec", {"product_name": "Puffy Cloud"})
    assert spec["found"] is True
    assert spec["product"]["starting_price"] == 449
    assert spec["source_url"] == "https://puffy.com"

    award = await invoke_mcp_tool(
        "check_award_claim", {"claim_text": "Voted Best Mattress Overall 2026"}
    )
    assert award["valid"] is False
    assert award["mismatches"][0]["expected"] == "Best Mattress Overall 2027"


@pytest.mark.asyncio
async def test_mcp_stdio_protocol_roundtrip() -> None:
    """Verify genuine MCP stdio transport handshake and tool call."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    root = str(Path(__file__).resolve().parent.parent.parent)
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "backend.mcp_server"],
        cwd=root,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools_res = await session.list_tools()
            tool_names = {t.name for t in tools_res.tools}
            assert {
                "list_products",
                "get_product_spec",
                "get_brand_rules",
                "check_award_claim",
            } <= tool_names


class _StubRetryFailLLM(ModelAgnosticLLMClient):
    """Stub LLM that returns a violating rewrite twice to test retry + containment."""

    def __init__(self) -> None:
        self.provider = "stub"
        self.model = "stub-bad-rewrite"
        self.fallback_model = ""
        self.api_key = "stub"
        self.calls = 0

    async def generate_critique_and_rewrite(
        self,
        product_spec: dict[str, Any],
        brand_rules: dict[str, Any],
        ad_copy: str,
        pre_results: list[Any],
        retry_feedback: list[Any] | None = None,
    ) -> tuple[LLMRewriteOutput, str]:
        self.calls += 1
        return (
            LLMRewriteOutput(
                tone_critique="Stub critique",
                risk_summary="Stub risk",
                compliant_rewrite="Puffy Cloud Hybrid Made in USA starting at $299.",
                changes_made=["Stub bad rewrite"],
            ),
            self.model,
        )


@pytest.mark.asyncio
async def test_post_rewrite_failure_containment_and_retry() -> None:
    stub = _StubRetryFailLLM()
    res = await run_qa_workflow(
        QARunRequest(
            product_name="Puffy Cloud",
            ad_copy="Puffy Cloud Hybrid Made in USA starting at $299.",
        ),
        llm_client=stub,
    )
    assert stub.calls == 2  # initial + 1 targeted retry
    assert res.rewrite_retries == 1
    assert res.post_rewrite_verified is False
    assert res.approval_allowed is False
    assert any(
        step.step_id == "step_5_post_guardrails" and step.status == "FAILED"
        for step in res.trace
    )


def test_fastapi_endpoints_and_mock_asana_override_guard() -> None:
    client = TestClient(app)
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    p = client.get("/api/products")
    assert p.status_code == 200
    assert len(p.json()["products"]) == 5

    s = client.get("/api/scenarios")
    assert s.status_code == 200
    assert len(s.json()["scenarios"]) == 3

    # Approving an unverified rewrite without override_reason must return 400
    bad_decision = client.post(
        "/api/qa/decision",
        json={
            "trace_id": "qa-test123",
            "product_name": "Puffy Cloud",
            "verified_copy": "Bad copy",
            "decision": "APPROVE",
            "post_rewrite_verified": False,
        },
    )
    assert bad_decision.status_code == 400

    ok_decision = client.post(
        "/api/qa/decision",
        json={
            "trace_id": "qa-test123",
            "product_name": "Puffy Cloud",
            "verified_copy": "Compliant copy",
            "decision": "APPROVE",
            "post_rewrite_verified": True,
        },
    )
    assert ok_decision.status_code == 200
    assert ok_decision.json()["project"] == "Puffy Creative QA [MOCK]"

    ev = client.post("/api/evals/run")
    assert ev.status_code == 200
    assert ev.json()["release_gate"] == "PASS"
    assert ev.json()["passed_cases"] == 18


def test_eval_release_gate_18_of_18() -> None:
    report = run_eval_suite()
    assert report.total_cases == 18
    assert report.passed_cases == 18
    assert report.missed_violations == 0
    assert report.false_alarms == 0
    assert report.release_gate == "PASS"
