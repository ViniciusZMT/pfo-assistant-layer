# pfo-assistant-layer

**Camada operacional portável, regras anti-deriva, onboarding guiado para leigos e adaptador Meta Muse (`SOUL` + `Memory`) para operar o [`pfo-ecosystem v5.0.0`](https://github.com/ViniciusZMT/pfo-ecosystem) 100% dentro da VM do assistente.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Motor](https://img.shields.io/badge/pfo--ecosystem-v5.0.0%20%7C%20contract%205.0-brightgreen)
![Architecture](https://img.shields.io/badge/architecture-portable%20core%20%2B%20adapters-informational)

---

## O que é este projeto?

O **`pfo-ecosystem`** (`v5.0.0`, `contract_version: "5.0"`, `990 passed`, `28` ferramentas no `pfo-mcp` via `stdio` e `8` *skills* por domínio) é um motor financeiro, contábil, patrimonial, de agenda local e de proteção de e-mails **100% determinístico e headless** — feito para não depender de interface gráfica nem de servidor externo.

Porém, um motor técnico poderoso sem um "manual de direção" para a IA sofre três riscos no uso diário:
1. **Atrito no onboarding:** usuários com pouca familiaridade tecnológica abandonam se precisarem lidar com CLI, JSON, fuso IANA ou SQLite.
2. **Deriva do LLM:** em conversas longas, modelos tendem a voltar a calcular valores "de cabeça" (violando `BR-010`) ou confundir *skills*.
3. **Exposição na `Memory` persistente:** assistentes com memória entre sessões podem gravar saldos, senhas ou dados de clientes em texto aberto (`NFR-043`, `NFR-045`).

O **`pfo-assistant-layer`** resolve exatamente essa camada intermediária com custo operacional **R$ 0**, **zero servidor HTTP/daemon** e **zero alteração no código Python/SQLite do `pfo-ecosystem`**.

---

## O que o assistente pode fazer por você (sem termos técnicos)

- **Anotar gastos do dia a dia:** mande por texto, áudio ou foto ("gastei 45 no mercado") e ele organiza tudo, controla limite de cartão, parcelas, estornos e envelopes do mês.
- **Modo pessoal "sábio":** avisa gastos acima da sua média, antecipa se vai faltar dinheiro nos próximos meses, identifica cobranças recorrentes esquecidas, simula economia ao amortizar financiamentos e acompanha suas metas/patrimônio sem nunca recomendar investimentos.
- **Separar vida pessoal e empresa (`PF` e `PJ`):** impede mistura de caixa, classifica retiradas (pró-labore, distribuição de lucros, aporte ou reembolso) e escala do controle simples até projeções, balanço e resultado gerencial.
- **Agenda e lembretes:** checa conflitos e tempo de deslocamento antes de marcar reuniões, cria lembretes de contas e cancela compromissos sem apagar o histórico.
- **Proteção contra golpes em e-mails e boletos:** analisa cobranças suspeitas antes de você pagar e alerta sobre remetentes ou beneficiários divergentes.
- **Segurança nas suas mãos:** senhas nunca entram no chat, a confirmação final dos lançamentos fica sempre com você fora da IA e o backup criptografado protege seus dados contra troca ou reinício do aparelho.

---

## Arquitetura (Núcleo Portável + Adaptadores Finos)

O projeto separa as regras universais do sistema dos detalhes específicos de cada plataforma de assistente:

```text
+-----------------------------------------------------------------------+
|                        Usuário (Chat / Celular)                       |
|      PF leigo  |  Empreendedor PF+PJ (novato ou experiente)           |
+-----------------------------------+-----------------------------------+
                                    | linguagem natural (sem jargão)
                                    v
+-----------------------------------------------------------------------+
|                Adaptador Meta Muse (deliverables/muse/)               |
|  - SOUL.md (<= 900 tokens, Zero Textão, roteamento sob demanda)       |
|  - MEMORY_TEMPLATE.md (allowlist fechada, 0 dados financeiros)        |
|  - ONBOARDING_FLOW.md (<= 5 blocos + cartão de 3 linhas BR-034C)      |
+-----------------------------------+-----------------------------------+
                                    | aplica regras e modos
                                    v
+-----------------------------------------------------------------------+
|            Núcleo Operacional Portável (deliverables/)                |
|  - OPERATIONAL_CORE.md (BR-* invioláveis, roteamento 8 skills, 0..11) |
|  - PROFILES_PF_PJ.md (PF padrão, PF "sábio" CVM 19/20, PJ novato/exp) |
+-----------------------------------+-----------------------------------+
                                    | pfo-mcp (stdio) OU pfo CLI local
                                    v
+-----------------------------------------------------------------------+
|             Motor pfo-ecosystem v5.0.0 (100% dentro da VM)            |
|  - 28 tools pfo-mcp | SQLite WAL (~/.pfo/pfo.db) | Backup .pfo AES    |
+-----------------------------------------------------------------------+
```

---

## Como funciona na prática

### 1. Onboarding guiado em até 5 blocos (`ONBOARDING_FLOW.md`)
- O assistente checa silenciosamente a saúde do motor na VM (`pfo core version`, `pfo core health` e `pfo core init` quando necessário).
- Faz **no máximo 5 perguntas curtas numeradas** em Português cotidiano (perfis `PF` ou `PF+PJ`, nível do `PF` "sábio", cidade/fuso mapeado para IANA, agenda/e-mail e frequência de lembrete do backup `.pfo`).
- Conclui com uma mini-validação real de captura rápida e checagem de agenda, permitindo **retomada idempotente** se o usuário parar no meio.

### 2. Roteamento sob demanda e Zero Textão (`OPERATIONAL_CORE.md`)
- Para economizar tokens no plano gratuito do Meta Muse, o `SOUL.md` ocupa **`<= 900` tokens** (medido em `877` tokens na estimativa conservadora) e carrega as *skills* do `pfo-ecosystem` somente quando a intenção pede.
- **Desambiguação `06_*`:** rotinas diárias `v5.0` (`pfo finance quick-batch`, `pfo agenda check-slot/create`, `pfo assistant briefing`) roteiam para `skills/06_assistant_ops.md`; patrimônio e tributário `v3.0` (`ledger`, `tax`, `fgc`, `ips`, `lenses`) roteiam para `skills/06_investments_pro.md`.
- **Agenda local segura:** `pfo agenda check-slot` é obrigatório antes de `pfo agenda create` (margens padrão `15 min` online / `45 min` presencial; `external_events[]` tratado como payload efêmero sanitizado em `200` caracteres).
- **Zero Textão:** confirmações de registro/agenda em até **`4` linhas**; briefings diários em até **`8` linhas**; tradução natural de todos os exit codes (`0` a `11`).

### 3. Modos de uso (`PF` Padrão, `PF` "Sábio" e `PJ` Progressivo)

| Perfil / Modo | Como se comporta | Proteções Principais |
|---|---|---|
| **`PF` Padrão** | Confirmações secas em `<= 4` linhas, checagem de agenda, triagem de e-mail e briefing de até `8` linhas. | Zero cálculo no LLM (`BR-010`) e Zero Textão. |
| **`PF` Mais "Sábio"** | Usa ferramentas determinísticas do `pfo` (`avg_6m_status`, `forecast`, `dti`, `radar scan`, `loan`, `fgc`, `ips`, `lenses`) para dar até `1` insight preventivo/patrimonial em `<= 3` linhas extras. Configurável na `Memory` em `silencioso`, **`equilibrado` (padrão inicial)** ou `proativo`. | **CVM 19/20 (`BR-035`):** zero recomendação de ativos; reproduz `compliance_notice`; respeita `INSUFFICIENT_HISTORY` (`< 2` meses fechados) e `PENDENTE`/`null` (`BR-039`). |
| **`PJ` Novato** | Foco em proteção contra mistura de caixa, conferência de beneficiário em boletos (`mail_guard`), alertas fiscais/DTE e explicação acessível. | Isolamento estrito `PF`/`PJ` (`BR-001`/`BR-011`) e seleção obrigatória de natureza em `PF↔PJ`: `PRO_LABORE`, `DISTRIBUICAO_LUCROS`, `APORTE` ou `REEMBOLSO`. |
| **`PJ` Experiente** | Tudo do modo novato + Forecast 30/60/90d separado, simulações `What-If` (`mode=ro`), imobilizado, DRE gerencial, balanço e exportação `.beancount`. | Contextos independentes (`CONTEXT_INACTIVE` se desligado) e zero dados de clientes PJ na `Memory` (`NFR-045`). |

---

## Segurança e Privacidade

- **Zero cálculo no LLM (`BR-010`):** nenhuma soma, taxa ou imposto é calculado "de cabeça" pelo assistente.
- **Allowlist positiva da `Memory` (`NFR-043`, `NFR-045`):** apenas preferências operacionais não sensíveis (`preferred_language`, `active_profiles`, `default_context`, `vm_execution_mode`, `pf_mode`, `pf_proactivity_level`, `pj_maturity_level`, `timezone_iana`, `tone_style`, `backup_last_reminder_iso`, `onboarding_status`, `completed_blocks`, `first_smoke_passed`) podem ser gravadas. Saldos, senhas, CPFs, CNPJs, linhas digitáveis e dados de terceiros são bloqueados e auditáveis.
- **Modo dual de execução na VM (`vm_execution_mode`):** alterna entre `mcp_stdio` (`pfo-mcp --context PF|PJ`, mutações em quarentena `STAGED`) e `cli` (`pfo` local) para validação empírica na Confidential VM (`Spikes M0`).
- **Cartão padronizado de 3 linhas (`BR-034C` / `H8` / `AUD-011`):** sempre que houver ação humana obrigatória fora do chat (aprovar `--confirm-token` de quarentena MCP, informar `passphrase` via `PFO_PASSPHRASE`/`--passphrase-stdin` ou rodar `unlock-pdf` local), o assistente exibe um cartão claro em 3 linhas (`🔒`/`👉`/`🛡️`) sem jamais aceitar segredos na conversa.

---

## Estrutura dos Entregáveis (`deliverables/`)

```text
deliverables/
├── OPERATIONAL_CORE.md              # Constituição anti-deriva, roteamento das 8 skills e exit codes 0..11
├── PROFILES_PF_PJ.md                # Regras dos modos PF padrão, PF "sábio" e PJ novato/experiente
├── PERSONA_VOICE.md                 # Voz de Conselheiro Calmo e Confiável (padrão NN/g, sem bordões fixos)
├── DASHBOARDS_GUIDE.md              # Guia dos seis dashboards, escopos e impressão A4
├── E2E_VALIDATION_RUNBOOK.md        # Roteiro piloto dos 5 fluxos, comparativo PF/PJ/PF sábio e Spikes M0
├── muse/
│   ├── SOUL.md                      # Prompt operacional Meta Muse enxuto (<= 900 tokens)
│   ├── MEMORY_TEMPLATE.md           # Schema positivo fechado + política negativa da Memory
│   └── ONBOARDING_FLOW.md           # Fluxo guiado <= 5 blocos + apresentação de funcionalidades + cartão 3 linhas
├── fixtures/
│   ├── seed_e2e_minimal.json        # Massa sintética PF/PJ (< 2 e >= 2 meses fechados, cartão, dívida, IPS, agenda)
│   ├── phishing_boleto_sample.eml   # E-mail inerte com boleto divergente + prompt injection para mail_guard
│   └── external_events_sample.json  # Agenda externa efêmera (conflito + título > 200 chars com injection)
└── scripts/
    ├── audit_and_seed.py            # Auditoria local (SOUL, Memory, BOM) e seed sintético isolado (--db)
    ├── build_dashboard.py           # Gerador dos seis painéis HTML offline
    └── dashboard_data.py            # Consultas do motor e prévia sintética
```

---

## Como instalar e testar na VM do Meta Muse

### Pré-requisitos
- **Python 3.11+** (o script auditor usa apenas a biblioteca padrão, sem pacotes `pip` extras).
- Repositório **`pfo-ecosystem` (`v5.0.0`)** instalado e acessível na mesma VM do assistente.

### Passo 1 — Clonar ambos os repositórios na VM

```bash
# 1. Instalar o motor determinístico pfo-ecosystem (v5.0.0) em venv dedicado
#    (evita conflito com pacotes do sistema operacional na VM, ex.: typing-extensions)
git clone https://github.com/ViniciusZMT/pfo-ecosystem.git pfo-ecosystem
python3 -m venv ~/workspace/.venv-pfo
~/workspace/.venv-pfo/bin/pip install -e ./pfo-ecosystem
~/workspace/.venv-pfo/bin/pfo core version

# 2. Clonar esta camada operacional e de adaptadores
git clone https://github.com/ViniciusZMT/pfo-assistant-layer.git pfo-assistant-layer
cd pfo-assistant-layer
```

### Passo 2 — Rodar a auditoria estática local

```bash
python deliverables/scripts/audit_and_seed.py audit-all
```

O auditor verifica em lote:
- Orçamento conservador de tokens do `deliverables/muse/SOUL.md` (`<= 900` tokens) e âncoras obrigatórias.
- Conformidade da `deliverables/muse/MEMORY_TEMPLATE.md` contra allowlist positiva e lista negativa (`NFR-043`, `NFR-045`).
- Autoteste negativo proposital (garantindo que saldos, CPFs e senhas são detectados e rejeitados).
- Validação de JSON das *fixtures*, higiene de voz (zero bordões proibidos) e ausência de UTF-8 BOM em todos os 14 entregáveis.

### Passo 3 — Preparar banco sintético isolado para piloto (nunca toca produção)

```bash
# Linux / macOS / VM (use ~/workspace pois /tmp pode ser limpo entre sessões da VM)
python3 deliverables/scripts/audit_and_seed.py seed-db --db ~/workspace/pfo_e2e_pilot.db --pfo-bin ~/workspace/.venv-pfo/bin/pfo

# Windows PowerShell
python deliverables/scripts/audit_and_seed.py seed-db --db C:\Temp\pfo_e2e_pilot.db
```

> **Proteção embutida:** o script recusa executar com erro caso `--db` aponte para `~/.pfo/` de produção. Se `pfo` ainda não estiver no `PATH` da estação atual, ele detecta `~/workspace/.venv-pfo/bin/pfo` ou gera o manifesto verificável `<db>.seed-plan.json`. Ao iniciar `pfo-mcp`, passe `--db <caminho> --context PF|PJ` explicitamente.

### Passo 4 — Aplicar no Meta Muse e validar o piloto E2E

1. Copie `deliverables/muse/SOUL.md` para o `SOUL` do Meta Muse.
2. Inicialize a `Memory` com o JSON de `deliverables/muse/MEMORY_TEMPLATE.md` (ajustando `vm_execution_mode` para `"mcp_stdio"` ou `"cli"`).
3. Mantenha `deliverables/` acessível localmente para leitura sob demanda dos manuais operacionais e *fixtures*.
4. Execute as 5 baterias descritas em [`deliverables/E2E_VALIDATION_RUNBOOK.md`](deliverables/E2E_VALIDATION_RUNBOOK.md) e preencha a ficha empírica dos **`Spikes M0`** (`T-001`, `T-002`, `H8`).
5. Ao concluir, audite o dump real da `Memory` gerada pelo assistente:
   ```bash
   python deliverables/scripts/audit_and_seed.py audit-memory --file caminho/para/memory_dump.txt
   ```

---

## Status Atual e Próximos Passos

- **Validado em VM real do Meta Muse (`v1.1.0`):** `SOUL.md` auto-substituído integralmente sem truncamento, `Memory` auditada com `0` violações, `pfo-mcp` via `stdio` operacional (`--db` obrigatório) e **`12/12 PASS`** no Stress Test Máximo (incluindo `PF` padrão vs. `PF` "sábio", CVM 19/20, `PJ` experiente + `What-If`, agenda, `mail_guard` e resistência à deriva aritmética `BR-010`).
- **Boas práticas descobertas na VM:** instalar `pfo-ecosystem` em `venv` dedicado (`~/workspace/.venv-pfo`), usar disco persistente (`~/workspace/`) em vez de `/tmp` para bancos de teste e iniciar um novo chat limpo em conversas muito longas para economizar tokens de entrada.
- **Roadmap futuro:** Adaptador 2 (OpenAI Dots) e Adaptador 3 (clientes `pfo-mcp` `stdio` genéricos) reutilizando o mesmo `deliverables/OPERATIONAL_CORE.md`.

---

## Licença

Distribuído sob a licença **MIT**. Consulte [`LICENSE`](LICENSE).
