from __future__ import annotations
from fastapi import FastAPI, UploadFile, File, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.encoders import jsonable_encoder
from fastapi.staticfiles import StaticFiles
import pandas as pd
from pathlib import Path
from typing import Optional
from safety_analyst.pipeline import analyze_hepatic

BASE = Path(__file__).parent
STATIC = BASE / "static"
RULES = BASE / "rules" / "hepatic.yaml"

app = FastAPI(title="Safety Analyst — Hepatotoxicity")
app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")

@app.get("/", response_class=HTMLResponse)
def index():
    return (STATIC / "index.html").read_text(encoding="utf-8")

@app.post("/api/analyze/hepatic")
async def api_analyze_hepatic(labs: UploadFile = File(...), exposure: Optional[UploadFile] = File(None)):
    labs_bytes = await labs.read()
    labs_df = pd.read_csv(pd.io.common.BytesIO(labs_bytes))

    exp_df = None
    if exposure is not None:
        exp_bytes = await exposure.read()
        exp_df = pd.read_csv(pd.io.common.BytesIO(exp_bytes))

    result = analyze_hepatic(labs_df, exp_df, str(RULES))
    # Ensure all NaN/NaT are converted to JSON-safe values
    safe_result = jsonable_encoder(result)
    return JSONResponse(content=safe_result)
