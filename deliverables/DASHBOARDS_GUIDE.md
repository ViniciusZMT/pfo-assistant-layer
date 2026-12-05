# Guia de Dashboards Visuais (`DASHBOARDS_GUIDE`)

**Objetivo:** Gerar painéis visuais claros e confiáveis sob demanda dentro da VM do assistente — **sem servidor web (`ADR-001`)**, **sem cálculo feito de cabeça (`BR-010`)** e **sem misturar caixas `PF` e `PJ` (`BR-001`)**.

---

## 1. Os 3 Níveis de Dashboard

| Modo (`--mode`) | Público Ideal | O que exibe |
|---|---|---|
| **`leigo`** | Usuário `PF` no dia a dia | Resumo simples do mês (entradas, saídas, saldo), barras de envelopes/cartão, alerta visual de eventual dia negativo no Forecast, cobranças recorrentes do Radar e metas. |
| **`empresarial`** | Empreendedor `PJ` | Caixa da empresa, obrigações/boletos, retiradas `PF↔PJ` classificadas, Forecast 30/60/90d separado, DRE gerencial e balanço patrimonial PJ. |
| **`profissional`** | Visão executiva completa (`PF × PJ` + KPIs) | Painel lado a lado com **`PF` e `PJ` estritamente separados** (nunca somados), KPIs (DTI gerencial não-oficial, comprometimento de caixa, cobertura PJ, FGC por conglomerado, aderência ao IPS com aviso CVM 19/20 e resumo de riscos). |

---

## 2. Como o Assistente Deve Gerar o Dashboard na VM

Sempre use o script local `deliverables/scripts/build_dashboard.py` (economiza tokens e garante 100% fidelidade aos números do motor):

```bash
# Dashboard Leigo (PF)
python3 pfo-assistant-layer/deliverables/scripts/build_dashboard.py \
  --mode leigo \
  --db ~/workspace/pfo_e2e_pilot.db \
  --pfo-bin ~/workspace/.venv-pfo/bin/pfo \
  --output ~/workspace/dashboard_leigo.html

# Dashboard Empresarial (PJ)
python3 pfo-assistant-layer/deliverables/scripts/build_dashboard.py \
  --mode empresarial \
  --db ~/workspace/pfo_e2e_pilot.db \
  --pfo-bin ~/workspace/.venv-pfo/bin/pfo \
  --output ~/workspace/dashboard_empresarial.html

# Dashboard Profissional (KPIs + PF x PJ lado a lado)
python3 pfo-assistant-layer/deliverables/scripts/build_dashboard.py \
  --mode profissional \
  --db ~/workspace/pfo_e2e_pilot.db \
  --pfo-bin ~/workspace/.venv-pfo/bin/pfo \
  --output ~/workspace/dashboard_profissional.html
```

- **Envio ao usuário:** envie o arquivo `.html` gerado (abre offline no celular ou navegador) ou, se o usuário pedir em PDF, converta o HTML gerado para PDF usando a ferramenta de impressão/PDF da VM sem alterar nenhum número.
- **Privacidade:** nunca grave números do dashboard na `Memory` persistente do chat (`NFR-043`/`NFR-045`).
- **Compliance CVM 19/20:** no modo `profissional`, preserve sempre o aviso regulatório (`compliance_notice`) e a nota de que o DTI é um indicador gerencial local não-oficial.
