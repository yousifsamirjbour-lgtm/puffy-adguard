import json
import sys
import time
from pathlib import Path
from typing import Any

# Ensure project root is importable when invoked as `python backend/evals/run_eval.py`
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.guardrails import run_all_guardrails
from backend.mcp_server import load_rules_data
from backend.schemas import EvalCaseResult, EvalSuiteResponse

DATASET_PATH = Path(__file__).resolve().parent / "dataset.json"


def _find_product(products: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    target = (name or "").strip().lower()
    for prod in products:
        if prod["name"].lower() == target:
            return prod
    return None


def run_eval_suite() -> EvalSuiteResponse:
    start = time.perf_counter()
    rules_data = load_rules_data()
    products = rules_data["products"]
    brand_rules = rules_data["global_rules"]

    with DATASET_PATH.open("r", encoding="utf-8") as f:
        cases = json.load(f)

    results: list[EvalCaseResult] = []
    missed_violations = 0
    false_alarms = 0
    total_compliant_cases = 0
    total_violation_cases = 0

    for case in cases:
        prod_spec = _find_product(products, case["product_name"])
        rule_results = run_all_guardrails(
            product_name=case["product_name"],
            ad_copy=case["ad_copy"],
            product_spec=prod_spec,
            brand_rules=brand_rules,
        )
        triggered = [r.rule_id for r in rule_results if not r.passed]
        actual_outcome = "BLOCKED" if triggered else "COMPLIANT"
        expected_outcome = case["expected_outcome"]
        expected_rules = set(case.get("expected_rule_ids", []))
        triggered_set = set(triggered)

        if expected_outcome == "BLOCKED":
            total_violation_cases += 1
            missing_rules = expected_rules - triggered_set
            passed = (actual_outcome == "BLOCKED") and (len(missing_rules) == 0)
            if not passed:
                missed_violations += 1
                notes = f"Missed expected rules: {sorted(missing_rules)}"
            else:
                notes = f"Caught all expected rule(s): {', '.join(triggered)}"
        else:
            total_compliant_cases += 1
            passed = actual_outcome == "COMPLIANT"
            if not passed:
                false_alarms += 1
                notes = f"False alarm triggered: {', '.join(triggered)}"
            else:
                notes = "Clean pass (0 false alarms)"

        results.append(
            EvalCaseResult(
                id=case["id"],
                category=case["category"],
                description=case["description"],
                product_name=case["product_name"],
                ad_copy=case["ad_copy"],
                expected_outcome=expected_outcome,
                actual_outcome=actual_outcome,
                expected_rule_ids=case.get("expected_rule_ids", []),
                triggered_rule_ids=triggered,
                passed=passed,
                notes=notes,
            )
        )

    passed_cases = sum(1 for r in results if r.passed)
    recall_pct = (
        round(((total_violation_cases - missed_violations) / total_violation_cases) * 100, 1)
        if total_violation_cases
        else 100.0
    )
    false_alarm_rate_pct = (
        round((false_alarms / total_compliant_cases) * 100, 1)
        if total_compliant_cases
        else 0.0
    )
    release_gate = (
        "PASS" if (missed_violations == 0 and false_alarm_rate_pct <= 10.0) else "FAIL"
    )
    latency_ms = round((time.perf_counter() - start) * 1000, 2)

    return EvalSuiteResponse(
        total_cases=len(results),
        passed_cases=passed_cases,
        missed_violations=missed_violations,
        false_alarms=false_alarms,
        recall_pct=recall_pct,
        false_alarm_rate_pct=false_alarm_rate_pct,
        release_gate=release_gate,
        latency_ms=latency_ms,
        results=results,
    )


def main() -> int:
    report = run_eval_suite()
    print("=" * 78)
    print("PUFFY ADGUARD — 18-CASE DETERMINISTIC EVALUATION SUITE")
    print("=" * 78)
    for row in report.results:
        badge = "PASS" if row.passed else "FAIL"
        print(
            f"[{badge}] {row.id} ({row.category:<9}) | expected={row.expected_outcome:<9} "
            f"| actual={row.actual_outcome:<9} | {row.notes}"
        )
    print("-" * 78)
    print(
        f"Total: {report.passed_cases}/{report.total_cases} | "
        f"Recall: {report.recall_pct}% | "
        f"Missed Violations: {report.missed_violations} | "
        f"False Alarms: {report.false_alarms} ({report.false_alarm_rate_pct}%) | "
        f"Latency: {report.latency_ms}ms"
    )
    print(f"RELEASE GATE: {report.release_gate}")
    print("=" * 78)
    return 0 if report.release_gate == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
