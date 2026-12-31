#!/usr/bin/env python3
"""
PDF Processing Engine Service
"""
import os
import re
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import pdf_sanitizer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORAGE_DIR = os.path.join(BASE_DIR, "storage")
os.makedirs(STORAGE_DIR, exist_ok=True)

app = FastAPI(title="PDF Processing Engine", version="2.0.0")

class FileRequest(BaseModel):
    filename: str

def safe_name(f: str) -> str:
    clean = os.path.basename(f)
    return re.sub(r'[^a-zA-Z0-9_\.-]', '_', clean) or 'doc.pdf'

def get_file_path(f: str) -> str:
    clean = safe_name(f)
    p = os.path.abspath(os.path.join(STORAGE_DIR, clean))
    if not p.startswith(os.path.abspath(STORAGE_DIR)):
        raise HTTPException(status_code=400, detail="Invalid path")
    return p

@app.get("/")
def read_root():
    return {"status": "online"}

@app.post("/api/scan")
async def scan_document(file: UploadFile = File(...)):
    contents = await file.read()
    clean_name = safe_name(file.filename)
    save_path = get_file_path(clean_name)
    with open(save_path, "wb") as f:
        f.write(contents)
    info = pdf_sanitizer.inspect_document(contents, clean_name)
    return {"status": "ok", "filename": clean_name, "info": info}

@app.post("/api/clean")
async def clean_document(req: FileRequest):
    src_path = get_file_path(req.filename)
    if not os.path.exists(src_path):
        raise HTTPException(404, "File not found")
    out_name = f"cleaned_{safe_name(req.filename)}"
    out_path = get_file_path(out_name)
    removed = pdf_sanitizer.process_document(src_path, out_path)
    with open(out_path, "rb") as f:
        rescan = pdf_sanitizer.inspect_document(f.read(), out_name)
    ok = len(rescan["findings"]) == 0
    return {"status": "success" if ok else "warning", "output": out_name, "download_url": f"/api/download/{out_name}", "count": removed, "passed": ok}

@app.get("/api/download/{filename}")
async def download_file(filename: str):
    file_path = get_file_path(filename)
    if not os.path.exists(file_path):
        raise HTTPException(404, "File not found")
    return FileResponse(file_path, media_type="application/pdf", filename=filename)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
