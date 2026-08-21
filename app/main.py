from __future__ import annotations

import json
import mimetypes
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .database import DocumentDB
from .pipeline import analyze

BASE = Path(__file__).resolve().parent.parent
DB = DocumentDB()
MAX_FILE_SIZE = 25 * 1024 * 1024

app = FastAPI(title="DocuMind", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE / "templates" / "index.html")


@app.get("/api/history")
def history():
    items = []
    for row in DB.recent():
        items.append({
            "id": row["id"],
            "filename": row["filename"],
            "summary_length": row["summary_length"],
            "created_at": row["created_at"],
            "stats": json.loads(row["stats_json"]),
        })
    return items


@app.get("/api/history/{analysis_id}")
def history_item(analysis_id: int):
    row = DB.get_analysis(analysis_id)
    if not row:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return {
        "id": row["id"],
        "filename": row["filename"],
        "summary_length": row["summary_length"],
        "summary": row["summary"],
        "key_points": json.loads(row["key_points_json"]),
        "keywords": json.loads(row["keywords_json"]),
        "stats": json.loads(row["stats_json"]),
        "suggestions": json.loads(row["suggestions_json"]),
        "security": json.loads(row["security_json"]),
        "safe_text": row["extracted_text"],
        "pages": row["page_count"],
        "method": "Saved analysis",
    }


@app.delete("/api/history/{analysis_id}")
def delete_history(analysis_id: int):
    if not DB.get_analysis(analysis_id):
        raise HTTPException(status_code=404, detail="Analysis not found.")
    DB.delete_analysis(analysis_id)
    return {"ok": True}


@app.delete("/api/history")
def clear_history():
    DB.clear_history()
    return {"ok": True}


@app.post("/api/analyze")
async def analyze_document(file: UploadFile = File(...), summary_length: str = "Medium"):
    if summary_length not in {"Short", "Medium", "Long"}:
        raise HTTPException(status_code=400, detail="Invalid summary length.")

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File is larger than the 25 MB local limit.")

    filename = Path(file.filename or "document").name
    try:
        result = analyze(data, filename, summary_length)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    document_id = DB.upsert_document(
        filename=filename,
        file_hash=result["file_hash"],
        file_type=mimetypes.guess_type(filename)[0] or "application/octet-stream",
        file_size=len(data),
        page_count=result["pages"],
        extraction_method=result["method"],
    )
    analysis_id = DB.add_analysis(document_id, result, summary_length)
    result.pop("file_hash", None)
    result["id"] = analysis_id
    result["filename"] = filename
    result["summary_length"] = summary_length
    return JSONResponse(result)


@app.get("/api/health")
def health():
    return {"status": "ok", "analyses": DB.count()}
