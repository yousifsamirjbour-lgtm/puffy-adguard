import { useState } from "react";
import {
  Activity,
  AlertOctagon,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Send,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";
import { api } from "../api";
import type { MockAsanaPayload, ProductSummary, QARunResponse, ScenarioItem } from "../types";

interface LiveQaTabProps {
  products: ProductSummary[];
  scenarios: ScenarioItem[];
}

export function LiveQaTab({ products, scenarios }: LiveQaTabProps) {
  const [selectedProduct, setSelectedProduct] = useState<string>(
    scenarios[0]?.product_name || products[0]?.name || "Puffy Cloud"
  );
  const [adCopy, setAdCopy] = useState<string>(scenarios[0]?.ad_copy || "");
  const [activeScenarioId, setActiveScenarioId] = useState<string | null>(
    scenarios[0]?.id || null
  );
  const [qaResult, setQaResult] = useState<QARunResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [decisionLoading, setDecisionLoading] = useState(false);
  const [overrideReason, setOverrideReason] = useState("");
  const [asanaPayload, setAsanaPayload] = useState<MockAsanaPayload | null>(null);

  const handleSelectScenario = (scenario: ScenarioItem) => {
    setActiveScenarioId(scenario.id);
    setSelectedProduct(scenario.product_name);
    setAdCopy(scenario.ad_copy);
    setAsanaPayload(null);
    setError(null);
  };

  const handleRunQa = async () => {
    setLoading(true);
    setError(null);
    setAsanaPayload(null);
    try {
      const result = await api.runQa(selectedProduct, adCopy);
      setQaResult(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run QA workflow");
    } finally {
      setLoading(false);
    }
  };

  const handleDecision = async (decision: "APPROVE" | "REQUEST_REVISION" | "REJECT") => {
    if (!qaResult) return;
    setDecisionLoading(true);
    setError(null);
    try {
      const verifiedCopy = qaResult.llm_output?.compliant_rewrite || qaResult.original_copy;
      const payload = await api.submitDecision({
        trace_id: qaResult.trace_id,
        product_name: qaResult.product_name,
        verified_copy: verifiedCopy,
        decision,
        post_rewrite_verified: qaResult.post_rewrite_verified,
        override_reason: overrideReason || undefined,
      });
      setAsanaPayload(payload);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Decision submission failed");
    } finally {
      setDecisionLoading(false);
    }
  };

  const verdictStyle =
    qaResult?.verdict === "READY FOR APPROVAL"
      ? {
          wrap: "border-emerald-200 bg-emerald-50 text-emerald-900",
          badge: "bg-emerald-600 text-white",
          icon: <ShieldCheck className="h-6 w-6 text-emerald-700" />,
        }
      : qaResult?.verdict === "NEEDS REVISION"
        ? {
            wrap: "border-amber-200 bg-amber-50 text-amber-900",
            badge: "bg-amber-600 text-white",
            icon: <ShieldAlert className="h-6 w-6 text-amber-700" />,
          }
        : {
            wrap: "border-rose-200 bg-rose-50 text-rose-900",
            badge: "bg-rose-600 text-white",
            icon: <AlertOctagon className="h-6 w-6 text-rose-700" />,
          };

  return (
    <div className="space-y-6">
      {/* One-Click Scenarios & Editor */}
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">
              One-Click Demo Scenarios &amp; Creative Draft Editor
            </h2>
            <p className="text-sm text-slate-600">
              Select a pre-loaded scenario or edit copy manually, then execute the deterministic +
              MCP + Groq QA pipeline.
            </p>
          </div>
          <div className="text-xs font-medium text-slate-500">
            Source of Truth: <code className="text-indigo-700">backend/mcp_server.py</code>
          </div>
        </div>

        {/* 3 Scenario Cards */}
        <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-3">
          {scenarios.map((sc) => {
            const isActive = activeScenarioId === sc.id;
            const badgeColor =
              sc.id === "scenario_a"
                ? "bg-rose-100 text-rose-800"
                : sc.id === "scenario_b"
                  ? "bg-amber-100 text-amber-800"
                  : "bg-emerald-100 text-emerald-800";
            return (
              <button
                key={sc.id}
                type="button"
                data-testid={`scenario-btn-${sc.id}`}
                onClick={() => handleSelectScenario(sc)}
                className={`rounded-xl border p-4 text-left transition ${
                  isActive
                    ? "border-indigo-600 bg-indigo-50/50 ring-2 ring-indigo-600/20"
                    : "border-slate-200 bg-slate-50/60 hover:border-slate-300 hover:bg-white"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${badgeColor}`}>
                    {sc.badge}
                  </span>
                  <span className="text-xs font-medium text-slate-500">{sc.product_name}</span>
                </div>
                <div className="mt-2 text-sm font-semibold text-slate-900">{sc.label}</div>
                <p className="mt-1 line-clamp-2 text-xs text-slate-600">{sc.ad_copy}</p>
              </button>
            );
          })}
        </div>

        {/* Product Selector + Ad Copy */}
        <div className="mt-5 grid grid-cols-1 gap-4 lg:grid-cols-12">
          <div className="lg:col-span-4">
            <label
              htmlFor="product-select"
              className="block text-sm font-semibold text-slate-700"
            >
              Target Puffy Product
            </label>
            <select
              id="product-select"
              data-testid="product-select"
              value={selectedProduct}
              onChange={(e) => {
                setSelectedProduct(e.target.value);
                setActiveScenarioId(null);
              }}
              className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm font-medium text-slate-900 shadow-xs focus:border-indigo-600 focus:outline-none"
            >
              {products.map((p) => (
                <option key={p.name} value={p.name}>
                  {p.name} ({p.type} · from ${p.starting_price.toLocaleString()})
                </option>
              ))}
              <option value="Puffy Ultra">Puffy Ultra (Unrecognized Edge Test)</option>
            </select>
            <p className="mt-2 text-xs text-slate-500">
              MCP verifies exact construction, allowed materials, price floor, trial, warranty, and
              award years before calling the LLM.
            </p>
          </div>

          <div className="lg:col-span-8">
            <label htmlFor="ad-copy-input" className="block text-sm font-semibold text-slate-700">
              Draft Ad Copy
            </label>
            <textarea
              id="ad-copy-input"
              data-testid="ad-copy-input"
              rows={3}
              value={adCopy}
              onChange={(e) => {
                setAdCopy(e.target.value);
                setActiveScenarioId(null);
              }}
              placeholder="Paste ad creative copy to audit..."
              className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 shadow-xs focus:border-indigo-600 focus:outline-none"
            />
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <div className="text-xs text-slate-500">
            Pipeline: Input Gate &rarr; MCP Spec Retrieval &rarr; 8 Deterministic Rules &rarr; Groq
            Critique/Rewrite &rarr; Post-Rewrite Re-Verify &rarr; Human Gate
          </div>
          <button
            type="button"
            data-testid="run-qa-btn"
            onClick={handleRunQa}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:opacity-60"
          >
            <Sparkles className="h-4 w-4" />
            {loading ? "Running QA Workflow..." : "Run QA Workflow"}
          </button>
        </div>

        {error && (
          <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}
      </section>

      {qaResult && (
        <>
          {/* Verdict Banner */}
          <section
            data-testid="verdict-banner"
            className={`flex flex-col justify-between gap-4 rounded-xl border p-5 shadow-sm sm:flex-row sm:items-center ${verdictStyle.wrap}`}
          >
            <div className="flex items-start gap-3.5">
              <div className="mt-0.5">{verdictStyle.icon}</div>
              <div>
                <div className="flex flex-wrap items-center gap-2.5">
                  <span
                    data-testid="verdict-badge"
                    className={`rounded-md px-2.5 py-1 text-xs font-bold tracking-wide ${verdictStyle.badge}`}
                  >
                    {qaResult.verdict}
                  </span>
                  <span className="text-sm font-semibold">
                    {qaResult.product_name} · {qaResult.violation_count} Pre-LLM Violation(s)
                  </span>
                  <span className="font-mono text-xs opacity-75">
                    Trace: {qaResult.trace_id}
                  </span>
                </div>
                <p className="mt-1 text-sm opacity-90">
                  {qaResult.llm_output?.risk_summary ||
                    "Blocked at Input Completeness Gate before MCP or LLM invocation."}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2 text-xs font-mono font-semibold">
              <Clock className="h-4 w-4" />
              {qaResult.total_latency_ms} ms total
            </div>
          </section>

          {/* 8 Deterministic Rules Grid */}
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-base font-semibold text-slate-900">
                Pre-LLM Deterministic Guardrails (8 Rules)
              </h3>
              <span className="text-xs text-slate-500">
                Evaluated deterministically before model invocation
              </span>
            </div>

            <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
              {qaResult.pre_guardrails.map((rule) => (
                <div
                  key={rule.rule_id}
                  data-testid={`rule-card-${rule.rule_id}`}
                  className={`rounded-lg border p-4 ${
                    rule.passed
                      ? "border-slate-200 bg-slate-50/70"
                      : "border-rose-200 bg-rose-50/80"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      {rule.passed ? (
                        <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                      ) : (
                        <XCircle className="h-4 w-4 shrink-0 text-rose-600" />
                      )}
                      <span className="font-mono text-xs font-bold text-slate-800">
                        {rule.rule_id}
                      </span>
                      <span className="text-sm font-semibold text-slate-900">{rule.name}</span>
                    </div>
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                        rule.passed
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-rose-600 text-white"
                      }`}
                    >
                      {rule.passed ? "PASS" : rule.severity}
                    </span>
                  </div>
                  <div className="mt-2 text-xs text-slate-700">
                    <strong>Evidence:</strong> {rule.evidence}
                  </div>
                  {!rule.passed && (
                    <div className="mt-1 text-xs text-rose-800">
                      <strong>Expected:</strong> {rule.expected}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </section>

          {/* Side-by-Side Original vs Compliant Rewrite + Post-Rewrite Badge */}
          {qaResult.llm_output && (
            <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-base font-semibold text-slate-900">
                    Original Draft vs. Compliant Rewrite
                  </h3>
                  <p className="text-sm text-slate-600">{qaResult.llm_output.tone_critique}</p>
                </div>
                <span
                  data-testid="post-rewrite-badge"
                  className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-bold ${
                    qaResult.post_rewrite_verified
                      ? "bg-emerald-100 text-emerald-800 border border-emerald-300"
                      : "bg-rose-100 text-rose-800 border border-rose-300"
                  }`}
                >
                  {qaResult.post_rewrite_verified ? (
                    <ShieldCheck className="h-4 w-4" />
                  ) : (
                    <ShieldAlert className="h-4 w-4" />
                  )}
                  Post-Rewrite Guardrail Check:{" "}
                  {qaResult.post_rewrite_verified ? "PASSED" : "FAILED"}
                </span>
              </div>

              <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                  <div className="text-xs font-semibold tracking-wider text-slate-500 uppercase">
                    Original Draft Copy
                  </div>
                  <p className="mt-2 text-sm leading-relaxed text-slate-800">
                    {qaResult.original_copy}
                  </p>
                </div>

                <div className="rounded-lg border border-indigo-200 bg-indigo-50/40 p-4">
                  <div className="text-xs font-semibold tracking-wider text-indigo-700 uppercase">
                    Verified Compliant Rewrite
                  </div>
                  <p
                    data-testid="compliant-rewrite-text"
                    className="mt-2 text-sm leading-relaxed font-medium text-slate-900"
                  >
                    {qaResult.llm_output.compliant_rewrite}
                  </p>
                </div>
              </div>

              {qaResult.llm_output.changes_made.length > 0 && (
                <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50/70 p-4">
                  <div className="text-xs font-semibold tracking-wider text-slate-600 uppercase">
                    Changes &amp; Compliance Notes
                  </div>
                  <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700">
                    {qaResult.llm_output.changes_made.map((change, i) => (
                      <li key={i}>{change}</li>
                    ))}
                  </ul>
                </div>
              )}
            </section>
          )}

          {/* Human Approval Gate (Mock Asana Handoff) */}
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <ClipboardCheck className="h-5 w-5 text-indigo-700" />
                <h3 className="text-base font-semibold text-slate-900">
                  Human Approval Gate (Mock Asana Handoff)
                </h3>
              </div>
              <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600">
                Simulated Handoff — No Live Asana API Call
              </span>
            </div>

            {!qaResult.approval_allowed && (
              <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
                Approval is blocked by post-rewrite failure containment unless you provide an
                explicit reviewer override reason:
                <input
                  type="text"
                  value={overrideReason}
                  onChange={(e) => setOverrideReason(e.target.value)}
                  placeholder="Enter override reason to unlock approval..."
                  className="mt-2 w-full rounded-md border border-amber-300 bg-white px-3 py-1.5 text-sm text-slate-900"
                />
              </div>
            )}

            <div className="mt-4 flex flex-wrap gap-3">
              <button
                type="button"
                data-testid="approve-asana-btn"
                disabled={
                  decisionLoading ||
                  (!qaResult.approval_allowed && overrideReason.trim().length === 0)
                }
                onClick={() => handleDecision("APPROVE")}
                className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
                Approve &amp; Queue to Asana (Mock)
              </button>
              <button
                type="button"
                disabled={decisionLoading}
                onClick={() => handleDecision("REQUEST_REVISION")}
                className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-2.5 text-sm font-semibold text-amber-900 transition hover:bg-amber-100"
              >
                Request Creative Revision
              </button>
              <button
                type="button"
                disabled={decisionLoading}
                onClick={() => handleDecision("REJECT")}
                className="rounded-lg border border-rose-300 bg-rose-50 px-4 py-2.5 text-sm font-semibold text-rose-900 transition hover:bg-rose-100"
              >
                Reject
              </button>
            </div>

            {asanaPayload && (
              <div className="mt-4 rounded-lg border border-slate-800 bg-slate-950 p-4 text-slate-100">
                <div className="mb-2 flex items-center justify-between text-xs text-slate-400">
                  <span>Generated Mock Asana Task Payload</span>
                  <span className="font-mono text-emerald-400">{asanaPayload.task_id}</span>
                </div>
                <pre
                  data-testid="asana-json-payload"
                  className="overflow-x-auto font-mono text-xs leading-relaxed text-emerald-300"
                >
                  {JSON.stringify(asanaPayload, null, 2)}
                </pre>
              </div>
            )}
          </section>

          {/* Live Execution Trace Panel */}
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Activity className="h-5 w-5 text-indigo-700" />
                <h3 className="text-base font-semibold text-slate-900">
                  Live Execution Trace Panel
                </h3>
              </div>
              <span className="font-mono text-xs text-slate-500">
                {qaResult.trace.length} Pipeline Steps
              </span>
            </div>

            <div className="mt-4 space-y-3" data-testid="execution-trace-list">
              {qaResult.trace.map((step, index) => {
                const statusBadge =
                  step.status === "PASSED" || step.status === "COMPLETED"
                    ? "bg-emerald-100 text-emerald-800"
                    : step.status === "SKIPPED"
                      ? "bg-slate-100 text-slate-600"
                      : "bg-rose-100 text-rose-800";
                return (
                  <div
                    key={step.step_id}
                    className="rounded-lg border border-slate-200 bg-slate-50/70 p-4"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-slate-900 text-xs font-bold text-white">
                          {index + 1}
                        </span>
                        <span className="text-sm font-semibold text-slate-900">{step.name}</span>
                        <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${statusBadge}`}>
                          {step.status}
                        </span>
                      </div>
                      <span className="font-mono text-xs font-semibold text-slate-600">
                        {step.latency_ms} ms
                      </span>
                    </div>
                    <p className="mt-1.5 text-sm text-slate-700">{step.summary}</p>
                    {Object.keys(step.payload).length > 0 && (
                      <pre className="mt-2 overflow-x-auto rounded-md border border-slate-200 bg-white p-2.5 font-mono text-xs text-slate-700">
                        {JSON.stringify(step.payload, null, 2)}
                      </pre>
                    )}
                  </div>
                );
              })}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
