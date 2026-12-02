import { useState } from "react";
import { CheckCircle2, Filter, Play, ShieldCheck, XCircle } from "lucide-react";
import { api } from "../api";
import type { EvalSuiteResponse } from "../types";

type CategoryFilter = "all" | "violation" | "lookalike" | "edge";

export function EvalSuiteTab() {
  const [evalReport, setEvalReport] = useState<EvalSuiteResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<CategoryFilter>("all");

  const handleRunEvals = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.runEvals();
      setEvalReport(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run evaluation suite");
    } finally {
      setLoading(false);
    }
  };

  const filteredResults =
    evalReport?.results.filter((r) => (filter === "all" ? true : r.category === filter)) ?? [];

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">
              18-Case Deterministic Evaluation Suite & Release Gate
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              Validates 9 violation cases, 6 compliant lookalikes (false-alarm resistance), and 3
              edge/input-gate cases against <code className="text-indigo-700">guardrails.py</code>.
            </p>
          </div>
          <button
            type="button"
            onClick={handleRunEvals}
            disabled={loading}
            data-testid="run-eval-suite-btn"
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:opacity-60"
          >
            <Play className="h-4 w-4" />
            {loading ? "Running 18 Cases..." : "Run 18-Case Eval Suite"}
          </button>
        </div>

        {error && (
          <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}
      </section>

      {evalReport ? (
        <>
          {/* KPI Cards */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="text-xs font-semibold tracking-wider text-slate-500 uppercase">
                Recall / Catch Rate
              </div>
              <div
                className="mt-2 text-3xl font-bold text-slate-900"
                data-testid="eval-recall-kpi"
              >
                {evalReport.recall_pct}%
              </div>
              <div className="mt-1 text-sm text-slate-600">
                {evalReport.passed_cases} / {evalReport.total_cases} cases passed
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="text-xs font-semibold tracking-wider text-slate-500 uppercase">
                Missed Violations
              </div>
              <div
                className={`mt-2 text-3xl font-bold ${
                  evalReport.missed_violations === 0 ? "text-emerald-600" : "text-rose-600"
                }`}
                data-testid="eval-missed-kpi"
              >
                {evalReport.missed_violations}
              </div>
              <div className="mt-1 text-sm text-slate-600">Target: 0 false negatives</div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="text-xs font-semibold tracking-wider text-slate-500 uppercase">
                False Alarms
              </div>
              <div
                className={`mt-2 text-3xl font-bold ${
                  evalReport.false_alarms === 0 ? "text-emerald-600" : "text-amber-600"
                }`}
                data-testid="eval-false-alarms-kpi"
              >
                {evalReport.false_alarms}
              </div>
              <div className="mt-1 text-sm text-slate-600">
                Rate: {evalReport.false_alarm_rate_pct}% (limit &le; 10%)
              </div>
            </div>

            <div
              className={`rounded-xl border p-5 shadow-sm ${
                evalReport.release_gate === "PASS"
                  ? "border-emerald-200 bg-emerald-50"
                  : "border-rose-200 bg-rose-50"
              }`}
            >
              <div className="text-xs font-semibold tracking-wider text-slate-600 uppercase">
                Release Gate
              </div>
              <div className="mt-2 flex items-center gap-2">
                {evalReport.release_gate === "PASS" ? (
                  <ShieldCheck className="h-7 w-7 text-emerald-700" />
                ) : (
                  <XCircle className="h-7 w-7 text-rose-700" />
                )}
                <span
                  data-testid="eval-release-gate"
                  className={`text-2xl font-bold ${
                    evalReport.release_gate === "PASS" ? "text-emerald-800" : "text-rose-800"
                  }`}
                >
                  {evalReport.release_gate} ({evalReport.passed_cases}/{evalReport.total_cases})
                </span>
              </div>
              <div className="mt-1 text-sm text-slate-700">
                Evaluated in {evalReport.latency_ms} ms
              </div>
            </div>
          </div>

          {/* Filterable Table */}
          <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-slate-50 px-5 py-3.5">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-700">
                <Filter className="h-4 w-4 text-slate-500" />
                Filter Test Cases
              </div>
              <div className="flex flex-wrap gap-2">
                {(
                  [
                    { id: "all", label: `All (${evalReport.total_cases})` },
                    { id: "violation", label: "Violations (9)" },
                    { id: "lookalike", label: "Lookalikes (6)" },
                    { id: "edge", label: "Edge Cases (3)" },
                  ] as const
                ).map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setFilter(item.id)}
                    className={`rounded-md px-3 py-1.5 text-sm font-medium transition ${
                      filter === item.id
                        ? "bg-slate-900 text-white"
                        : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-100"
                    }`}
                  >
                    {item.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">
                <thead className="border-b border-slate-200 bg-slate-50/70 text-xs font-semibold tracking-wider text-slate-500 uppercase">
                  <tr>
                    <th className="px-4 py-3">Case</th>
                    <th className="px-4 py-3">Category</th>
                    <th className="px-4 py-3">Product</th>
                    <th className="px-4 py-3">Expected</th>
                    <th className="px-4 py-3">Actual</th>
                    <th className="px-4 py-3">Rules / Notes</th>
                    <th className="px-4 py-3 text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {filteredResults.map((row) => (
                    <tr key={row.id} className="hover:bg-slate-50/80">
                      <td className="px-4 py-3 font-mono font-semibold text-slate-900">{row.id}</td>
                      <td className="px-4 py-3">
                        <span
                          className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${
                            row.category === "violation"
                              ? "bg-rose-100 text-rose-800"
                              : row.category === "lookalike"
                                ? "bg-indigo-100 text-indigo-800"
                                : "bg-amber-100 text-amber-800"
                          }`}
                        >
                          {row.category}
                        </span>
                      </td>
                      <td className="px-4 py-3 font-medium text-slate-800">{row.product_name}</td>
                      <td className="px-4 py-3 font-mono text-xs text-slate-700">
                        {row.expected_outcome}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-slate-700">
                        {row.actual_outcome}
                      </td>
                      <td className="max-w-md px-4 py-3 text-slate-600">
                        <div className="font-medium text-slate-800">{row.description}</div>
                        <div className="mt-0.5 text-xs text-slate-500">{row.notes}</div>
                      </td>
                      <td className="px-4 py-3 text-right">
                        {row.passed ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-semibold text-emerald-800">
                            <CheckCircle2 className="h-3.5 w-3.5" /> PASS
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2.5 py-1 text-xs font-semibold text-rose-800">
                            <XCircle className="h-3.5 w-3.5" /> FAIL
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      ) : (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center text-slate-600">
          Click <strong className="text-slate-900">Run 18-Case Eval Suite</strong> above to
          execute the release gate benchmark across all 8 deterministic guardrails.
        </div>
      )}
    </div>
  );
}
