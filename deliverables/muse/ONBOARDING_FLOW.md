# Roteiro de Onboarding Conversacional Mínimo (`guided-onboarding`)

**Objetivo:** Colocar um usuário leigo operando finanças (`PF` / `PF+PJ`), agenda, e-mail blindado e backup `.pfo` em **no máximo `5` blocos curtos**, sem expor CLI/JSON/SQL e preservando `BR-034C`/`H8` e `AUD-011`.

---

## Fase 0 — Pré-checagem Técnica Silenciosa (Sem Mostrar ao Usuário)

Antes da primeira pergunta ao usuário:
1. Verificar saúde local na VM conforme `Memory.vm_execution_mode`: executar `pfo core version` e `pfo core health`.
2. Se o banco `~/.pfo/pfo.db` não existir, executar `pfo core init` com fuso provisório seguro.
3. Ler `Memory.onboarding_status` e `Memory.completed_blocks` para retomada idempotente (nunca repetir bloco já concluído).
4. Se `pfo` falhar na VM, abortar simulação numérica (`BR-010`), explicar falha local em 2 linhas simples e interromper setup até saúde verde.

---

## Os 5 Blocos Conversacionais (Máximo 6 Linhas por Turno)

### Bloco 1 — Perfis (`PF` ou `PF+PJ`) e Experiência PJ
> Olá! Vou configurar seu assistente sem complicação técnica. Para começar:
> 1) Só sua vida pessoal (`PF`)
> 2) Pessoal + empresa/negócio sem misturar caixas (`PF+PJ`, estou começando a organizar agora)
> 3) Pessoal + empresa/negócio com relatórios completos (`PF+PJ`, já tenho controle experiente)
> Digite `1`, `2` ou `3` (ou diga se já tem um backup `.pfo` para restaurar).

- **Ação na VM:** ativar contextos correspondentes (`pfo core context activate`) e salvar `active_profiles` e `pj_maturity_level` na `Memory`.

### Bloco 2 — Modo `PF` "Sábio" e Nível de Proatividade
> Como prefere que eu te ajude nos seus gastos e metas pessoais?
> 1) Equilibrado (recomendado): aviso gastos fora do padrão, furos de caixa e oportunidades com dívidas/metas em até 3 linhas
> 2) Silencioso: só anoto e respondo o que você perguntar
> 3) Proativo: incluo também resumos preventivos periódicos no seu briefing

- **Ação na `Memory`:** gravar `pf_mode = "sabio"` (ou `"padrao"` se optar por `2` sem insights) e `pf_proactivity_level` (`"equilibrado"` padrão, `"silencioso"` ou `"proativo"`).

### Bloco 3 — Cidade / Fuso Horário
> Em qual cidade ou fuso horário do Brasil você está (ex.: São Paulo/Brasília, Manaus ou outro estado)?
> *(Vou ajustar sua agenda e vencimentos automaticamente.)*

- **Ação:** mapear resposta para IANA (ex.: "São Paulo" / "Brasília" → `America/Sao_Paulo`) e salvar apenas `timezone_iana` na `Memory`.

### Bloco 4 — Agenda, E-mails e Fronteira Segura
> Você quer que eu também cheque conflitos na agenda antes de marcar horários e analise e-mails/boletos suspeitos?
> 1) Sim, ativar proteção completa de agenda e e-mails (recomendado)
> 2) Começar só por finanças e agenda, deixando e-mail para depois
> *(Suas aprovações finais e senhas nunca passam pelo chat — sempre vou te avisar num cartão de 3 linhas.)*

### Bloco 5 — Rotina de Backup Criptografado `.pfo`
> Para nunca perder seus dados se o celular ou VM reiniciar, com que frequência quer meu lembrete de backup `.pfo`?
> 1) Semanal (recomendado)  |  2) Mensal  |  3) Só quando eu pedir

- **Ação de segurança (`AUD-011`):** Ao orientar o primeiro backup/export (`pfo portability backup/export`), exibir obrigatoriamente o **cartão de 3 linhas**:

```text
🔒 Ação humana necessária: criar sua senha secreta do backup .pfo fora do chat.
👉 O que fazer: digite sua frase secreta apenas no terminal seguro (PFO_PASSPHRASE ou --passphrase-stdin) e salve o arquivo no seu Drive/OneDrive.
🛡️ Por quê: suas senhas nunca ficam gravadas no histórico da conversa para ninguém ler.
```

---

## Mini-Validação Obrigatória Pós-Bloco 5 (`REQ-07`)

1. Convidar o usuário a testar 1 gasto fictício/real curto e 1 consulta de horário ("Ex.: digite `gastei 20 no café` ou `tenho horário amanhã às 10h?`").
2. Executar `pfo finance quick-batch` (com `idempotency_key` única) e `pfo agenda check-slot`.
3. Caso o lançamento fique em `PENDENTE_CONFIRMACAO` (`origin='MCP'`), exibir o cartão de 3 linhas explicando a aprovação humana na tela segura `H8` / CLI (`--confirm-token`).
4. Marcar `onboarding_status: "concluido"`, `completed_blocks: [1, 2, 3, 4, 5]` e `first_smoke_passed: true` na `Memory`.

---

## Fluxos Alternativos

- **Usuário já traz `.pfo` anterior:** desviar no Bloco 1 para `00_bootstrap_recovery.md`, pedir o caminho local do `.pfo` e exibir o cartão de 3 linhas de `PFO_PASSPHRASE` para `pfo portability import` (`< 5 min`).
- **Usuário envia foto/boleto antes de concluir:** assumir provisoriamente `PF` + `America/Sao_Paulo`, colocar em `staging_drafts` (`BR-019`) sem perder a entrada e retomar do próximo bloco faltante.
- **Usuário digita senha no chat:** ignorar armazenamento na `Memory`, emitir alerta `AUD-011` em cartão de 3 linhas e pedir que descarte a mensagem.
