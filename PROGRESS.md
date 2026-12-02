# Puffy AdGuard — Autonomous Build, Test & Deploy Progress

> **ACTION REQUIRED FOR DNS HANDOFF (`puffyai.duckdns.org`):**
> * **Existing AWS Free Tier EC2 Public IP:** **`13.62.51.232`**
> * **AWS Instance:** `i-02ebb767c08c8d155` (`t3.micro`, region `eu-north-1`, Security Group `sg-037265bd60b3c1ca3`)
> * **Current DNS Status:** `puffyai.duckdns.org` currently resolves to `196.153.25.110`. Please update DuckDNS for `puffyai` to **`13.62.51.232`** ($0 incremental AWS cost — reusing existing instance alongside SocialFeed & Sentinel).

---

## Phase Status Tracker

- [x] **Phase 0: Environment, Secret Hygiene & Discovery**
  - Created `.gitignore` excluding `.env`, spec files, `.venv/`, `node_modules/`, `remotion/out/`, `remotion/public/clips/`, `*.tfstate*`.
  - Created `.env` (gitignored) and `.env.example`.
  - Verified active Groq models (`qwen/qwen3.8-27b` @ 388ms primary, `openai/gpt-oss-120b` fallback).
  - Discovered existing Free Tier EC2 IP `13.62.51.232` (`i-02ebb767c08c8d155`, 908MB RAM + 2GB swap, 2.6GB disk free, port `8091` available).
  - Created Python 3.12 `.venv` and installed `requirements.txt`.
- [x] **Phase 1: Verified Source-of-Truth Data (`data/puffy_rules.json`)**
  - Populated all 5 Puffy mattresses (`Puffy Cloud`, `Puffy Lux Hybrid`, `Puffy Royal Hybrid`, `Puffy Monarch Hybrid`, `Puffy Legacy Hybrid`), global rules (`Assembled in USA`, `365-Night`, `Lifetime Warranty`, `Free Shipping & Returns`, 4 valid awards), and 3 verbatim demo scenarios with `source_url: "https://puffy.com"`.
- [x] **Phase 2: Schemas, Custom Local MCP Server & 8 Deterministic Guardrails**
  - Created Pydantic v2 models in `backend/schemas.py`.
  - Built genuine local FastMCP server (`backend/mcp_server.py`) exposing `list_products`, `get_product_spec`, `get_brand_rules`, and `check_award_claim` with `source_url: "https://puffy.com"` and `invoke_mcp_tool` dispatch.
  - Implemented all 8 deterministic guardrails (`R1`–`R8`) in `backend/guardrails.py` with explicit exclusions for `"Save $1,400"`, `"Total Value $2,149"`, `"back support"`, `"pressure relief"`, and `"Best Mattress for Back Pain 2027"`.
- [x] **Phase 3: Model-Agnostic LLM Client, Workflow Engine & FastAPI Backend**
  - Created model-agnostic `ModelAgnosticLLMClient` (`backend/llm_client.py`) with `<think>`/fence stripping and automatic fallback (`qwen/qwen3.8-27b` -> `openai/gpt-oss-120b`).
  - Implemented traceable 6-step pipeline (`backend/workflow.py`) with fail-fast input gate, MCP retrieval, 8-rule pre-check, Groq critique/rewrite, post-rewrite re-verification + 1 retry failure containment, and Mock Asana handoff.
  - Built FastAPI app (`backend/main.py`) with `/api/health`, `/api/products`, `/api/scenarios`, `/api/qa/run`, `/api/qa/decision`, `/api/evals/run`, and SPA static serving.
- [x] **Phase 4: Unit Tests & 18-Case Evaluation Suite (Release Gate)**
  - Created 18-case benchmark (`backend/evals/dataset.json` + `run_eval.py`): 9 violations, 6 compliant lookalikes, 3 edge cases.
  - `pytest backend/tests/ -v`: **10/10 passed** (including genuine MCP stdio protocol handshake).
  - `python backend/evals/run_eval.py`: **18/18 passed | 100.0% Recall | 0 Missed Violations | 0 False Alarms (0.0%) | RELEASE GATE: PASS**.
- [x] **Phase 5: Frontend Executive SaaS UI (`frontend/`)**
  - Built Vite + React + TypeScript + Tailwind v4 UI with 3 tabs (`Live Ad QA & Trace`, `Evaluation Suite (18 Cases)`, `Effort & ROI Model`).
  - `npm run build` (`tsc -b && vite build`) succeeded with 0 errors.
- [x] **Phase 6: Containerization & Mandatory Local Testing (`pytest`, Eval, Playwright MCP)**
  - Created multi-stage `Dockerfile` (`node:20-alpine` + `python:3.12-slim`), `.dockerignore`, and `docker-compose.yml` (`127.0.0.1:8091`, `mem_limit: 384m`).
  - Verified live local app via **Playwright MCP** at `1920x1080`:
    - 0 console errors, 0 failed network requests (`>= 400`), all API calls `200 OK`.
    - Scenario A: `BLOCKED` (7 rules) -> Groq `qwen/qwen3.8-27b` rewrite -> `Post-Rewrite Guardrail Check: PASSED` -> 6 trace steps -> Mock Asana JSON verified.
    - Scenario B: `BLOCKED` (2 rules: cashmere/alpaca + 2026 award) -> fixed & verified.
    - Scenario C: `READY FOR APPROVAL` (0 violations, 0 false alarms).
    - Tab 2: `18/18 PASS`, `0` missed, `0` false alarms.
    - Tab 3: Live sliders updated `47.2% (MET)` -> `-33.3% (MISSED)`.
- [x] **Phase 7: Remotion Live Interactive Demo Video (`demo/puffy-adguard-demo.mp4`)**
  - Generated 5 natural neural voiceover MP3s (`en-US-BrianNeural`, `+24%` pace) and frame-accurate `remotion/src/audioTimings.json`.
  - Recorded 3 live `1920x1080` interactive Playwright clips (`clip_scenario_a.mp4`, `clip_scenario_c.mp4`, `clip_eval_and_roi.mp4`) at `-crf 15` against the running app.
  - Rendered `demo/puffy-adguard-demo.mp4`: **`1920x1080` · `30 fps` · `66.03s` (`1979 frames`) · `16.16 MB` (`1958 kbps`) · `h264 + aac`**.
  - Visually inspected extracted PNG frames (intro, Scenario A, Eval Suite, ROI Model, outro) confirming razor-sharp text and `https://puffyai.duckdns.org` branding.
- [x] **Phase 8: Terraform (`$0` Audit), Documentation (`README.md`) & CI/CD Workflow**
  - Verified `infra/terraform/` contains `0` `resource` blocks (strictly read-only `data` sources referencing existing Free Tier `i-02ebb767c08c8d155` / `13.62.51.232` / `sg-037265bd60b3c1ca3`), `terraform fmt -check` passed, and CI enforces `terraform init -backend=false && terraform validate` + zero-resource guard.
  - Created `README.md` and `.github/workflows/ci-cd.yml` (`ci` + `terraform-audit` + `cd` SSH deploy).
- [x] **Phase 9: GitHub Repo, Zero-Cost AWS EC2 Deploy, CI/CD Verification & Live Check**
  - Secret hygiene scan passed (`0` Groq key leaks, `.env` and spec files gitignored).
  - Created public GitHub repository [`https://github.com/yousifsamirjbour-lgtm/puffy-adguard`](https://github.com/yousifsamirjbour-lgtm/puffy-adguard), set Actions secrets (`GROQ_API_KEY`, `EC2_HOST`, `EC2_USER`, `EC2_SSH_KEY`), and pushed `main`.
  - Deployed `puffy-adguard` Docker container (`mem_limit: 384m`, `127.0.0.1:8091`) on existing Free Tier EC2 (`13.62.51.232`), configured Nginx `/etc/nginx/sites-available/puffyai.duckdns.org`, and verified `HTTP 200 OK` via `Host: puffyai.duckdns.org`.
  - GitHub Actions CI/CD (`46929947493`): **ALL 3 JOBS GREEN** (`Terraform $0 Cost & Read-Only Data Audit`, `Backend Tests, 18-Case Eval Gate & Frontend Build`, `Zero-Cost Deploy to Existing AWS EC2`).
  - Verified existing apps remain healthy (`SocialFeed`: `200`, `Sentinel`: `200`, `ajaia-docs`: healthy, `5.5 GB` disk free on EC2).
  - Verified live AWS EC2 container via Playwright MCP (`Scenario A` -> `BLOCKED` + `Post-Rewrite Guardrail Check: PASSED`; `Eval Suite` -> `PASS (18/18)`; 0 console errors).

---

## Final Executive Summary (Step 9.4)

1. **AWS EC2 Public IP:** **`13.62.51.232`** (existing Free Tier instance `i-02ebb767c08c8d155`, `eu-north-1`).
   * *DNS / HTTPS Handoff:* `puffyai.duckdns.org` currently still resolves to `196.153.25.110`. Once you update DuckDNS to **`13.62.51.232`**, enable free Let's Encrypt HTTPS with this single command:
     ```bash
     ssh joupro "sudo certbot --nginx -d puffyai.duckdns.org --non-interactive --agree-tos --redirect"
     ```
2. **Live URL:** `https://puffyai.duckdns.org` (HTTP reverse proxy on `13.62.51.232:80` already verified `200 OK` via `Host: puffyai.duckdns.org`).
3. **GitHub Repository URL:** [`https://github.com/yousifsamirjbour-lgtm/puffy-adguard`](https://github.com/yousifsamirjbour-lgtm/puffy-adguard)
4. **Final Demo Video Path:** `demo/puffy-adguard-demo.mp4` (`1920x1080`, `30 fps`, `66.03s` / `1979` frames, `16.16 MB`, `h264 + aac`, `en-US-BrianNeural` voiceover).
5. **Eval Results:** **`18/18 passed`** · **`100.0%` Recall** · **`0` Missed Violations** · **`0` False Alarms (`0.0%`)** · **`RELEASE GATE: PASS`** (plus **`10/10` pytest** passing).
6. **AWS Cost Audit Confirmation:** **`$0` incremental cost** — Terraform uses read-only `data` sources (`0` billable resources), reuses existing `t3.micro` EC2 `i-02ebb767c08c8d155`, and `SocialFeed`, `Sentinel`, and `ajaia-docs` remain healthy (`200 OK`).
