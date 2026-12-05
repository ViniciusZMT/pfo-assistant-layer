#!/usr/bin/env python3
"""
Gerador de Dashboards Visuais autocontidos (HTML offline) para pfo-assistant-layer.
Suporta 3 visões: leigo (PF), empresarial (PJ) e profissional (KPIs + PF x PJ separados).
Usa exclusivamente Python 3.11+ stdlib (zero servidor HTTP, zero cálculo inventado).
"""

from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FIXTURE = WORKSPACE_ROOT / "deliverables" / "fixtures" / "seed_e2e_minimal.json"


def resolve_pfo_binary(explicit_bin: str | None) -> str | None:
    if explicit_bin:
        p = Path(explicit_bin).expanduser()
        return str(p) if p.exists() else None
    found = shutil.which("pfo")
    if found:
        return found
    for candidate in (
        Path.home() / "workspace" / ".venv-pfo" / "bin" / "pfo",
        Path.home() / ".pfo" / "venv" / "bin" / "pfo",
        Path.home() / "workspace" / ".venv-pfo" / "Scripts" / "pfo.exe",
        Path.home() / ".pfo" / "venv" / "Scripts" / "pfo.exe",
    ):
        if candidate.exists():
            return str(candidate)
    return None


def fmt_brl_cents(cents: int | None) -> str:
    if cents is None:
        return "Indisponível"
    sign = "-" if cents < 0 else ""
    abs_val = abs(int(cents))
    reais = abs_val // 100
    centavos = abs_val % 100
    reais_str = f"{reais:,}".replace(",", ".")
    return f"{sign}R$ {reais_str},{centavos:02d}"


def run_pfo_json(pfo_bin: str, db_path: str, args: list[str]) -> dict[str, Any]:
    cmd = [pfo_bin, "--db", db_path, *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"ok": False, "data": {}, "error": proc.stderr.strip() or proc.stdout.strip()}
    try:
        parsed = json.loads(proc.stdout)
        return parsed if isinstance(parsed, dict) else {"ok": False, "data": {}}
    except json.JSONDecodeError:
        return {"ok": False, "data": {}}


def collect_live_snapshot(pfo_bin: str, db_path: str, ref_month: str, ref_date: str) -> dict[str, Any]:
    return {
        "source": "live_pfo_v5",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "ref_month": ref_month,
        "ref_date": ref_date,
        "pf": {
            "summary": run_pfo_json(pfo_bin, db_path, ["finance", "report", "summary", "--json", json.dumps({"context_id": "PF"})]).get("data", {}),
            "forecast": run_pfo_json(pfo_bin, db_path, ["finance", "forecast", "--json", json.dumps({"context_id": "PF", "days": 60})]).get("data", {}),
            "envelopes": run_pfo_json(pfo_bin, db_path, ["finance", "envelope", "status", "--json", json.dumps({"context_id": "PF", "reference_month": ref_month})]).get("data", {}),
            "dti": run_pfo_json(pfo_bin, db_path, ["finance", "dti", "--json", json.dumps({"context_id": "PF", "reference_month": ref_month})]).get("data", {}),
            "radar": run_pfo_json(pfo_bin, db_path, ["wealth", "radar", "scan", "--json", json.dumps({"context_id": "PF"})]).get("data", {}),
            "ips": run_pfo_json(pfo_bin, db_path, ["wealth", "ips", "status", "--json", json.dumps({"context": "PF"})]).get("data", {}),
            "fgc": run_pfo_json(pfo_bin, db_path, ["wealth", "fgc", "status", "--json", json.dumps({"context": "PF", "as_of_date": ref_date})]).get("data", {}),
        },
        "pj": {
            "summary": run_pfo_json(pfo_bin, db_path, ["finance", "report", "summary", "--json", json.dumps({"context_id": "PJ"})]).get("data", {}),
            "forecast": run_pfo_json(pfo_bin, db_path, ["finance", "forecast", "--json", json.dumps({"context_id": "PJ", "days": 60})]).get("data", {}),
            "dre": run_pfo_json(pfo_bin, db_path, ["accounting", "dre", "--json", json.dumps({"context_id": "PJ", "start_date": f"{ref_date[:4]}-01-01", "end_date": ref_date})]).get("data", {}),
            "balance": run_pfo_json(pfo_bin, db_path, ["accounting", "balance-sheet", "--json", json.dumps({"context_id": "PJ", "as_of_date": ref_date})]).get("data", {}),
        },
    }


def collect_demo_snapshot(fixture_path: Path) -> dict[str, Any]:
    raw = json.loads(fixture_path.read_text(encoding="utf-8")) if fixture_path.exists() else {}
    accounts = raw.get("accounts", [])
    pf_bal = next((a.get("initial_balance_cents", 0) for a in accounts if a.get("context_id") == "PF"), 450000)
    pj_bal = next((a.get("initial_balance_cents", 0) for a in accounts if a.get("context_id") == "PJ"), 1200000)
    return {
        "source": "demo_fixture_synthetic",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "ref_month": "2026-12",
        "ref_date": "2026-12-05",
        "pf": {
            "summary": {"total_balance_cents": pf_bal, "income_cents": 300000, "expense_cents": 195000},
            "forecast": {"starting_balance_cents": pf_bal, "ending_balance_cents": -61312, "first_deficit_date": "2027-01-10"},
            "envelopes": {
                "envelopes": [
                    {"category": "MERCADO", "spent_cents": 96000, "monthly_limit_cents": 120000, "pct": 80},
                    {"category": "TRANSPORTE", "spent_cents": 24000, "monthly_limit_cents": 60000, "pct": 40},
                ]
            },
            "dti": {"dti_base_percent": None, "note": "Renda-base insuficiente (indicador gerencial local não-oficial)"},
            "radar": {"alerts": [{"description": "Assinatura Micro-Vazamento Recorrente A", "amount_cents": 4990}]},
            "ips": {"name": raw.get("ips_policy", {}).get("name", "Política Titular"), "target_weights_pct": raw.get("ips_policy", {}).get("target_weights_pct", {"RENDA_FIXA": "50", "ACOES": "35", "FIIS": "15"})},
            "fgc": {"status": "OK", "limit_cents": 25000000},
        },
        "pj": {
            "summary": {"total_balance_cents": pj_bal, "income_cents": 0, "expense_cents": 325000},
            "forecast": {"starting_balance_cents": pj_bal, "ending_balance_cents": 575000, "first_deficit_date": None},
            "dre": {"revenue_cents": 0, "expenses_cents": 25000, "net_income_cents": -25000},
            "balance": {"assets_cents": 575000, "liabilities_cents": 0, "equity_cents": 575000},
        },
    }


def _bar_html(label: str, spent_cents: int, limit_cents: int, pct: int) -> str:
    clamped = max(0, min(100, pct))
    color = "#dc2626" if pct >= 100 else ("#d97706" if pct >= 80 else "#0f766e")
    return (
        f'<div class="bar-row">'
        f'<div class="bar-head"><span>{html.escape(label)}</span>'
        f'<span>{fmt_brl_cents(spent_cents)} / {fmt_brl_cents(limit_cents)} ({pct}%)</span></div>'
        f'<div class="bar-track"><div class="bar-fill" style="width:{clamped}%;background:{color};"></div></div>'
        f'</div>'
    )


def _render_pf_block(pf: dict[str, Any]) -> str:
    summary = pf.get("summary", {})
    forecast = pf.get("forecast", {})
    envelopes_data = pf.get("envelopes", {})
    env_list = envelopes_data.get("envelopes", []) if isinstance(envelopes_data, dict) else []
    radar_alerts = pf.get("radar", {}).get("alerts", []) if isinstance(pf.get("radar"), dict) else []

    bal = summary.get("total_balance_cents") or forecast.get("starting_balance_cents")
    end_bal = forecast.get("ending_balance_cents")
    deficit = forecast.get("first_deficit_date")

    alert_html = (
        f'<div class="callout warn">Olha, cuida disso com antecedência: pelas suas contas cadastradas, o caixa fica negativo a partir de <strong>{html.escape(str(deficit))}</strong> (projeção final: {fmt_brl_cents(end_bal)}).</div>'
        if deficit or (isinstance(end_bal, int) and end_bal < 0)
        else '<div class="callout ok">Sem furo de caixa previsto na janela projetada.</div>'
    )

    env_html = "".join(
        _bar_html(
            str(e.get("category", "Categoria")),
            int(e.get("spent_cents", 0)),
            int(e.get("monthly_limit_cents", 0)),
            int(e.get("pct", 0)),
        )
        for e in env_list
    ) or '<p class="muted">Nenhum envelope cadastrado para este mês.</p>'

    radar_html = "".join(
        f'<li>{html.escape(str(a.get("description", "Cobrança recorrente")))} — <strong>{fmt_brl_cents(a.get("amount_cents"))}</strong></li>'
        for a in radar_alerts
    ) or '<li class="muted">Nenhuma cobrança recorrente suspeita detectada pelo Radar.</li>'

    return f"""
    <section class="panel">
      <div class="panel-tag">Perfil Pessoal (PF)</div>
      <h2>Visão Pessoal do Mês</h2>
      <div class="grid-3">
        <div class="kpi"><span class="kpi-label">Saldo / Caixa PF</span><strong>{fmt_brl_cents(bal)}</strong></div>
        <div class="kpi"><span class="kpi-label">Projeção 60 dias</span><strong>{fmt_brl_cents(end_bal)}</strong></div>
        <div class="kpi"><span class="kpi-label">Alertas do Radar</span><strong>{len(radar_alerts)}</strong></div>
      </div>
      {alert_html}
      <h3>Envelopes do Mês</h3>
      {env_html}
      <h3>Radar de Micro-vazamentos</h3>
      <ul class="clean-list">{radar_html}</ul>
    </section>
    """


def _render_pj_block(pj: dict[str, Any]) -> str:
    summary = pj.get("summary", {})
    forecast = pj.get("forecast", {})
    dre = pj.get("dre", {})
    balance = pj.get("balance", {})

    caixa = balance.get("assets_cents") if balance.get("assets_cents") is not None else summary.get("total_balance_cents")
    end_bal = forecast.get("ending_balance_cents")
    net_inc = dre.get("net_income_cents")
    equity = balance.get("equity_cents")

    return f"""
    <section class="panel">
      <div class="panel-tag pj">Perfil Empresarial (PJ — Isolado)</div>
      <h2>Visão Empresarial</h2>
      <div class="grid-3">
        <div class="kpi"><span class="kpi-label">Caixa / Ativos PJ</span><strong>{fmt_brl_cents(caixa)}</strong></div>
        <div class="kpi"><span class="kpi-label">Projeção 60 dias PJ</span><strong>{fmt_brl_cents(end_bal)}</strong></div>
        <div class="kpi"><span class="kpi-label">Resultado DRE</span><strong>{fmt_brl_cents(net_inc)}</strong></div>
      </div>
      <div class="callout info">Patrimônio líquido PJ apurado: <strong>{fmt_brl_cents(equity)}</strong>. Dados empresariais mantidos estritamente isolados do caixa pessoal (BR-001).</div>
    </section>
    """


def _render_pro_kpis(pf: dict[str, Any], pj: dict[str, Any]) -> str:
    dti = pf.get("dti", {}) if isinstance(pf.get("dti"), dict) else {}
    dti_val = dti.get("dti_base_percent")
    dti_str = f"{dti_val}%" if dti_val is not None else "Indisponível (renda-base insuficiente)"
    ips = pf.get("ips", {}) if isinstance(pf.get("ips"), dict) else {}
    weights = ips.get("target_weights_pct", {}) if isinstance(ips.get("target_weights_pct"), dict) else {}
    weights_str = ", ".join(f"{k}: {v}%" for k, v in weights.items()) or "Não cadastrado"

    return f"""
    <section class="panel">
      <div class="panel-tag pro">KPIs Profissionais &amp; Compliance</div>
      <h2>Indicadores Gerenciais e Patrimônio</h2>
      <div class="grid-2">
        <div class="kpi"><span class="kpi-label">DTI Gerencial PF (não-oficial)</span><strong>{html.escape(dti_str)}</strong></div>
        <div class="kpi"><span class="kpi-label">Meta IPS do Titular</span><strong>{html.escape(weights_str)}</strong></div>
      </div>
      <p class="compliance">Aviso regulatório (CVM 19/20): todos os números acima são leituras determinísticas dos dados cadastrados pelo Titular e não constituem recomendação de investimento, consultoria ou substituição de contador.</p>
    </section>
    """


def render_html(mode: str, snap: dict[str, Any]) -> str:
    titles = {
        "leigo": "Painel Pessoal Simplificado (PF)",
        "empresarial": "Painel Empresarial (PJ)",
        "profissional": "Painel Profissional — KPIs & PF × PJ",
    }
    blocks: list[str] = []
    if mode == "leigo":
        blocks.append(_render_pf_block(snap["pf"]))
    elif mode == "empresarial":
        blocks.append(_render_pj_block(snap["pj"]))
    else:
        blocks.append(_render_pf_block(snap["pf"]))
        blocks.append(_render_pj_block(snap["pj"]))
        blocks.append(_render_pro_kpis(snap["pf"], snap["pj"]))

    source_badge = "Dados reais do motor local" if snap["source"] == "live_pfo_v5" else "Modo demonstração (dados fictícios)"
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(titles[mode])}</title>
  <style>
    :root {{ --bg:#f6f5f2; --card:#ffffff; --ink:#171717; --muted:#525252; --line:#e5e5e0; --accent:#0f766e; --pj:#1d4ed8; --pro:#6d28d9; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; background:var(--bg); color:var(--ink); padding:24px 16px; }}
    .wrap {{ max-width:960px; margin:0 auto; display:grid; gap:20px; }}
    header {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:baseline; gap:8px; border-bottom:1px solid var(--line); padding-bottom:12px; }}
    header h1 {{ margin:0; font-size:1.5rem; letter-spacing:-0.02em; }}
    .meta {{ color:var(--muted); font-size:0.85rem; }}
    .panel {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:20px; box-shadow:0 1px 3px rgba(0,0,0,0.03); }}
    .panel h2 {{ margin:8px 0 14px; font-size:1.15rem; }}
    .panel h3 {{ margin:18px 0 10px; font-size:0.95rem; color:var(--muted); }}
    .panel-tag {{ display:inline-block; font-size:0.72rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:var(--accent); }}
    .panel-tag.pj {{ color:var(--pj); }}
    .panel-tag.pro {{ color:var(--pro); }}
    .grid-3 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; }}
    .grid-2 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:12px; }}
    .kpi {{ background:#fafaf8; border:1px solid var(--line); border-radius:10px; padding:12px 14px; display:flex; flex-direction:column; gap:4px; }}
    .kpi-label {{ font-size:0.78rem; color:var(--muted); }}
    .kpi strong {{ font-size:1.15rem; }}
    .callout {{ margin-top:14px; padding:12px 14px; border-radius:10px; font-size:0.9rem; }}
    .callout.warn {{ background:#fef3c7; border:1px solid #f59e0b; color:#78350f; }}
    .callout.ok {{ background:#ecfdf5; border:1px solid #10b981; color:#065f46; }}
    .callout.info {{ background:#eff6ff; border:1px solid #60a5fa; color:#1e3a8a; }}
    .bar-row {{ margin-bottom:10px; }}
    .bar-head {{ display:flex; justify-content:space-between; font-size:0.85rem; margin-bottom:4px; }}
    .bar-track {{ height:9px; background:#e7e5e4; border-radius:999px; overflow:hidden; }}
    .bar-fill {{ height:100%; border-radius:999px; }}
    .clean-list {{ margin:0; padding-left:18px; font-size:0.9rem; }}
    .muted {{ color:var(--muted); font-size:0.88rem; }}
    .compliance {{ margin-top:14px; font-size:0.8rem; color:var(--muted); border-top:1px solid var(--line); padding-top:10px; }}
    footer {{ text-align:center; color:var(--muted); font-size:0.78rem; padding-top:4px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>{html.escape(titles[mode])}</h1>
      <div class="meta">{html.escape(source_badge)} · Gerado em {html.escape(snap["generated_at"])}</div>
    </header>
    {"".join(blocks)}
    <footer>Gerado localmente em arquivo único offline (sem servidor externo · PF e PJ isolados).</footer>
  </div>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera dashboard visual HTML offline a partir do motor pfo.")
    parser.add_argument("--mode", choices=("leigo", "empresarial", "profissional"), default="leigo")
    parser.add_argument("--db", default=None, help="Caminho do banco SQLite do pfo")
    parser.add_argument("--pfo-bin", default=None, help="Caminho opcional do executável pfo")
    parser.add_argument("--ref-month", default=datetime.now().strftime("%Y-%m"))
    parser.add_argument("--ref-date", default=datetime.now().strftime("%Y-%m-%d"))
    parser.add_argument("--demo", action="store_true", help="Usa fixture sintética para preview offline")
    parser.add_argument("--output", required=True, help="Caminho do arquivo .html de saída")
    args = parser.parse_args()

    if args.demo:
        snap = collect_demo_snapshot(DEFAULT_FIXTURE)
    else:
        pfo_bin = resolve_pfo_binary(args.pfo_bin)
        if not pfo_bin or not args.db:
            print(json.dumps({"ok": False, "error": "Informe --db e garanta pfo disponível (ou use --demo)."}, ensure_ascii=False))
            return 1
        snap = collect_live_snapshot(pfo_bin, args.db, args.ref_month, args.ref_date)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_html(args.mode, snap), encoding="utf-8")
    print(json.dumps({"ok": True, "mode": args.mode, "source": snap["source"], "output": str(out_path)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
