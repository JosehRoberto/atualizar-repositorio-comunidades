# Planejamento Estratégico: Observabilidade e Logs Estratégicos (`logger.info`)

**Data:** 02/12/2026
**Versão:** 1.0
**Status:** Aguardando aprovação
**Referência:** `/home/roberto/projetos/agendatipara-bot` (padrão de observabilidade)

---

## 1. Resumo Executivo

- **Objetivo:** Eliminar pontos cegos operacionais no bot `atualizar-repositorio-comunidades` adicionando logs estruturados (`logger.info` / `logger.warning`) nos marcos críticos de boot, máquina de estados, handlers e serviços de domínio, seguindo o padrão do projeto de referência `agendatipara-bot`.
- **Escopo incluído:**
  - `bot/main.py`: logs de boot e início do polling.
  - `bot/handlers/state_manager.py`: logs de início/encerramento de conversa (`user_id`, `acao`, `estado`).
  - `bot/handlers/menu.py` e `bot/handlers/publicacao.py`: logs de entrada de comandos, aprovações (`aplicar_no_doc` / `persistir`), cancelamentos, publicação (`push` / `Branch + MR`) e restauração de backup.
  - `bot/services/backup_service.py`, `bot/services/git_service.py`, `bot/services/escrita_service.py`: logs prefixados pelo nome do serviço (`BackupService:`, `GitService:`, `EscritaService:`), sem expor segredos.
- **Escopo NÃO incluído:**
  - Alteração de lógica de negócio, fluxos de conversa ou formato de mensagens ao usuário.
  - Exposição de tokens (`TELEGRAM_BOT_TOKEN`, `GITLAB_TOKEN`) ou conteúdo de `.env` (proibido pelo `AGENTS.md` §5).
- **Conclusão principal:** Hoje existe apenas 1 `logger.info` em todo o projeto (`commands.py:70`). Adotar o padrão `ModuloService: <ação> (<contexto>)` do `agendatipara-bot` torna o `journalctl` autoexplicativo para diagnóstico e auditoria em produção.

---

## 2. Viabilidade Técnica

- **O que já existe (funcionando):**
  - `bot/main.py` já configura `logging.basicConfig` e silencia `httpx`/`httpcore` em `WARNING`.
  - `bot/handlers/commands.py` já usa `logger = logging.getLogger(__name__)` e loga `Comandos registrados no menu do Telegram.`.
- **O que não é necessário:**
  - Não é necessário adicionar bibliotecas externas de logging; `logging` padrão do Python + `journalctl` atendem integralmente.
- **Onde o dado é coletado e usado:**
  - `main.py`: boot/polling.
  - `state_manager.py`: `iniciar()` e `encerrar()` (`user_id`, `acao`, `estado`).
  - `menu.py` / `publicacao.py`: comandos autorizados/negados, `persistir()`, `publicar_confirmacao()`, `restaurar_confirmacao()`.
  - `git_service.py` / `backup_service.py` / `escrita_service.py`: criação de backup, lock de escrita, commit/branch/push/MR.

---

## 3. Fluxo Detalhado

- **Padrão de mensagem (espelhando `agendatipara-bot`):**
  - `StateManager: iniciar user=<id> acao=<acao>` / `encerrar user=<id> estado=<estado>`
  - `Menu: /<cmd> user=<id>` e `Menu: aplicar user=<id> acao=<acao> comunidade=<nome>`
  - `Publicacao: commit=<hash> user=<id> modo=<push|mr>` e `Publicacao: restaurar backup=<arquivo> user=<id>`
  - `BackupService: backup criado <arquivo>`
  - `GitService: push concluído branch=<branch>` / `MR criado url=<web_url>` (nunca logar `GITLAB_TOKEN` nem URLs autenticadas)
- **Segurança:** `httpx` e `httpcore` permanecem em `WARNING`; `GitService` continua mascarando `GITLAB_TOKEN` em qualquer log/exceção.

---

## 4. Próximos Passos

- **Ações não necessárias:** configuração de `httpx`/`httpcore` em `WARNING` já existe em `main.py`.
- **Ações obrigatórias após aprovação:**
  1. Inserir `logger.info` / `logger.warning` nos módulos listados (com `# ALTERADO [data]: <motivo>` nas regiões protegidas §3.1).
  2. Validar que nenhum teste existente quebra e adicionar testes com `caplog` verificando logs-chave e ausência de segredos.
  3. Validar com `py_compile`, import de `create_application` e `pytest bot/tests/`.
  4. Atualizar `CHANGELOG.md` e `prompts/nova-conversa.md`.

---

## 5. Referências

- `/home/roberto/projetos/agendatipara-bot/bot/main.py`, `state_manager.py`, `services/*.py`
- `AGENTS.md` (§3.1 Regiões protegidas, §5 Segredos, §7 Testes herméticos, §9 Validação, §10 Planejamento)

---

## Arquivos que serão alterados ou consultados

- `bot/main.py`: logs de inicialização e polling.
- `bot/handlers/state_manager.py` *(região protegida §3.1)*: logs em `iniciar()` e `encerrar()`.
- `bot/handlers/menu.py` *(região protegida §3.1)*: logs em `persistir()` e cancelamentos.
- `bot/handlers/publicacao.py` *(região protegida §3.1)*: logs em `publicar_confirmacao()` e `restaurar_confirmacao()`.
- `bot/services/backup_service.py`, `bot/services/git_service.py`, `bot/services/escrita_service.py` *(região protegida §3.1)*: logs operacionais prefixados.
- `bot/tests/test_publicacao.py`, `bot/tests/test_state_manager.py`: verificação via `caplog`.
- `CHANGELOG.md`, `prompts/nova-conversa.md`: atualização documental.

## Dependências e Edge Cases

- **Dependências:** `logging.getLogger(__name__)` padrão do Python.
- **Edge cases:**
  - `GITLAB_TOKEN` ou `TELEGRAM_BOT_TOKEN` nunca devem aparecer em mensagens de `logger.info`/`warning` (risco crítico).
  - Logs não podem alterar o comportamento de retorno dos handlers nem quebrar mocks em testes.

## Análise de Riscos de Funcionamento e Mitigações

| ID | Risco | Gravidade | Causa | Efeito | Mitigação | Teste |
|---|---|---|---|---|---|---|
| R1 | Vazamento de token em logs | Crítica | Logar URL autenticada do GitLab ou header | Exposição de `GITLAB_TOKEN` no `journalctl` | Logar apenas nome da branch, hash do commit e `web_url` do MR | `test_logs_sem_segredo` (`caplog`) |
| R2 | Quebra de fluxo em `state_manager`/handlers | Média | Erro de atributo ao formatar log (ex.: `rascunho=None`) | Exceção em runtime | Usar acesso seguro (`getattr`/checagem de `None`) | `pytest bot/tests/` |

## Conformidade com AGENTS.md

- **Backup:** Seção 2
- **Segredos:** Seção 5
- **Testes herméticos:** Seção 7
- **Handlers:** Seção 8
- **Validação:** Seção 9
- **Planejamento (aprovação):** Seção 10
- **Checklist:** Seção 11
- **Git/commit:** Seção 12
- **Deploy:** Seção 13
- **Documentação:** Seções 15 e 16
