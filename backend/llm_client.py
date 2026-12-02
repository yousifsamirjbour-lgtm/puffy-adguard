import json
import os
import re
from typing import Any

import httpx
from dotenv import load_dotenv

from backend.schemas import LLMRewriteOutput, RuleResult

load_dotenv()


class LLMClientError(RuntimeError):
    """Raised when the configured LLM provider fails after fallback attempts."""


def _strip_think_and_fences(raw_text: str) -> str:
    cleaned = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        return fence_match.group(1).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        return cleaned[start : end + 1]
    return cleaned


class ModelAgnosticLLMClient:
    """Model-agnostic OpenAI-compatible JSON chat client (default: Groq)."""

    def __init__(self) -> None:
        self.provider = os.getenv("LLM_PROVIDER", "groq")
        self.model = os.getenv("LLM_MODEL", "qwen/qwen3.8-27b")
        self.fallback_model = os.getenv("LLM_FALLBACK_MODEL", "openai/gpt-oss-120b")
        self.base_url = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
        self.api_key = os.getenv("GROQ_API_KEY") or os.getenv("LLM_API_KEY", "")

    def status_summary(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model": self.model,
            "fallback_model": self.fallback_model,
            "configured": bool(self.api_key),
        }

    async def _call_chat_completion(
        self, model_name: str, messages: list[dict[str, str]]
    ) -> dict[str, Any]:
        if not self.api_key:
            raise LLMClientError("Missing GROQ_API_KEY / LLM_API_KEY in environment.")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model_name,
            "messages": messages,
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
            "max_tokens": 900,
        }
        async with httpx.AsyncClient(timeout=35.0) as client:
            resp = await client.post(
                f"{self.base_url}/chat/completions", headers=headers, json=payload
            )
            if resp.status_code >= 400:
                raise LLMClientError(
                    f"Provider {self.provider} ({model_name}) returned HTTP {resp.status_code}: {resp.text[:300]}"
                )
            data = resp.json()
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(_strip_think_and_fences(content))
        return parsed

    async def generate_critique_and_rewrite(
        self,
        product_spec: dict[str, Any],
        brand_rules: dict[str, Any],
        ad_copy: str,
        pre_results: list[RuleResult],
        retry_feedback: list[RuleResult] | None = None,
    ) -> tuple[LLMRewriteOutput, str]:
        """Generate structured critique + compliant rewrite. Returns (output, model_used)."""
        failed_rules = [r for r in pre_results if not r.passed]
        failed_summary = (
            "\n".join(
                f"- {r.rule_id} ({r.name}): evidence={r.evidence} | expected={r.expected}"
                for r in failed_rules
            )
            if failed_rules
            else "NONE — all 8 deterministic guardrails passed."
        )

        retry_block = ""
        if retry_feedback:
            retry_lines = "\n".join(
                f"- {r.rule_id}: {r.evidence} -> MUST satisfy: {r.expected}"
                for r in retry_feedback
                if not r.passed
            )
            retry_block = (
                "\n\nCRITICAL RETRY FEEDBACK (your previous rewrite failed these deterministic checks):\n"
                f"{retry_lines}\nFix every single item above strictly."
            )

        system_prompt = (
            "You are Puffy AdGuard, an internal Creative QA & Compliance assistant.\n"
            "Return ONLY valid JSON matching this exact schema:\n"
            '{"tone_critique": string, "risk_summary": string, "compliant_rewrite": string, "changes_made": [string]}\n\n'
            "STRICT COMPLIANCE RULES:\n"
            "1. Use ONLY verified product specs and global brand rules provided below.\n"
            "2. NEVER include any forbidden material for the selected product.\n"
            "3. NEVER describe Puffy Cloud as a Hybrid or having coils/springs.\n"
            "4. NEVER write 'Made in USA' / 'Made in the USA' / 'Made in America' — always use 'Assembled in USA'.\n"
            "5. If mentioning a sleep trial, use ONLY '365-Night Sleep Trial'.\n"
            "6. If mentioning warranty, use ONLY 'Lifetime Warranty' (never 10-year/15-year/etc.).\n"
            "7. If mentioning a starting price, it MUST be >= product.starting_price.\n"
            "8. NEVER make medical cure claims (e.g., cures back pain, eliminates insomnia). Use safe phrasing like 'back support' or 'pressure relief'.\n"
            "9. If mentioning awards, use ONLY exact strings from valid_awards (matching the exact year).\n"
            "10. If 0 deterministic guardrails failed, confirm compliance in tone_critique/risk_summary and keep compliant_rewrite clean and faithful without altering any verified facts."
        )

        user_prompt = (
            f"VERIFIED PRODUCT SPEC (source: {product_spec.get('source_url', 'https://puffy.com')}):\n"
            f"{json.dumps(product_spec, indent=2)}\n\n"
            f"VERIFIED BRAND RULES:\n"
            f"{json.dumps(brand_rules, indent=2)}\n\n"
            f"DRAFT AD COPY:\n{ad_copy}\n\n"
            f"PRE-LLM DETERMINISTIC GUARDRAIL FAILURES:\n{failed_summary}"
            f"{retry_block}"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        models_to_try = [self.model]
        if self.fallback_model and self.fallback_model != self.model:
            models_to_try.append(self.fallback_model)

        last_err: Exception | None = None
        for idx, candidate in enumerate(models_to_try):
            try:
                parsed = await self._call_chat_completion(candidate, messages)
                output = LLMRewriteOutput(
                    tone_critique=str(parsed.get("tone_critique", "")).strip() or "Compliance check completed.",
                    risk_summary=str(parsed.get("risk_summary", "")).strip() or "No compliance risks detected.",
                    compliant_rewrite=str(parsed.get("compliant_rewrite", ad_copy)).strip(),
                    changes_made=[str(c) for c in parsed.get("changes_made", [])],
                )
                return output, candidate
            except Exception as exc:
                last_err = exc
                if idx < len(models_to_try) - 1:
                    continue
        raise LLMClientError(f"All configured models failed: {last_err}")
