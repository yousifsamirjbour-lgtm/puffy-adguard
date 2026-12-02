import { useState } from "react";
import { Calculator, CheckCircle2, AlertTriangle } from "lucide-react";

export function RoiModelTab() {
  const [weeklyAds, setWeeklyAds] = useState(40);
  const [oldManualMin, setOldManualMin] = useState(18);
  const [newPrepMin, setNewPrepMin] = useState(2);
  const [newReviewMin, setNewReviewMin] = useState(4);
  const [exceptionMin, setExceptionMin] = useState(2);
  const [weeklyMaintMin, setWeeklyMaintMin] = useState(60);

  const oldWeeklyMin = weeklyAds * oldManualMin;
  const newPerAdMin = newPrepMin + newReviewMin + exceptionMin;
  const newWeeklyMin = weeklyAds * newPerAdMin + weeklyMaintMin;
  const netSavedMin = oldWeeklyMin - newWeeklyMin;
  const reductionPct = oldWeeklyMin > 0 ? (netSavedMin / oldWeeklyMin) * 100 : 0;
  const thresholdMet = reductionPct >= 20;

  const sliders = [
    {
      id: "weekly-ads",
      label: "Weekly Ad Variants Reviewed",
      value: weeklyAds,
      min: 5,
      max: 150,
      step: 5,
      unit: "ads/wk",
      setter: setWeeklyAds,
    },
    {
      id: "old-manual",
      label: "Old Manual QA & Spec Lookup Time",
      value: oldManualMin,
      min: 5,
      max: 45,
      step: 1,
      unit: "min/ad",
      setter: setOldManualMin,
    },
    {
      id: "new-prep",
      label: "New Input Prep & Product Selection",
      value: newPrepMin,
      min: 1,
      max: 10,
      step: 1,
      unit: "min/ad",
      setter: setNewPrepMin,
    },
    {
      id: "new-review",
      label: "New Human Gate Review & Approval",
      value: newReviewMin,
      min: 1,
      max: 15,
      step: 1,
      unit: "min/ad",
      setter: setNewReviewMin,
    },
    {
      id: "exception-min",
      label: "Avg. Exception / Edge Correction Time",
      value: exceptionMin,
      min: 0,
      max: 15,
      step: 1,
      unit: "min/ad",
      setter: setExceptionMin,
    },
    {
      id: "weekly-maint",
      label: "Weekly Rule & Eval Maintenance Overhead",
      value: weeklyMaintMin,
      min: 0,
      max: 240,
      step: 15,
      unit: "min/wk",
      setter: setWeeklyMaintMin,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-indigo-200 bg-indigo-50/70 px-5 py-4">
        <div className="flex items-center gap-3">
          <Calculator className="h-5 w-5 text-indigo-700" />
          <div>
            <h2 className="text-lg font-semibold text-slate-900">
              Effort &amp; Operational ROI Model
            </h2>
            <p className="text-sm text-slate-600">
              Explicitly accounts for prep, human review, exception handling, and ongoing rule
              maintenance.
            </p>
          </div>
        </div>
        <span className="inline-flex items-center rounded-full border border-indigo-300 bg-white px-3.5 py-1.5 text-xs font-semibold text-indigo-800 shadow-xs">
          Illustrative Model — Explicit Assumptions (Not Puffy Internal Data)
        </span>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Sliders */}
        <section className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7">
          <h3 className="text-base font-semibold text-slate-900">Workload &amp; Overhead Inputs</h3>
          <div className="space-y-4">
            {sliders.map((s) => (
              <div key={s.id} className="space-y-1.5">
                <div className="flex items-center justify-between text-sm">
                  <label htmlFor={s.id} className="font-medium text-slate-700">
                    {s.label}
                  </label>
                  <span className="font-mono font-semibold text-indigo-700">
                    {s.value} {s.unit}
                  </span>
                </div>
                <input
                  id={s.id}
                  data-testid={`slider-${s.id}`}
                  type="range"
                  min={s.min}
                  max={s.max}
                  step={s.step}
                  value={s.value}
                  onChange={(e) => s.setter(Number(e.target.value))}
                  className="h-2 w-full cursor-pointer appearance-none rounded-lg bg-slate-200 accent-indigo-600"
                />
              </div>
            ))}
          </div>
        </section>

        {/* Live Output & Formula */}
        <section className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-5">
          <h3 className="text-base font-semibold text-slate-900">
            Net Human Effort Impact
          </h3>

          <div
            className={`rounded-xl border p-5 ${
              thresholdMet
                ? "border-emerald-200 bg-emerald-50"
                : "border-amber-200 bg-amber-50"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold tracking-wider text-slate-600 uppercase">
                Net Human Effort Reduction
              </span>
              <span
                data-testid="roi-threshold-badge"
                className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${
                  thresholdMet
                    ? "bg-emerald-600 text-white"
                    : "bg-amber-600 text-white"
                }`}
              >
                {thresholdMet ? (
                  <CheckCircle2 className="h-3.5 w-3.5" />
                ) : (
                  <AlertTriangle className="h-3.5 w-3.5" />
                )}
                20% Rollout Threshold: {thresholdMet ? "MET" : "MISSED"}
              </span>
            </div>
            <div
              data-testid="roi-reduction-pct"
              className={`mt-2 text-4xl font-bold ${
                thresholdMet ? "text-emerald-800" : "text-amber-900"
              }`}
            >
              {reductionPct.toFixed(1)}%
            </div>
            <p className="mt-1 text-sm text-slate-700">
              Net time saved: <strong>{(netSavedMin / 60).toFixed(1)} hrs/week</strong> (
              {((netSavedMin * 52) / 60).toFixed(0)} hrs/year)
            </p>
          </div>

          <div className="space-y-2.5 rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm">
            <div className="font-semibold text-slate-800">Transparent Weekly Formula</div>
            <div className="flex justify-between text-slate-600">
              <span>Old Manual Effort ({weeklyAds} &times; {oldManualMin} min)</span>
              <span className="font-mono font-semibold text-slate-900">{oldWeeklyMin} min/wk</span>
            </div>
            <div className="flex justify-between text-slate-600">
              <span>
                New Per-Ad Effort ({weeklyAds} &times; ({newPrepMin}+{newReviewMin}+{exceptionMin})
                min)
              </span>
              <span className="font-mono font-semibold text-slate-900">
                {weeklyAds * newPerAdMin} min/wk
              </span>
            </div>
            <div className="flex justify-between text-slate-600">
              <span>Weekly Workflow &amp; Rule Maintenance</span>
              <span className="font-mono font-semibold text-slate-900">{weeklyMaintMin} min/wk</span>
            </div>
            <div className="border-t border-slate-200 pt-2 flex justify-between font-semibold text-slate-900">
              <span>Total New Human Effort</span>
              <span className="font-mono">{newWeeklyMin} min/wk</span>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
