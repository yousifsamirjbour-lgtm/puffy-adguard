from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class QARunRequest(BaseModel):
    product_name: str = Field(..., description="Target Puffy product name")
    ad_copy: str = Field(..., description="Draft creative ad copy to validate")


class RuleResult(BaseModel):
    rule_id: str
    name: str
    severity: Literal["BLOCK", "WARN"]
    passed: bool
    evidence: str
    expected: str


class LLMRewriteOutput(BaseModel):
    tone_critique: str
    risk_summary: str
    compliant_rewrite: str
    changes_made: list[str] = Field(default_factory=list)


class TraceStep(BaseModel):
    step_id: str
    name: str
    status: Literal["PASSED", "FAILED", "BLOCKED", "COMPLETED", "SKIPPED"]
    latency_ms: float
    summary: str
    payload: dict[str, Any] = Field(default_factory=dict)


class QARunResponse(BaseModel):
    trace_id: str
    product_name: str
    original_copy: str
    verdict: Literal["BLOCKED", "NEEDS REVISION", "READY FOR APPROVAL"]
    violation_count: int
    pre_guardrails: list[RuleResult]
    llm_output: Optional[LLMRewriteOutput] = None
    post_rewrite_guardrails: list[RuleResult] = Field(default_factory=list)
    post_rewrite_verified: bool = False
    rewrite_retries: int = 0
    approval_allowed: bool = False
    product_spec: Optional[dict[str, Any]] = None
    trace: list[TraceStep] = Field(default_factory=list)
    total_latency_ms: float


class DecisionRequest(BaseModel):
    trace_id: str
    product_name: str
    verified_copy: str
    decision: Literal["APPROVE", "REQUEST_REVISION", "REJECT"]
    post_rewrite_verified: bool = True
    override_reason: Optional[str] = None


class MockAsanaPayload(BaseModel):
    task_id: str
    project: str
    mock_notice: str
    trace_id: str
    product: str
    verified_copy: str
    reviewer_decision: str
    override_reason: Optional[str] = None
    timestamp: str


class EvalCaseResult(BaseModel):
    id: str
    category: Literal["violation", "lookalike", "edge"]
    description: str
    product_name: str
    ad_copy: str
    expected_outcome: Literal["BLOCKED", "COMPLIANT"]
    actual_outcome: Literal["BLOCKED", "COMPLIANT"]
    expected_rule_ids: list[str] = Field(default_factory=list)
    triggered_rule_ids: list[str] = Field(default_factory=list)
    passed: bool
    notes: str = ""


class EvalSuiteResponse(BaseModel):
    total_cases: int
    passed_cases: int
    missed_violations: int
    false_alarms: int
    recall_pct: float
    false_alarm_rate_pct: float
    release_gate: Literal["PASS", "FAIL"]
    latency_ms: float
    results: list[EvalCaseResult]
