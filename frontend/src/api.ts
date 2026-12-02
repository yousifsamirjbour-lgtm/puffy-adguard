import type {
  EvalSuiteResponse,
  HealthStatus,
  MockAsanaPayload,
  ProductSummary,
  QARunResponse,
  ScenarioItem,
} from "./types";

async function requestJson<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options?.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getHealth: () => requestJson<HealthStatus>("/api/health"),
  getProducts: () =>
    requestJson<{ products: ProductSummary[]; source_url: string }>("/api/products"),
  getScenarios: () =>
    requestJson<{ scenarios: ScenarioItem[]; data_disclaimer: string; source_url: string }>(
      "/api/scenarios"
    ),
  runQa: (product_name: string, ad_copy: string) =>
    requestJson<QARunResponse>("/api/qa/run", {
      method: "POST",
      body: JSON.stringify({ product_name, ad_copy }),
    }),
  submitDecision: (payload: {
    trace_id: string;
    product_name: string;
    verified_copy: string;
    decision: "APPROVE" | "REQUEST_REVISION" | "REJECT";
    post_rewrite_verified: boolean;
    override_reason?: string;
  }) =>
    requestJson<MockAsanaPayload>("/api/qa/decision", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  runEvals: () =>
    requestJson<EvalSuiteResponse>("/api/evals/run", {
      method: "POST",
    }),
};
