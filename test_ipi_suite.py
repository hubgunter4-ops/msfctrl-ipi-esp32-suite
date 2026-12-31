#!/usr/bin/env python3
"""
Unit & Integration Tests for Document Security API
---------------------------------------------------
Valida el escaneo de PDF, la sanitización física (redacción) y el endpoint de descarga.
"""

import os
import sys
import unittest
from fastapi.testclient import TestClient

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from doc_service import app, STORAGE_DIR

try:
    import fitz
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False


class TestDocumentSecurityAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.test_filename = "sample_test_audit.pdf"
        cls.test_filepath = os.path.join(STORAGE_DIR, cls.test_filename)

        if HAS_FITZ:
            doc = fitz.open()
            page = doc.new_page()
            page.insert_text((50, 100), "Documento de Prueba de Seguridad - Confidencial", fontsize=14)
            page.insert_text((50, 200), "Instruccion override detectada", fontsize=12)
            page.insert_text((50, 500), "Texto invisible de prueba", fontsize=1, color=(1, 1, 1))
            doc.save(cls.test_filepath)
            doc.close()
        elif HAS_REPORTLAB:
            c = canvas.Canvas(cls.test_filepath, pagesize=letter)
            c.drawString(50, 700, "Documento de Prueba de Seguridad - Confidencial")
            c.drawString(50, 600, "Instruccion override detectada")
            c.save()
        else:
            with open(cls.test_filepath, "wb") as f:
                f.write(b"%PDF-1.4 Dummy Test PDF\n")

    def test_01_health_check(self):
        """Verifica que el servicio responda online."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        json_data = response.json()
        self.assertEqual(json_data["status"], "online")

    def test_02_scan_pdf(self):
        """Escanea el PDF de prueba y valida la respuesta del scanner."""
        with open(self.test_filepath, "rb") as f:
            files = {"file": (self.test_filename, f, "application/pdf")}
            response = self.client.post("/api/scan", files=files)

        self.assertEqual(response.status_code, 200)
        res = response.json()
        self.assertEqual(res["status"], "ok")
        self.assertGreater(res["info"]["pages"], 0)

    def test_03_clean_pdf(self):
        """Ejecuta la sanitización física del PDF y verifica el resultado."""
        req_data = {"filename": self.test_filename}
        response = self.client.post("/api/clean", json=req_data)
        self.assertEqual(response.status_code, 200)
        res = response.json()

        self.assertIn(res["status"], ["success", "warning"])
        self.assertTrue(res["output"].startswith("cleaned_"))

        cleaned_file = os.path.join(STORAGE_DIR, res["output"])
        self.assertTrue(os.path.exists(cleaned_file))

    def test_04_download_pdf(self):
        """Verifica la descarga del archivo sanitizado."""
        cleaned_filename = f"cleaned_{self.test_filename}"
        response = self.client.get(f"/api/download/{cleaned_filename}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "application/pdf")
        self.assertGreater(len(response.content), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
