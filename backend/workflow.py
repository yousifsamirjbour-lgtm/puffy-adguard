import time
import uuid
from datetime import datetime, timezone
from typing import Any

from backend.guardrails import check_r1_input_completeness, run_all_guardrails
from backend.llm_client import ModelAgnosticLLMClient
from backend.mcp_server import invoke_mcp_tool, load_rules_data
from backend.schemas import (
    DecisionRequest,
    MockAsanaPayload,
    QARunRequest,
    QARunResponse,
    TraceStep,
)


def _elapsed_ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 2)


def _find_local_product(product_name: str) -> dict[str, Any] | None:
    data = load_rules_data()
    target = (product_name or "").strip().lower()
    for p in data["products"]:
        if p["name"].lower() == target:
            return p
    return None


async def run_qa_workflow(
    req: QARunRequest,
    llm_client: ModelAgnosticLLMClient | None = None,
) -> QARunResponse:
    """Execute the 6-step traceable Creative QA workflow."""
    pipeline_start = time.perf_counter()
    trace_id = f"qa-{uuid.uuid4().hex[:10]}"
    trace: list[TraceStep] = []
    client = llm_client or ModelAgnosticLLMClient()

    # Step 1 — Input Completeness Gate (Deterministic, before MCP or LLM)
    s1_start = time.perf_counter()
    local_spec = _find_local_product(req.product_name)
    r1 = check_r1_input_completeness(req.product_name, req.ad_copy, local_spec)
    if not r1.passed:
        trace.append(
            TraceStep(
                step_id="step_1_input_gate",
                name="Input Completeness Gate",
                status="BLOCKED",
                latency_ms=_elapsed_ms(s1_start),
                summary=f"Blocked before MCP/LLM: {r1.evidence}",
                payload={"rule": r1.model_dump()},
            )
        )
        for skipped_id, skipped_name in [
            ("step_2_mcp_retrieval", "MCP Source-of-Truth Retrieval"),
            ("step_3_pre_guardrails", "Pre-LLM Deterministic Guardrails (8 Rules)"),
            ("step_4_llm_critique", "LLM Critique & Compliant Rewrite"),
            ("step_5_post_guardrails", "Post-Rewrite Deterministic Re-Verification"),
            ("step_6_human_gate", "Human Approval Gate"),
        ]:
            trace.append(
                TraceStep(
                    step_id=skipped_id,
                    name=skipped_name,
                    status="SKIPPED",
                    latency_ms=0.0,
                    summary="Skipped due to Step 1 Input Completeness Gate failure.",
                    payload={},
                )
            )
        blocked_rules = run_all_guardrails(req.product_name, req.ad_copy, None, {})
        return QARunResponse(
            trace_id=trace_id,
            product_name=req.product_name,
            original_copy=req.ad_copy,
            verdict="BLOCKED",
            violation_count=1,
            pre_guardrails=blocked_rules,
            llm_output=None,
            post_rewrite_guardrails=[],
            post_rewrite_verified=False,
            rewrite_retries=0,
            approval_allowed=False,
            product_spec=None,
            trace=trace,
            total_latency_ms=_elapsed_ms(pipeline_start),
        )

    trace.append(
        TraceStep(
            step_id="step_1_input_gate",
            name="Input Completeness Gate",
            status="PASSED",
            latency_ms=_elapsed_ms(s1_start),
            summary=r1.evidence,
            payload={"product_name": local_spec["name"], "copy_length": len(req.ad_copy.strip())},
        )
    )

    # Step 2 — Source-of-Truth Retrieval via Custom MCP Server
    s2_start = time.perf_counter()
    spec_res = await invoke_mcp_tool("get_product_spec", {"product_name": req.product_name})
    rules_res = await invoke_mcp_tool("get_brand_rules", {})
    award_res = await invoke_mcp_tool("check_award_claim", {"claim_text": req.ad_copy})

    product_spec = spec_res["product"]
    brand_rules = rules_res["global_rules"]
    trace.append(
        TraceStep(
            step_id="step_2_mcp_retrieval",
            name="MCP Source-of-Truth Retrieval",
            status="COMPLETED",
            latency_ms=_elapsed_ms(s2_start),
            summary=f"Retrieved verified specs for {product_spec['name']} & brand rules via local FastMCP server.",
            payload={
                "mcp_server": "puffy-adguard-specs",
                "tools_called": ["get_product_spec", "get_brand_rules", "check_award_claim"],
                "source_url": spec_res.get("source_url", "https://puffy.com"),
                "starting_price": product_spec["starting_price"],
                "award_claims_checked": award_res.get("found_claims", []),
            },
        )
    )

    # Step 3 — Pre-LLM Deterministic Guardrails (8 Rules)
    s3_start = time.perf_counter()
    pre_results = run_all_guardrails(req.product_name, req.ad_copy, product_spec, brand_rules)
    failed_pre = [r for r in pre_results if not r.passed]
    trace.append(
        TraceStep(
            step_id="step_3_pre_guardrails",
            name="Pre-LLM Deterministic Guardrails (8 Rules)",
            status="BLOCKED" if failed_pre else "PASSED",
            latency_ms=_elapsed_ms(s3_start),
            summary=(
                f"{len(failed_pre)} violation(s) caught: {', '.join(r.rule_id for r in failed_pre)}"
                if failed_pre
                else "All 8 deterministic guardrails passed (0 violations)."
            ),
            payload={
                "passed_count": len(pre_results) - len(failed_pre),
                "failed_count": len(failed_pre),
                "failed_rule_ids": [r.rule_id for r in failed_pre],
            },
        )
    )

    # Step 4 — LLM Critique & Compliant Rewrite
    s4_start = time.perf_counter()
    llm_output, model_used = await client.generate_critique_and_rewrite(
        product_spec=product_spec,
        brand_rules=brand_rules,
        ad_copy=req.ad_copy,
        pre_results=pre_results,
    )
    trace.append(
        TraceStep(
            step_id="step_4_llm_critique",
            name="LLM Critique & Compliant Rewrite",
            status="COMPLETED",
            latency_ms=_elapsed_ms(s4_start),
            summary=f"Generated structured critique and compliant rewrite using {client.provider}/{model_used}.",
            payload={
                "provider": client.provider,
                "model": model_used,
                "changes_count": len(llm_output.changes_made),
                "changes_made": llm_output.changes_made,
            },
        )
    )

    # Step 5 — Post-Rewrite Deterministic Re-Verification (Failure Containment + 1 Retry)
    s5_start = time.perf_counter()
    post_results = run_all_guardrails(
        req.product_name, llm_output.compliant_rewrite, product_spec, brand_rules
    )
    failed_post = [r for r in post_results if not r.passed]
    retries = 0

    if failed_post:
        retries = 1
        llm_output, model_used = await client.generate_critique_and_rewrite(
            product_spec=product_spec,
            brand_rules=brand_rules,
            ad_copy=req.ad_copy,
            pre_results=pre_results,
            retry_feedback=failed_post,
        )
        post_results = run_all_guardrails(
            req.product_name, llm_output.compliant_rewrite, product_spec, brand_rules
        )
        failed_post = [r for r in post_results if not r.passed]

    post_verified = len(failed_post) == 0
    trace.append(
        TraceStep(
            step_id="step_5_post_guardrails",
            name="Post-Rewrite Deterministic Re-Verification",
            status="PASSED" if post_verified else "FAILED",
            latency_ms=_elapsed_ms(s5_start),
            summary=(
                f"Post-rewrite check PASSED (retries={retries})."
                if post_verified
                else f"FAILURE CONTAINMENT: Rewrite failed {len(failed_post)} rule(s) after retry ({', '.join(r.rule_id for r in failed_post)})."
            ),
            payload={
                "post_rewrite_verified": post_verified,
                "retries": retries,
                "failed_rule_ids": [r.rule_id for r in failed_post],
            },
        )
    )

    # Step 6 — Human Approval Gate
    s6_start = time.perf_counter()
    has_block = any((not r.passed) and r.severity == "BLOCK" for r in pre_results)
    has_warn = any((not r.passed) and r.severity == "WARN" for r in pre_results)
    if has_block:
        verdict = "BLOCKED"
    elif has_warn:
        verdict = "NEEDS REVISION"
    else:
        verdict = "READY FOR APPROVAL"

    approval_allowed = post_verified
    trace.append(
        TraceStep(
            step_id="step_6_human_gate",
            name="Human Approval Gate",
            status="COMPLETED" if approval_allowed else "BLOCKED",
            latency_ms=_elapsed_ms(s6_start),
            summary=(
                "Ready for human reviewer decision (Mock Asana handoff enabled)."
                if approval_allowed
                else "Approval blocked by failure containment unless reviewer supplies an override reason."
            ),
            payload={
                "verdict": verdict,
                "approval_allowed": approval_allowed,
                "handoff_target": "Puffy Creative QA [MOCK]",
            },
        )
    )

    return QARunResponse(
        trace_id=trace_id,
        product_name=product_spec["name"],
        original_copy=req.ad_copy,
        verdict=verdict,
        violation_count=len(failed_pre),
        pre_guardrails=pre_results,
        llm_output=llm_output,
        post_rewrite_guardrails=post_results,
        post_rewrite_verified=post_verified,
        rewrite_retries=retries,
        approval_allowed=approval_allowed,
        product_spec=product_spec,
        trace=trace,
        total_latency_ms=_elapsed_ms(pipeline_start),
    )


def create_mock_asana_handoff(req: DecisionRequest) -> MockAsanaPayload:
    if req.decision == "APPROVE" and not req.post_rewrite_verified:
        if not req.override_reason or not req.override_reason.strip():
            raise ValueError(
                "Cannot approve unverified rewrite without an explicit reviewer override_reason."
            )
    return MockAsanaPayload(
        task_id=f"mock-asana-{uuid.uuid4().hex[:8]}",
        project="Puffy Creative QA [MOCK]",
        mock_notice="Simulated Asana creative handoff payload (no external Asana API call made).",
        trace_id=req.trace_id,
        product=req.product_name,
        verified_copy=req.verified_copy,
        reviewer_decision=req.decision,
        override_reason=req.override_reason.strip() if req.override_reason else None,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
