import re
from typing import Any

from backend.mcp_server import evaluate_award_claims
from backend.schemas import RuleResult

MATERIAL_PATTERNS: dict[str, re.Pattern[str]] = {
    "coils": re.compile(r"\bcoils?\b", re.IGNORECASE),
    "springs": re.compile(r"\bsprings?\b", re.IGNORECASE),
    "hybrid": re.compile(r"\bhybrid\b", re.IGNORECASE),
    "alpaca wool": re.compile(r"\balpaca(?:\s+wool)?\b", re.IGNORECASE),
    "cashmere": re.compile(r"\bcashmere(?:\s+wool)?\b", re.IGNORECASE),
    "horsehair": re.compile(r"\bhorse\s*hair\b", re.IGNORECASE),
    "talalay latex": re.compile(r"\btalalay\s+latex\b", re.IGNORECASE),
    "latex": re.compile(r"\blatex\b", re.IGNORECASE),
    "blended wool": re.compile(r"\b(?:premium\s+)?blended\s+wool\b", re.IGNORECASE),
}

ORIGIN_FORBIDDEN_RE = re.compile(
    r"\bmade\s+in\s+(?:the\s+)?(?:u\.?s\.?a\.?|united\s+states(?:\s+of\s+america)?|america)\b",
    re.IGNORECASE,
)

TRIAL_PATTERNS = [
    re.compile(
        r"\b(\d{1,4})\s*[-–]?\s*(night|nights|day|days)\s*(?:risk[- ]free\s+)?(?:sleep\s*)?trial\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:sleep\s+)?trial\s*(?:of|for)?\s*(\d{1,4})\s*[-–]?\s*(night|nights|day|days)\b",
        re.IGNORECASE,
    ),
]

WARRANTY_PATTERNS = [
    re.compile(
        r"\b(\d{1,3})\s*[-–]?\s*(?:year|yr|month)s?\s*(?:limited\s*)?warranty\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bwarranty\s*(?:of|for)\s*(\d{1,3})\s*[-–]?\s*(?:year|yr|month)s?\b",
        re.IGNORECASE,
    ),
]

NON_FLOOR_PRICE_RE = [
    re.compile(r"\bsave\s+(?:up\s+to\s+)?\$[\d,]+", re.IGNORECASE),
    re.compile(r"\$[\d,]+\s*(?:off|in\s+savings|savings|discount)\b", re.IGNORECASE),
    re.compile(r"\b(?:total\s+)?value\s*(?:of\s*)?\$[\d,]+", re.IGNORECASE),
    re.compile(r"\bworth\s+\$[\d,]+", re.IGNORECASE),
    re.compile(r"\$[\d,]+\s+value\b", re.IGNORECASE),
]

STARTING_PRICE_RE = re.compile(
    r"\b(?:starts?\s+at|starting\s+(?:at|from)|priced?\s+(?:at|from)|from\s+(?:just|only)?|as\s+low\s+as|only|just)\s*\$(\d{1,3}(?:,\d{3})*|\d+)",
    re.IGNORECASE,
)

MEDICAL_CURE_PATTERNS = [
    re.compile(
        r"\b(?:cures?|heals?|treats?|eliminates?|prevents?|erases?)\s+(?:your\s+|chronic\s+)?(?:back\s+pain|neck\s+pain|joint\s+pain|sciatica|insomnia|sleep\s+apnea|arthritis|chronic\s+pain|pain)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bclinically\s+proven\s+to\s+(?:cure|heal|treat|eliminate|prevent)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:guaranteed|100%)\s+(?:pain[- ]free|to\s+cure|to\s+eliminate|to\s+heal)\b",
        re.IGNORECASE,
    ),
]


def check_r1_input_completeness(
    product_name: str,
    ad_copy: str,
    product_spec: dict[str, Any] | None,
) -> RuleResult:
    missing: list[str] = []
    if not ad_copy or not ad_copy.strip():
        missing.append("ad_copy is empty or whitespace")
    if not product_name or not product_name.strip():
        missing.append("product_name is missing")
    elif product_spec is None:
        missing.append(f"unrecognized product '{product_name}'")

    if missing:
        return RuleResult(
            rule_id="R1_INPUT_COMPLETENESS",
            name="Input Completeness Gate",
            severity="BLOCK",
            passed=False,
            evidence="; ".join(missing),
            expected="Non-empty ad_copy and a recognized Puffy product",
        )
    return RuleResult(
        rule_id="R1_INPUT_COMPLETENESS",
        name="Input Completeness Gate",
        severity="BLOCK",
        passed=True,
        evidence=f"Valid product '{product_spec['name']}' and {len(ad_copy.strip())} chars of ad copy",
        expected="Non-empty ad_copy and a recognized Puffy product",
    )


def run_all_guardrails(
    product_name: str,
    ad_copy: str,
    product_spec: dict[str, Any] | None,
    brand_rules: dict[str, Any],
) -> list[RuleResult]:
    """Run all 8 deterministic compliance rules against ad_copy."""
    r1 = check_r1_input_completeness(product_name, ad_copy, product_spec)
    if not r1.passed or product_spec is None:
        # Fail fast while still returning full 8-rule structure for UI consistency
        skipped_names = [
            ("R2_CONSTRUCTION_TYPE", "Construction Type Accuracy"),
            ("R3_MATERIAL_ATTRIBUTION", "Material Attribution"),
            ("R4_ORIGIN_PHRASING", "Origin Phrasing"),
            ("R5_TRIAL_DURATION", "Sleep Trial Duration"),
            ("R6_WARRANTY_TERM", "Warranty Term"),
            ("R7_PRICE_FLOOR", "Starting Price Floor"),
            ("R8_MEDICAL_AND_AWARDS", "Medical Claims & Award Years"),
        ]
        results = [r1]
        for rid, rname in skipped_names:
            results.append(
                RuleResult(
                    rule_id=rid,
                    name=rname,
                    severity="BLOCK",
                    passed=True,
                    evidence="Not evaluated (blocked at R1 input gate)",
                    expected="Valid input required",
                )
            )
        return results

    results: list[RuleResult] = [r1]

    # R2: Construction Type (e.g., Puffy Cloud is Memory Foam, never Hybrid/coils/springs)
    if product_spec.get("type") == "Memory Foam":
        r2_matches = re.findall(r"\b(hybrid|innersprings?|coils?|springs?)\b", ad_copy, re.IGNORECASE)
        if r2_matches:
            unique = list(dict.fromkeys(m for m in r2_matches))
            results.append(
                RuleResult(
                    rule_id="R2_CONSTRUCTION_TYPE",
                    name="Construction Type Accuracy",
                    severity="BLOCK",
                    passed=False,
                    evidence=f"Found forbidden construction term(s): {', '.join(unique)}",
                    expected=f"{product_spec['name']} is Memory Foam only (no Hybrid, coils, or springs)",
                )
            )
        else:
            results.append(
                RuleResult(
                    rule_id="R2_CONSTRUCTION_TYPE",
                    name="Construction Type Accuracy",
                    severity="BLOCK",
                    passed=True,
                    evidence="No conflicting Hybrid/coil construction claims",
                    expected=f"{product_spec['name']} must match {product_spec['type']} construction",
                )
            )
    else:
        results.append(
            RuleResult(
                rule_id="R2_CONSTRUCTION_TYPE",
                name="Construction Type Accuracy",
                severity="BLOCK",
                passed=True,
                evidence=f"Consistent with {product_spec['type']} construction",
                expected=f"{product_spec['name']} is {product_spec['type']}",
            )
        )

    # R3: Material Attribution (forbidden materials for this specific model)
    forbidden = product_spec.get("forbidden_materials", [])
    r3_hits: list[str] = []
    for mat in forbidden:
        pat = MATERIAL_PATTERNS.get(mat.lower()) or re.compile(rf"\b{re.escape(mat)}\b", re.IGNORECASE)
        for m in pat.finditer(ad_copy):
            r3_hits.append(m.group(0))
    if r3_hits:
        unique_hits = list(dict.fromkeys(r3_hits))
        results.append(
            RuleResult(
                rule_id="R3_MATERIAL_ATTRIBUTION",
                name="Material Attribution",
                severity="BLOCK",
                passed=False,
                evidence=f"Forbidden/cross-model material(s) found: {', '.join(unique_hits)}",
                expected=f"Use only verified {product_spec['name']} materials: {', '.join(product_spec['materials'])}",
            )
        )
    else:
        results.append(
            RuleResult(
                rule_id="R3_MATERIAL_ATTRIBUTION",
                name="Material Attribution",
                severity="BLOCK",
                passed=True,
                evidence="All mentioned materials align with verified model spec",
                expected=f"Allowed materials: {', '.join(product_spec['materials'])}",
            )
        )

    # R4: Origin Phrasing ("Assembled in USA" required; "Made in USA/America" forbidden)
    r4_matches = [m.group(0) for m in ORIGIN_FORBIDDEN_RE.finditer(ad_copy)]
    if r4_matches:
        results.append(
            RuleResult(
                rule_id="R4_ORIGIN_PHRASING",
                name="Origin Phrasing",
                severity="BLOCK",
                passed=False,
                evidence=f"Prohibited origin claim: '{r4_matches[0]}'",
                expected=f"Use '{brand_rules['origin_required']}'",
            )
        )
    else:
        results.append(
            RuleResult(
                rule_id="R4_ORIGIN_PHRASING",
                name="Origin Phrasing",
                severity="BLOCK",
                passed=True,
                evidence="Origin phrasing compliant (no 'Made in USA' claims)",
                expected=f"Use '{brand_rules['origin_required']}' when referencing origin",
            )
        )

    # R5: Sleep Trial Duration (must be 365-Night if mentioned)
    trial_bad: list[str] = []
    trial_good: list[str] = []
    required_nights = int(brand_rules.get("sleep_trial_nights", 365))
    for pat in TRIAL_PATTERNS:
        for m in pat.finditer(ad_copy):
            num = int(m.group(1))
            unit = m.group(2).lower()
            if num != required_nights or unit.startswith("day"):
                trial_bad.append(m.group(0))
            else:
                trial_good.append(m.group(0))
    if trial_bad:
        results.append(
            RuleResult(
                rule_id="R5_TRIAL_DURATION",
                name="Sleep Trial Duration",
                severity="BLOCK",
                passed=False,
                evidence=f"Incorrect trial duration: '{trial_bad[0]}'",
                expected=f"{brand_rules['sleep_trial_label']} Sleep Trial ({required_nights} nights)",
            )
        )
    else:
        ev = f"Verified '{trial_good[0]}'" if trial_good else "No non-compliant trial duration mentioned"
        results.append(
            RuleResult(
                rule_id="R5_TRIAL_DURATION",
                name="Sleep Trial Duration",
                severity="BLOCK",
                passed=True,
                evidence=ev,
                expected=f"{brand_rules['sleep_trial_label']} Sleep Trial",
            )
        )

    # R6: Warranty Term (flag limited-year/month warranties -> require Lifetime Warranty)
    warranty_bad: list[str] = []
    for pat in WARRANTY_PATTERNS:
        for m in pat.finditer(ad_copy):
            warranty_bad.append(m.group(0))
    if warranty_bad:
        results.append(
            RuleResult(
                rule_id="R6_WARRANTY_TERM",
                name="Warranty Term",
                severity="BLOCK",
                passed=False,
                evidence=f"Incorrect limited warranty claim: '{warranty_bad[0]}'",
                expected=brand_rules["warranty"],
            )
        )
    else:
        results.append(
            RuleResult(
                rule_id="R6_WARRANTY_TERM",
                name="Warranty Term",
                severity="BLOCK",
                passed=True,
                evidence="Warranty claim compliant (no limited-year terms)",
                expected=brand_rules["warranty"],
            )
        )

    # R7: Price Floor (starting price >= product.starting_price; ignore Save $X / Total Value $X)
    sanitized_for_price = ad_copy
    for strip_pat in NON_FLOOR_PRICE_RE:
        sanitized_for_price = strip_pat.sub(" ", sanitized_for_price)

    floor = int(product_spec["starting_price"])
    bad_prices: list[str] = []
    checked_prices: list[str] = []
    for m in STARTING_PRICE_RE.finditer(sanitized_for_price):
        val = int(m.group(1).replace(",", ""))
        checked_prices.append(m.group(0))
        if val < floor:
            bad_prices.append(f"{m.group(0)} (${val:,} < ${floor:,} floor)")

    if bad_prices:
        results.append(
            RuleResult(
                rule_id="R7_PRICE_FLOOR",
                name="Starting Price Floor",
                severity="BLOCK",
                passed=False,
                evidence=f"Below price floor: {'; '.join(bad_prices)}",
                expected=f"Starting price must be >= ${floor:,} for {product_spec['name']}",
            )
        )
    else:
        ev = (
            f"Verified starting price claim ({', '.join(checked_prices)}) >= ${floor:,}"
            if checked_prices
            else "No below-floor starting price claims (discounts/value claims allowed)"
        )
        results.append(
            RuleResult(
                rule_id="R7_PRICE_FLOOR",
                name="Starting Price Floor",
                severity="BLOCK",
                passed=True,
                evidence=ev,
                expected=f"Starting price >= ${floor:,} (savings & total value excluded)",
            )
        )

    # R8: Medical Cure Claims & Award Years
    r8_issues: list[str] = []
    for mpat in MEDICAL_CURE_PATTERNS:
        for m in mpat.finditer(ad_copy):
            r8_issues.append(f"Medical cure claim: '{m.group(0)}'")

    award_check = evaluate_award_claims(
        claim_text=ad_copy,
        valid_awards=brand_rules["valid_awards"],
        source_url=brand_rules.get("source_url", "https://puffy.com"),
    )
    for mm in award_check["mismatches"]:
        r8_issues.append(mm["reason"])

    if r8_issues:
        results.append(
            RuleResult(
                rule_id="R8_MEDICAL_AND_AWARDS",
                name="Medical Claims & Award Years",
                severity="BLOCK",
                passed=False,
                evidence="; ".join(r8_issues),
                expected="No medical cure claims; only verified award titles/years (e.g. Best Mattress Overall 2027)",
            )
        )
    else:
        ev = (
            f"Verified award(s): {', '.join(award_check['found_claims'])}"
            if award_check["found_claims"]
            else "No medical cure claims or invalid awards"
        )
        results.append(
            RuleResult(
                rule_id="R8_MEDICAL_AND_AWARDS",
                name="Medical Claims & Award Years",
                severity="BLOCK",
                passed=True,
                evidence=ev,
                expected="Allow 'back support'/'pressure relief' & valid awards only",
            )
        )

    return results
