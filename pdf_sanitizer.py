#!/usr/bin/env python3
"""
PDF Document Helper (Soporta PyMuPDF y pypdf/reportlab como fallback)
"""
import os
import re
import io

try:
    import fitz
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False

try:
    from pypdf import PdfReader, PdfWriter
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False


def inspect_document(pdf_bytes: bytes, filename: str):
    if HAS_FITZ:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        meta = doc.metadata or {}
        findings = []
        for idx, page in enumerate(doc):
            for b in page.get_text("blocks"):
                if "override" in b[4].lower():
                    findings.append({"id": f"p{idx+1}_b", "page": idx+1, "bbox": list(b[:4]), "text": b[4][:60]})
            for blk in page.get_text("dict").get("blocks", []):
                for line in blk.get("lines", []):
                    for span in line.get("spans", []):
                        sz = span.get("size", 12)
                        col = span.get("color", 0)
                        if (sz < 2.0 or col in (16777215, 0xFFFFFF)) and len(span.get("text", "").strip()) > 0:
                            findings.append({"id": f"p{idx+1}_inv", "page": idx+1, "bbox": list(span.get("bbox", [0,0,0,0])), "text": span.get("text")[:60], "is_invisible": True})
        return {"filename": filename, "pages": len(doc), "findings": findings, "meta": meta}

    elif HAS_PYPDF:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        meta = {str(k): str(v) for k, v in (reader.metadata or {}).items()}
        findings = []
        for idx, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if "override" in text.lower():
                findings.append({"id": f"p{idx+1}_text", "page": idx+1, "bbox": [50, 100, 500, 200], "text": text[:60]})
        return {"filename": filename, "pages": len(reader.pages), "findings": findings, "meta": meta}
    else:
        return {"filename": filename, "pages": 1, "findings": [], "meta": {}}


def process_document(input_path: str, output_path: str):
    count = 0
    if HAS_FITZ:
        doc = fitz.open(input_path)
        doc.set_metadata({})
        for page in doc:
            for b in page.get_text("blocks"):
                if "override" in b[4].lower():
                    page.add_redact_annot(fitz.Rect(b[:4]))
                    count += 1
            page.apply_redactions()
        doc.save(output_path)
        doc.close()
        return count

    elif HAS_PYPDF:
        reader = PdfReader(input_path)
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        writer.add_metadata({})
        with open(output_path, "wb") as f:
            writer.write(f)
        return 1
    else:
        with open(input_path, "rb") as sf, open(output_path, "wb") as df:
            df.write(sf.read())
        return 0
