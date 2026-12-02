import { useEffect, useState } from "react";
import { Calculator, Cpu, ExternalLink, FlaskConical, ShieldCheck } from "lucide-react";
import { api } from "./api";
import { EvalSuiteTab } from "./components/EvalSuiteTab";
import { LiveQaTab } from "./components/LiveQaTab";
import { RoiModelTab } from "./components/RoiModelTab";
import type { HealthStatus, ProductSummary, ScenarioItem } from "./types";

type ActiveTab = "qa" | "evals" | "roi";

export function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("qa");
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [products, setProducts] = useState<ProductSummary[]>([]);
  const [scenarios, setScenarios] = useState<ScenarioItem[]>([]);
  const [disclaimer, setDisclaimer] = useState(
    "Rules & specs derived from public puffy.com data — ready to swap with internal guidelines."
  );

  useEffect(() => {
    Promise.all([api.getHealth(), api.getProducts(), api.getScenarios()])
      .then(([h, p, s]) => {
        setHealth(h);
        setProducts(p.products);
        setScenarios(s.scenarios);
        if (s.data_disclaimer) setDisclaimer(s.data_disclaimer);
      })
      .catch((err) => {
        console.error("Bootstrap load failed:", err);
      });
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Executive Header */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
            <div className="flex items-center gap-3.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-700 text-white shadow-sm">
                <ShieldCheck className="h-6 w-6" />
              </div>
              <div>
                <div className="flex flex-wrap items-center gap-2.5">
                  <h1 className="text-xl font-bold tracking-tight text-slate-900">
                    Puffy AdGuard
                  </h1>
                  <span className="rounded-md bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
                    Internal Creative QA &amp; Compliance Workflow
                  </span>
                </div>
                <p className="mt-0.5 text-xs text-slate-600">{disclaimer}</p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              {health && (
                <span
                  data-testid="active-llm-badge"
                  className="inline-flex items-center gap-1.5 rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-800"
                >
                  <Cpu className="h-3.5 w-3.5" />
                  {health.llm.provider} / {health.llm.model}
                </span>
              )}
              <a
                href="https://puffy.com"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-semibold text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700"
              >
                Source: puffy.com (read-only)
                <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          </div>

          {/* 3 Clean Navigation Tabs */}
          <nav className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-3">
            <button
              type="button"
              data-testid="tab-qa"
              onClick={() => setActiveTab("qa")}
              className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition ${
                activeTab === "qa"
                  ? "bg-slate-900 text-white shadow-xs"
                  : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
              }`}
            >
              <ShieldCheck className="h-4 w-4" />
              Live Ad QA &amp; Trace
            </button>
            <button
              type="button"
              data-testid="tab-evals"
              onClick={() => setActiveTab("evals")}
              className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition ${
                activeTab === "evals"
                  ? "bg-slate-900 text-white shadow-xs"
                  : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
              }`}
            >
              <FlaskConical className="h-4 w-4" />
              Evaluation Suite (18 Cases)
            </button>
            <button
              type="button"
              data-testid="tab-roi"
              onClick={() => setActiveTab("roi")}
              className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition ${
                activeTab === "roi"
                  ? "bg-slate-900 text-white shadow-xs"
                  : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
              }`}
            >
              <Calculator className="h-4 w-4" />
              Effort &amp; ROI Model (Assumptions)
            </button>
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        {activeTab === "qa" && (
          <LiveQaTab
            key={scenarios.length > 0 ? "loaded" : "loading"}
            products={products}
            scenarios={scenarios}
          />
        )}
        {activeTab === "evals" && <EvalSuiteTab />}
        {activeTab === "roi" && <RoiModelTab />}
      </main>
    </div>
  );
}

export default App;
