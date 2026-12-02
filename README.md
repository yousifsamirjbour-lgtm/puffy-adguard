# Puffy AdGuard

**Internal Creative QA & Compliance Workflow** — verifying Puffy mattress ad copy against verified product specifications and brand rules via a local **Model Context Protocol (MCP)** server, **8 deterministic guardrails**, **Groq LLM critique & rewrite**, **post-rewrite deterministic re-verification**, and a **human approval gate (Mock Asana handoff)**.

* **Live URL:** `https://puffyai.duckdns.org`
* **Demo Video:** [`demo/puffy-adguard-demo.mp4`](demo/puffy-adguard-demo.mp4)
* **Source Data Disclaimer:** Rules & specs in [`data/puffy_rules.json`](data/puffy_rules.json) are derived from public `puffy.com` data — ready to swap with internal guidelines.

---

## Architecture & Pipeline

```text
Draft Ad Copy + Product
   │
   ▼
1. Input Completeness Gate (R1 — fail fast before MCP/LLM)
   │
   ▼
2. Local MCP Server (`backend/mcp_server.py`)
   ├─ list_products()
   ├─ get_product_spec(product_name)
   ├─ get_brand_rules()
   └─ check_award_claim(claim_text)
   │
   ▼
3. Pre-LLM Deterministic Guardrails (8 Rules: R1–R8)
   │
   ▼
4. Model-Agnostic LLM Critique & Compliant Rewrite (`backend/llm_client.py`)
   │
   ▼
5. Post-Rewrite Deterministic Re-Verification (1 targeted retry + failure containment)
   │
   ▼
6. Human Approval Gate -> Mock Asana Handoff JSON (`Puffy Creative QA [MOCK]`)
```

---

## Deterministic Guardrails (`backend/guardrails.py`)

| Rule ID | Check | Behavior |
|---|---|---|
| `R1_INPUT_COMPLETENESS` | Non-empty copy & recognized product | Blocks empty copy or unknown models (e.g. `Puffy Ultra`) |
| `R2_CONSTRUCTION_TYPE` | Construction type accuracy | Blocks calling `Puffy Cloud` a `Hybrid`, `coils`, or `springs` |
| `R3_MATERIAL_ATTRIBUTION` | Cross-model / forbidden materials | Blocks wrong-tier materials (e.g. cashmere/alpaca on Lux, coils on Cloud) |
| `R4_ORIGIN_PHRASING` | Origin claim phrasing | Flags `Made in USA` / `Made in America` -> requires `Assembled in USA` |
| `R5_TRIAL_DURATION` | Sleep trial duration | Flags any non-`365-Night` trial (e.g. `100-night`, `101-night`, `30-day`) |
| `R6_WARRANTY_TERM` | Warranty duration | Flags limited-year warranties (e.g. `10-year`, `25-year`) -> requires `Lifetime Warranty` |
| `R7_PRICE_FLOOR` | Starting price floor | Ensures starting prices `>= product.starting_price` without false-alarming on `Save $1,400` or `Total Value $2,149` |
| `R8_MEDICAL_AND_AWARDS` | Medical cure claims & award years | Blocks medical cure claims (`cures back pain`) & wrong award years (`2026` vs `2027`) while allowing `back support` & `Best Mattress for Back Pain 2027` |

---

## Quickstart (Local Development)

```bash
cp .env.example .env
# Add your GROQ_API_KEY to .env

# Backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest backend/tests/ -v
python backend/evals/run_eval.py
uvicorn backend.main:app --reload --port 8091

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

---

## 18-Case Evaluation Release Gate

* **Dataset:** [`backend/evals/dataset.json`](backend/evals/dataset.json) (9 violation cases, 6 compliant lookalike cases, 3 edge cases)
* **Runner:** `python backend/evals/run_eval.py`
* **Results:** **18/18 passed** · **0 Missed Violations** · **0 False Alarms (0.0%)** · **RELEASE GATE: PASS**

---

## Zero-Cost AWS Deployment (`$0` Incremental Cost)

* Containerized via multi-stage [`Dockerfile`](Dockerfile) (`mem_limit: 384m` in [`docker-compose.yml`](docker-compose.yml)).
* Reuses existing AWS Free Tier EC2 (`i-02ebb767c08c8d155`, `eu-north-1`) behind Nginx reverse proxy (`puffyai.duckdns.org` -> `127.0.0.1:8091`).
* [`infra/terraform/`](infra/terraform/main.tf) uses read-only `data` sources only (`0` billable resources provisioned).
