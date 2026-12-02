export interface HealthStatus {
  status: string;
  service: string;
  llm: {
    provider: string;
    model: string;
    fallback_model: string;
    configured: boolean;
  };
  source_url: string;
}

export interface ProductSummary {
  name: string;
  type: string;
  starting_price: number;
  total_value: number;
  feel: string;
  source_url: string;
}

export interface ScenarioItem {
  id: string;
  label: string;
  badge: string;
  product_name: string;
  ad_copy: string;
}

export interface RuleResult {
  rule_id: string;
  name: string;
  severity: "BLOCK" | "WARN";
  passed: boolean;
  evidence: string;
  expected: string;
}

export interface LLMRewriteOutput {
  tone_critique: string;
  risk_summary: string;
  compliant_rewrite: string;
  changes_made: string[];
}

export interface TraceStep {
  step_id: string;
  name: string;
  status: "PASSED" | "FAILED" | "BLOCKED" | "COMPLETED" | "SKIPPED";
  latency_ms: number;
  summary: string;
  payload: Record<string, unknown>;
}

export interface QARunResponse {
  trace_id: string;
  product_name: string;
  original_copy: string;
  verdict: "BLOCKED" | "NEEDS REVISION" | "READY FOR APPROVAL";
  violation_count: number;
  pre_guardrails: RuleResult[];
  llm_output: LLMRewriteOutput | null;
  post_rewrite_guardrails: RuleResult[];
  post_rewrite_verified: boolean;
  rewrite_retries: number;
  approval_allowed: boolean;
  product_spec: Record<string, unknown> | null;
  trace: TraceStep[];
  total_latency_ms: number;
}

export interface MockAsanaPayload {
  task_id: string;
  project: string;
  mock_notice: string;
  trace_id: string;
  product: string;
  verified_copy: string;
  reviewer_decision: string;
  override_reason?: string | null;
  timestamp: string;
}

export interface EvalCaseResult {
  id: string;
  category: "violation" | "lookalike" | "edge";
  description: string;
  product_name: string;
  ad_copy: string;
  expected_outcome: "BLOCKED" | "COMPLIANT";
  actual_outcome: "BLOCKED" | "COMPLIANT";
  expected_rule_ids: string[];
  triggered_rule_ids: string[];
  passed: boolean;
  notes: string;
}

export interface EvalSuiteResponse {
  total_cases: number;
  passed_cases: number;
  missed_violations: number;
  false_alarms: number;
  recall_pct: number;
  false_alarm_rate_pct: number;
  release_gate: "PASS" | "FAIL";
  latency_ms: number;
  results: EvalCaseResult[];
}
