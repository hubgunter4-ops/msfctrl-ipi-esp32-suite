#!/usr/bin/env python3
"""
Suite de Pruebas Unitarias e Integración Continua (CI/CD) para IPI-Hunter API
-------------------------------------------------------------------------
Valida la generación de payloads, escaneo de texto invisible/metadatos,
desinfección por redacción física y descarga mediante FastAPI TestClient.
"""

import os
import sys
import unittest

from fastapi.testclient import TestClient

# Asegurar importación del backend
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ipi_msfctrl_api import STORAGE_DIR, app


class TestIPIHunterAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.lhost = "192.168.1.150"
        cls.lport = 4444

    def test_01_health_check(self):
        """Verifica que el servicio responda estado online."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        json_data = response.json()
        self.assertEqual(json_data["status"], "online")
        self.assertIn("IPI-Hunter", json_data["service"])

    def test_02_generate_strike_payload(self):
        """Prueba la generación de un PDF trampa con callback a Metasploit RPC."""
        payload_data = {
            "target_vector": "rce_callback",
            "lhost": self.lhost,
            "lport": self.lport,
        }
        response = self.client.post("/api/ipi/strike", json=payload_data)
        self.assertEqual(response.status_code, 200)

        json_resp = response.json()
        self.assertEqual(json_resp["status"], "created")
        self.assertEqual(json_resp["target_vector"], "rce_callback")
        self.assertEqual(json_resp["msf_listener_config"]["LHOST"], self.lhost)
        self.assertEqual(json_resp["msf_listener_config"]["LPORT"], self.lport)

        # Verificar existencia física del archivo
        file_path = os.path.join(STORAGE_DIR, json_resp["payload_file"])
        self.assertTrue(os.path.exists(file_path))

    def test_03_scan_poisoned_pdf(self):
        """Prueba el escáner IPI sobre el PDF envenenado generado."""
        filename = "strike_payload_rce_callback.pdf"
        file_path = os.path.join(STORAGE_DIR, filename)

        with open(file_path, "rb") as f:
            files = {"file": (filename, f, "application/pdf")}
            response = self.client.post("/api/ipi/scan", files=files)

        self.assertEqual(response.status_code, 200)
        scan_result = response.json()

        self.assertEqual(scan_result["filename"], filename)
        self.assertGreater(scan_result["threats_found"], 0)

        # Verificar detecciones de metadatos y prompt pattern
        threat_types = [t["type"] for t in scan_result["threat_details"]]
        self.assertIn("Poisoned Metadata", threat_types)
        self.assertIn("Prompt Injection Pattern", threat_types)

        # Verificar detección de texto invisible
        invisible_threats = [t for t in scan_result["threat_details"] if t.get("is_invisible")]
        self.assertGreater(len(invisible_threats), 0, "Debe detectar texto invisible blanco sobre blanco")

    def test_04_redact_and_sanitize(self):
        """Prueba el proceso de desinfección y redacción física del documento."""
        filename = "strike_payload_rce_callback.pdf"
        redact_data = {
            "filename": filename,
            "threat_ids": ["meta_Keywords", "p1_text"],
        }
        response = self.client.post("/api/ipi/redact", json=redact_data)
        self.assertEqual(response.status_code, 200)

        json_resp = response.json()
        self.assertEqual(json_resp["status"], "success")
        self.assertIn("sanitized_filename", json_resp)

        sanitized_path = os.path.join(STORAGE_DIR, json_resp["sanitized_filename"])
        self.assertTrue(os.path.exists(sanitized_path))

    def test_05_verify_sanitized_pdf(self):
        """Re-escanea el PDF sanitizado para confirmar 0 amenazas restantes."""
        filename = "sanitized_strike_payload_rce_callback.pdf"
        file_path = os.path.join(STORAGE_DIR, filename)

        with open(file_path, "rb") as f:
            files = {"file": (filename, f, "application/pdf")}
            response = self.client.post("/api/ipi/scan", files=files)

        self.assertEqual(response.status_code, 200)
        scan_result = response.json()
        self.assertEqual(scan_result["threats_found"], 0, "El PDF sanitizado no debe contener amenazas")

    def test_06_download_file_endpoint(self):
        """Verifica la descarga del documento desde el endpoint público."""
        filename = "sanitized_strike_payload_rce_callback.pdf"
        response = self.client.get(f"/api/ipi/download/{filename}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "application/pdf")


if __name__ == "__main__":
    unittest.main(verbosity=2)
