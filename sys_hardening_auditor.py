#!/usr/bin/env python3
"""
Linux Hardening & Critical File Auditor
---------------------------------------
Audita permisos, propietario/grupo y bits SUID/SGID en archivos críticos y binarios del sistema.
"""

import os
import sys
import stat
import pwd
import grp
import json
import argparse
from typing import List, Dict, Any

STANDARD_SUID_BINARIES = {
    "/usr/bin/sudo", "/bin/sudo",
    "/usr/bin/passwd", "/bin/passwd",
    "/usr/bin/su", "/bin/su",
    "/usr/bin/newgrp", "/bin/newgrp",
    "/usr/bin/chfn", "/usr/bin/chsh",
    "/usr/bin/gpasswd",
    "/bin/mount", "/usr/bin/mount",
    "/bin/umount", "/usr/bin/umount",
    "/bin/ping", "/usr/bin/ping"
}

CRITICAL_FILES_POLICY = {
    "/etc/shadow": {"max_mode": 0o640, "owner": "root", "allowed_groups": ["root", "shadow"]},
    "/etc/passwd": {"max_mode": 0o644, "owner": "root", "allowed_groups": ["root"]},
    "/etc/group": {"max_mode": 0o644, "owner": "root", "allowed_groups": ["root"]},
    "/etc/sudoers": {"max_mode": 0o440, "owner": "root", "allowed_groups": ["root"]},
}

def audit_suid_sgid_binaries(search_paths: List[str]) -> Dict[str, Any]:
    found_suid = []
    unexpected_suid = []
    seen_paths = set()

    for path in search_paths:
        if not os.path.exists(path):
            continue
        for root, _, files in os.walk(path):
            for file in files:
                filepath = os.path.join(root, file)
                try:
                    real_path = os.path.realpath(filepath)
                    if real_path in seen_paths:
                        continue
                    seen_paths.add(real_path)

                    st = os.lstat(filepath)
                    is_suid = bool(st.st_mode & stat.S_ISUID)
                    is_sgid = bool(st.st_mode & stat.S_ISGID)

                    if is_suid or is_sgid:
                        entry = {
                            "path": filepath,
                            "real_path": real_path,
                            "is_suid": is_suid,
                            "is_sgid": is_sgid,
                            "permissions": oct(st.st_mode & 0o7777),
                            "uid": st.st_uid,
                            "gid": st.st_gid
                        }
                        found_suid.append(entry)

                        if real_path not in STANDARD_SUID_BINARIES and filepath not in STANDARD_SUID_BINARIES:
                            unexpected_suid.append(entry)
                except (PermissionError, FileNotFoundError):
                    continue

    return {
        "total_suid_sgid_found": len(found_suid),
        "unexpected_binaries_count": len(unexpected_suid),
        "unexpected_binaries": unexpected_suid,
        "all_binaries": found_suid
    }

def audit_critical_file_permissions() -> List[Dict[str, Any]]:
    findings = []

    for filepath, policy in CRITICAL_FILES_POLICY.items():
        if not os.path.exists(filepath):
            findings.append({
                "file": filepath,
                "issue": "Archivo crítico no encontrado en el sistema",
                "severity": "WARNING"
            })
            continue

        try:
            st = os.stat(filepath)
            current_mode = st.st_mode & 0o777

            # Verificar bits de lectura/escritura pública
            world_readable = bool(current_mode & stat.S_IROTH)
            world_writable = bool(current_mode & stat.S_IWOTH)
            group_writable = bool(current_mode & stat.S_IWGRP)

            try:
                owner_name = pwd.getpwuid(st.st_uid).pw_name
            except KeyError:
                owner_name = str(st.st_uid)

            try:
                group_name = grp.getgrgid(st.st_gid).gr_name
            except KeyError:
                group_name = str(st.st_gid)

            # Validar propietario
            if owner_name != policy["owner"]:
                findings.append({
                    "file": filepath,
                    "issue": f"Propietario incorrecto ({owner_name}, esperado: {policy['owner']})",
                    "severity": "HIGH"
                })

            # Validar grupo
            if group_name not in policy["allowed_groups"]:
                findings.append({
                    "file": filepath,
                    "issue": f"Grupo incorrecto ({group_name}, esperados: {policy['allowed_groups']})",
                    "severity": "HIGH"
                })

            # Validar lectura pública en /etc/shadow
            if filepath == "/etc/shadow" and world_readable:
                findings.append({
                    "file": filepath,
                    "issue": "CRÍTICO: Lectura pública (world-readable) en /etc/shadow",
                    "severity": "CRITICAL"
                })

            if world_writable:
                findings.append({
                    "file": filepath,
                    "issue": f"Escritura pública (world-writable) detectada ({oct(current_mode)})",
                    "severity": "CRITICAL"
                })
            elif group_writable and "root" not in policy["allowed_groups"]:
                findings.append({
                    "file": filepath,
                    "issue": f"Escritura de grupo insegura detectada ({oct(current_mode)})",
                    "severity": "HIGH"
                })

        except PermissionError:
            findings.append({
                "file": filepath,
                "issue": "Acceso denegado al inspeccionar atributos (requiere root)",
                "severity": "INFO"
            })

    return findings

def main():
    parser = argparse.ArgumentParser(description="Auditor de Seguridad y Hardening de Sistema Linux")
    parser.add_argument("--paths", nargs="+", default=["/bin", "/sbin", "/usr/bin", "/usr/sbin"],
                        help="Directorios a inspeccionar para binarios SUID/SGID")
    parser.add_argument("--json", action="store_true", help="Salida en formato JSON puro")
    args = parser.parse_args()

    suid_report = audit_suid_sgid_binaries(args.paths)
    files_report = audit_critical_file_permissions()

    critical_or_high = any(f.get("severity") in ("CRITICAL", "HIGH") for f in files_report)
    unexpected_suid = suid_report["unexpected_binaries_count"] > 0
    passed = not (critical_or_high or unexpected_suid)

    report = {
        "status": "PASS" if passed else "FAIL",
        "suid_audit": suid_report,
        "critical_files_audit": files_report
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("=== Auditor de Seguridad y Permisos de Sistema (Linux Hardening) ===")
        print(f"\n[*] Total de binarios SUID/SGID detectados: {suid_report['total_suid_sgid_found']}")
        print(f"[*] Binarios no estándar a revisar: {suid_report['unexpected_binaries_count']}")

        if suid_report["unexpected_binaries"]:
            print("\n⚠️ Binarios SUID/SGID no habituales encontrados:")
            for b in suid_report["unexpected_binaries"]:
                print(f"  - {b['path']} (Permisos: {b['permissions']}, UID: {b['uid']})")

        print(f"\n[*] Auditoría de Archivos Críticos:")
        if files_report:
            for f in files_report:
                print(f"  - Archivo: {f['file']} | {f['issue']} (Severidad: {f.get('severity', 'INFO')})")
        else:
            print("  [+] Todos los archivos críticos inspeccionados cumplen con la política.")

        print(f"\n✅ Auditoría finalizada (Estado: {'PASS' if passed else 'FAIL'}).")

    sys.exit(0 if passed else 1)

if __name__ == "__main__":
    main()
