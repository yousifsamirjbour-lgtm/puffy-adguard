from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.evals.run_eval import run_eval_suite
from backend.llm_client import LLMClientError, ModelAgnosticLLMClient
from backend.mcp_server import invoke_mcp_tool, load_rules_data
from backend.schemas import (
    DecisionRequest,
    EvalSuiteResponse,
    MockAsanaPayload,
    QARunRequest,
    QARunResponse,
)
from backend.workflow import create_mock_asana_handoff, run_qa_workflow

load_dotenv()

app = FastAPI(
    title="Puffy AdGuard",
    description="Internal Creative QA & Compliance Workflow",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://puffyai.duckdns.org",
        "http://puffyai.duckdns.org",
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict[str, Any]:
    client = ModelAgnosticLLMClient()
    return {
        "status": "ok",
        "service": "puffy-adguard",
        "llm": client.status_summary(),
        "source_url": "https://puffy.com",
    }


@app.get("/api/products")
async def get_products() -> dict[str, Any]:
    return await invoke_mcp_tool("list_products", {})


@app.get("/api/scenarios")
async def get_scenarios() -> dict[str, Any]:
    data = load_rules_data()
    return {
        "scenarios": data.get("scenarios", []),
        "data_disclaimer": data.get("data_disclaimer", ""),
        "source_url": data.get("source_url", "https://puffy.com"),
    }


@app.post("/api/qa/run", response_model=QARunResponse)
async def qa_run(req: QARunRequest) -> QARunResponse:
    try:
        return await run_qa_workflow(req)
    except LLMClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Workflow execution failed: {exc}") from exc


@app.post("/api/qa/decision", response_model=MockAsanaPayload)
async def qa_decision(req: DecisionRequest) -> MockAsanaPayload:
    try:
        return create_mock_asana_handoff(req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/evals/run", response_model=EvalSuiteResponse)
async def evals_run() -> EvalSuiteResponse:
    return run_eval_suite()


# Serve compiled React frontend if present (Docker / production single-container mode)
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str) -> FileResponse:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
