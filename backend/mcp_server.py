import json
import re
from pathlib import Path
from typing import Any

try:
    from mcp.server.mcpserver import MCPServer as _MCPServer
except ImportError:  # pragma: no cover - fallback for mcp < 2.0
    from mcp.server.fastmcp import FastMCP as _MCPServer

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "puffy_rules.json"

mcp = _MCPServer("puffy-adguard-specs")


def load_rules_data() -> dict[str, Any]:
    with DATA_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def evaluate_award_claims(claim_text: str, valid_awards: list[str], source_url: str) -> dict[str, Any]:
    """Check award claims with years against verified valid_awards."""
    if not claim_text or not claim_text.strip():
        return {
            "found_claims": [],
            "valid": True,
            "mismatches": [],
            "valid_awards": valid_awards,
            "source_url": source_url,
        }

    pattern = re.compile(r"\b(Best\s+(?:[A-Za-z0-9-]+\s+){1,6}?20\d{2})\b", re.IGNORECASE)
    found_claims = [re.sub(r"\s+", " ", m.group(1)).strip() for m in pattern.finditer(claim_text)]

    valid_lookup = {award.lower(): award for award in valid_awards}
    # Map base title (without year) -> canonical award
    base_to_canonical = {
        re.sub(r"\s+20\d{2}$", "", award).lower(): award for award in valid_awards
    }

    mismatches: list[dict[str, str]] = []
    for claim in found_claims:
        normalized = claim.lower()
        if normalized in valid_lookup:
            continue
        base_title = re.sub(r"\s+20\d{2}$", "", normalized).strip()
        if base_title in base_to_canonical:
            mismatches.append(
                {
                    "claimed": claim,
                    "expected": base_to_canonical[base_title],
                    "reason": f"Award year/title mismatch: '{claim}' should be '{base_to_canonical[base_title]}'",
                }
            )
        else:
            mismatches.append(
                {
                    "claimed": claim,
                    "expected": ", ".join(valid_awards),
                    "reason": f"Unverified award claim '{claim}' not in approved puffy.com awards list",
                }
            )

    return {
        "found_claims": found_claims,
        "valid": len(mismatches) == 0,
        "mismatches": mismatches,
        "valid_awards": valid_awards,
        "source_url": source_url,
    }


@mcp.tool()
def list_products() -> dict[str, Any]:
    """List all verified Puffy mattress products and source attribution."""
    data = load_rules_data()
    return {
        "products": [
            {
                "name": p["name"],
                "type": p["type"],
                "starting_price": p["starting_price"],
                "total_value": p["total_value"],
                "feel": p["feel"],
                "source_url": p.get("source_url", data["source_url"]),
            }
            for p in data["products"]
        ],
        "source_url": data["source_url"],
    }


@mcp.tool()
def get_product_spec(product_name: str) -> dict[str, Any]:
    """Fetch verified product specifications and forbidden materials for a Puffy mattress."""
    data = load_rules_data()
    target = (product_name or "").strip().lower()
    for product in data["products"]:
        if product["name"].lower() == target:
            return {
                "found": True,
                "product": product,
                "source_url": product.get("source_url", data["source_url"]),
            }
    return {
        "found": False,
        "product": None,
        "valid_products": [p["name"] for p in data["products"]],
        "source_url": data["source_url"],
    }


@mcp.tool()
def get_brand_rules() -> dict[str, Any]:
    """Fetch global Puffy compliance rules (origin, sleep trial, warranty, shipping, valid awards)."""
    data = load_rules_data()
    return {
        "global_rules": data["global_rules"],
        "data_disclaimer": data.get("data_disclaimer", ""),
        "source_url": data["source_url"],
    }


@mcp.tool()
def check_award_claim(claim_text: str) -> dict[str, Any]:
    """Validate any award titles and years in ad copy against approved Puffy awards."""
    data = load_rules_data()
    return evaluate_award_claims(
        claim_text=claim_text,
        valid_awards=data["global_rules"]["valid_awards"],
        source_url=data["source_url"],
    )


async def invoke_mcp_tool(tool_name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    """Invoke a registered tool directly through the MCP server dispatch layer."""
    result = await mcp.call_tool(tool_name, arguments or {})
    # mcp 2.x CallToolResult
    structured = getattr(result, "structured_content", None) or getattr(result, "structuredContent", None)
    if isinstance(structured, dict):
        return structured
    content_attr = getattr(result, "content", None)
    if isinstance(content_attr, list) and content_attr:
        text = getattr(content_attr[0], "text", None)
        if isinstance(text, str):
            return json.loads(text)
    # mcp 1.x FastMCP tuple / list return
    if isinstance(result, tuple) and len(result) == 2 and isinstance(result[1], dict):
        return result[1]
    content_list = result[0] if isinstance(result, tuple) else result
    if isinstance(content_list, list) and content_list:
        first = content_list[0]
        text = getattr(first, "text", None)
        if isinstance(text, str):
            return json.loads(text)
    if isinstance(result, dict):
        return result
    raise ValueError(f"Unexpected MCP tool return shape for {tool_name}: {type(result)}")


if __name__ == "__main__":
    mcp.run()
