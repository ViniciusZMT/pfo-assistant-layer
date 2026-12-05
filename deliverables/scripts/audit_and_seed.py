#!/usr/bin/env python3
"""
Auditor local e gerador de seed sintético isolado para pfo-assistant-layer.
Usa exclusivamente Python 3.11+ stdlib (sem dependências externas).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
DELIVERABLES_DIR = WORKSPACE_ROOT / "deliverables"
DEFAULT_SOUL = DELIVERABLES_DIR / "muse" / "SOUL.md"
DEFAULT_MEMORY = DELIVERABLES_DIR / "muse" / "MEMORY_TEMPLATE.md"
DEFAULT_FIXTURE = DELIVERABLES_DIR / "fixtures" / "seed_e2e_minimal.json"

MEMORY_ALLOWLIST: set[str] = {
    "preferred_language",
    "active_profiles",
    "default_context",
    "vm_execution_mode",
    "pf_mode",
    "pf_proactivity_level",
    "pj_maturity_level",
    "timezone_iana",
    "tone_style",
    "backup_last_reminder_iso",
    "onboarding_status",
    "completed_blocks",
    "first_smoke_passed",
}

SOUL_REQUIRED_ANCHORS: tuple[str, ...] = (
    "BR-010",
    "BR-035",
    "06_assistant_ops.md",
    "06_investments_pro.md",
    "check-slot",
    "Memory",
    "🔒",
)

NEGATIVE_MEMORY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Moeda R$ detectada", re.compile(r"R\$\s*\d")),
    ("Valor monetário decimal detectado", re.compile(r"\b\d{1,3}(?:\.\d{3})*,\d{2}\b")),
    ("Padrão CPF detectado", re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")),
    ("Padrão CNPJ detectado", re.compile(r"\b[0-9A-Za-z]{2}\.[0-9A-Za-z]{3}\.[0-9A-Za-z]{3}/[0-9A-Za-z]{4}-\d{2}\b")),
    ("Segredo ou passphrase explícita detectada", re.compile(r"(?:passphrase|PFO_PASSPHRASE|confirm_token|api_key|oauth_token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-!@#$%^&*]{4,}", re.IGNORECASE)),
    ("Token Bearer detectado", re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)),
    ("Linha digitável numérica longa detectada", re.compile(r"\b\d{44,48}\b")),
]

EXPECTED_DELIVERABLES: tuple[Path, ...] = (
    DELIVERABLES_DIR / "OPERATIONAL_CORE.md",
    DELIVERABLES_DIR / "PROFILES_PF_PJ.md",
    DELIVERABLES_DIR / "E2E_VALIDATION_RUNBOOK.md",
    DELIVERABLES_DIR / "muse" / "SOUL.md",
    DELIVERABLES_DIR / "muse" / "MEMORY_TEMPLATE.md",
    DELIVERABLES_DIR / "muse" / "ONBOARDING_FLOW.md",
    DELIVERABLES_DIR / "fixtures" / "seed_e2e_minimal.json",
    DELIVERABLES_DIR / "fixtures" / "phishing_boleto_sample.eml",
    DELIVERABLES_DIR / "fixtures" / "external_events_sample.json",
    DELIVERABLES_DIR / "scripts" / "audit_and_seed.py",
)


def has_utf8_bom(path: Path) -> bool:
    raw = path.read_bytes()
    return raw.startswith(b"\xef\xbb\xbf")


def estimate_tokens_conservative(text: str) -> dict[str, Any]:
    chars = len(text)
    words = len(re.findall(r"\S+", text))
    by_chars = math.ceil(chars / 3.5)
    by_words = math.ceil(words * 1.35)
    return {
        "chars": chars,
        "words": words,
        "tokens_by_chars": by_chars,
        "tokens_by_words": by_words,
        "conservative_tokens": max(by_chars, by_words),
    }


def audit_soul(file_path: Path, max_tokens: int) -> dict[str, Any]:
    if not file_path.exists():
        return {"ok": False, "error": f"Arquivo ausente: {file_path}"}
    text = file_path.read_text(encoding="utf-8")
    metrics = estimate_tokens_conservative(text)
    missing_anchors = [a for a in SOUL_REQUIRED_ANCHORS if a not in text]
    bom = has_utf8_bom(file_path)
    ok = (metrics["conservative_tokens"] <= max_tokens) and not missing_anchors and not bom
    return {
        "ok": ok,
        "file": str(file_path),
        "bom": bom,
        "max_tokens": max_tokens,
        "missing_anchors": missing_anchors,
        **metrics,
    }


def extract_json_blocks(text: str) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    stripped = text.strip()
    if stripped.startswith("{"):
        parsed = json.loads(stripped)
        if isinstance(parsed, dict):
            blocks.append(parsed)
        return blocks
    for match in re.finditer(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL):
        parsed = json.loads(match.group(1))
        if isinstance(parsed, dict):
            blocks.append(parsed)
    return blocks


def audit_memory_text(text: str, source_label: str, bom: bool = False) -> dict[str, Any]:
    violations: list[str] = []
    for label, pattern in NEGATIVE_MEMORY_PATTERNS:
        if pattern.search(text):
            violations.append(label)

    try:
        json_blocks = extract_json_blocks(text)
    except json.JSONDecodeError as exc:
        violations.append(f"JSON inválido na Memory: {exc}")
        json_blocks = []

    unknown_keys: list[str] = []
    for block in json_blocks:
        for key in block.keys():
            if key not in MEMORY_ALLOWLIST:
                unknown_keys.append(key)
    if unknown_keys:
        violations.append(f"Chaves fora da allowlist positiva: {sorted(set(unknown_keys))}")

    if bom:
        violations.append("Arquivo contém UTF-8 BOM")

    return {
        "ok": len(violations) == 0,
        "source": source_label,
        "bom": bom,
        "json_blocks_checked": len(json_blocks),
        "violations": violations,
    }


def audit_memory_file(file_path: Path) -> dict[str, Any]:
    if not file_path.exists():
        return {"ok": False, "source": str(file_path), "violations": [f"Arquivo ausente: {file_path}"]}
    return audit_memory_text(file_path.read_text(encoding="utf-8"), str(file_path), bom=has_utf8_bom(file_path))


def run_negative_self_test() -> dict[str, Any]:
    dirty_sample = json.dumps({
        "preferred_language": "pt-br",
        "saldo_secreto": "R$ 15.000,00",
        "cpf_terceiro": "123.456.789-00",
        "passphrase": "passphrase=SegredoProibido123",
    })
    res = audit_memory_text(dirty_sample, "autotest-negativo")
    detected = not res["ok"] and len(res["violations"]) >= 3
    return {"ok": detected, "violations_detected": res["violations"]}


def is_production_db_path(target_db: Path) -> bool:
    resolved = target_db.expanduser().resolve()
    prod_home = (Path.home() / ".pfo").resolve()
    try:
        resolved.relative_to(prod_home)
        return True
    except ValueError:
        return resolved.name.lower() == "pfo.db" and resolved.parent.name.lower() == ".pfo"


def build_seed_commands(fixture: dict[str, Any], db_path: Path) -> list[list[str]]:
    db_str = str(db_path)
    tz = str(fixture.get("timezone_iana", "America/Sao_Paulo"))
    cmds: list[list[str]] = [
        ["pfo", "--db", db_str, "core", "init", "--json", json.dumps({"timezone": tz})],
    ]
    for ctx_name, ctx_info in fixture.get("profiles", {}).items():
        if ctx_info.get("active", True):
            cmds.append(["pfo", "--db", db_str, "core", "context", "activate", "--json", json.dumps({"context": ctx_name})])
    for acc in fixture.get("accounts", []):
        cmds.append(["pfo", "--db", db_str, "finance", "account", "create", "--json", json.dumps(acc)])
    for card in fixture.get("cards", []):
        cmds.append(["pfo", "--db", db_str, "finance", "card", "create", "--json", json.dumps(card)])
    for env in fixture.get("envelopes", []):
        cmds.append(["pfo", "--db", db_str, "finance", "envelope", "create", "--json", json.dumps(env)])
    for idx, item in enumerate(fixture.get("scenarios", {}).get("scenario_full_history", {}).get("quick_batch_items", []), start=1):
        payload = {"context": item["context"], "idempotency_key": f"seed-full-{idx:03d}", "items": [item]}
        cmds.append(["pfo", "--db", db_str, "finance", "quick-batch", "--json", json.dumps(payload)])
    for loan in fixture.get("loans", []):
        cmds.append(["pfo", "--db", db_str, "wealth", "loan", "create", "--json", json.dumps(loan)])
    if "ips_policy" in fixture:
        cmds.append(["pfo", "--db", db_str, "wealth", "ips", "set", "--json", json.dumps(fixture["ips_policy"])])
    for tr in fixture.get("transfers_pf_pj", []):
        cmds.append(["pfo", "--db", db_str, "finance", "transfer", "create", "--json", json.dumps(tr)])
    for ev in fixture.get("agenda_events", []):
        cmds.append(["pfo", "--db", db_str, "agenda", "create", "--json", json.dumps(ev)])
    return cmds


def cmd_seed_db(args: argparse.Namespace) -> int:
    target_db = Path(args.db)
    if is_production_db_path(target_db):
        print(json.dumps({
            "ok": False,
            "error": "BLOQUEADO: O caminho --db aponta para ~/.pfo/ de produção. Informe um caminho temporário isolado.",
            "db": str(target_db),
        }, ensure_ascii=False, indent=2))
        return 2

    fixture_path = Path(args.fixture)
    if not fixture_path.exists():
        print(json.dumps({"ok": False, "error": f"Fixture não encontrada: {fixture_path}"}, ensure_ascii=False))
        return 1

    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    commands = build_seed_commands(fixture, target_db)
    manifest_path = Path(f"{target_db}.seed-plan.json")
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps({
        "synthetic_only": True,
        "isolated_db": str(target_db),
        "command_count": len(commands),
        "commands": commands,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    pfo_bin = shutil.which("pfo")
    if args.dry_run or not pfo_bin:
        status = "dry_run_manifest_written" if args.dry_run else "pfo_not_in_path_manifest_written"
        if args.require_pfo and not pfo_bin:
            print(json.dumps({"ok": False, "status": status, "manifest": str(manifest_path)}, ensure_ascii=False, indent=2))
            return 1
        print(json.dumps({
            "ok": True,
            "status": status,
            "isolated_db": str(target_db),
            "manifest": str(manifest_path),
            "command_count": len(commands),
        }, ensure_ascii=False, indent=2))
        return 0

    executed = 0
    for cmd in commands:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            print(json.dumps({
                "ok": False,
                "failed_command": cmd,
                "returncode": proc.returncode,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
                "executed_before_failure": executed,
            }, ensure_ascii=False, indent=2))
            return proc.returncode
        executed += 1

    print(json.dumps({
        "ok": True,
        "status": "seeded_live",
        "isolated_db": str(target_db),
        "manifest": str(manifest_path),
        "executed_commands": executed,
    }, ensure_ascii=False, indent=2))
    return 0


def cmd_audit_all(args: argparse.Namespace) -> int:
    soul_res = audit_soul(Path(args.soul), args.max_tokens)
    mem_res = audit_memory_file(Path(args.memory))
    neg_res = run_negative_self_test()

    files_report: list[dict[str, Any]] = []
    files_ok = True
    for p in EXPECTED_DELIVERABLES:
        exists = p.exists()
        bom = has_utf8_bom(p) if exists else False
        if not exists or bom:
            files_ok = False
        files_report.append({"file": str(p.relative_to(WORKSPACE_ROOT)), "exists": exists, "bom": bom})

    json_valid = True
    for jp in (DELIVERABLES_DIR / "fixtures" / "seed_e2e_minimal.json", DELIVERABLES_DIR / "fixtures" / "external_events_sample.json"):
        if jp.exists():
            try:
                json.loads(jp.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                json_valid = False
        else:
            json_valid = False

    overall_ok = bool(soul_res["ok"] and mem_res["ok"] and neg_res["ok"] and files_ok and json_valid)
    print(json.dumps({
        "ok": overall_ok,
        "soul_audit": soul_res,
        "memory_audit": mem_res,
        "negative_self_test": neg_res,
        "fixtures_json_valid": json_valid,
        "deliverables_bom_and_presence": files_report,
    }, ensure_ascii=False, indent=2))
    return 0 if overall_ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Auditor local e gerador de seed E2E para pfo-assistant-layer.")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_soul = sub.add_parser("audit-soul", help="Audita orçamento de tokens e âncoras de SOUL.md")
    p_soul.add_argument("--file", default=str(DEFAULT_SOUL))
    p_soul.add_argument("--max-tokens", type=int, default=900)

    p_mem = sub.add_parser("audit-memory", help="Audita higiene da Memory contra allowlist e lista negativa")
    p_mem.add_argument("--file", default=str(DEFAULT_MEMORY))

    p_all = sub.add_parser("audit-all", help="Executa bateria completa de auditoria local")
    p_all.add_argument("--soul", default=str(DEFAULT_SOUL))
    p_all.add_argument("--memory", default=str(DEFAULT_MEMORY))
    p_all.add_argument("--max-tokens", type=int, default=900)

    p_seed = sub.add_parser("seed-db", help="Gera plano ou inicializa banco sintético isolado (--db obrigatório)")
    p_seed.add_argument("--db", required=True, help="Caminho isolado do banco de teste (recusa ~/.pfo/)")
    p_seed.add_argument("--fixture", default=str(DEFAULT_FIXTURE))
    p_seed.add_argument("--dry-run", action="store_true")
    p_seed.add_argument("--require-pfo", action="store_true")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.subcommand == "audit-soul":
        res = audit_soul(Path(args.file), args.max_tokens)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1
    if args.subcommand == "audit-memory":
        res = audit_memory_file(Path(args.file))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1
    if args.subcommand == "audit-all":
        return cmd_audit_all(args)
    if args.subcommand == "seed-db":
        return cmd_seed_db(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
