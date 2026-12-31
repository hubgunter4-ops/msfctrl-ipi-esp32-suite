#!/usr/bin/env python3
"""
IPI API Entrypoint Wrapper for MSFCTRL
"""
from doc_service import app, STORAGE_DIR

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
