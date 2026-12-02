# Planejamento Estratégico: Menu `/comandos` de Manutenção Segura

**Data:** 02/12/2026
**Versão:** 1.0
**Status:** Aguardando aprovação explícita (§10 do `AGENTS.md`)
**Foco:** Execução segura de comandos Git de manutenção em `repositorio/` via Telegram (`/comandos`), seguindo o modelo de segurança do `agendatiparamnt-bot`.

---

## 1. Resumo Executivo

- **Objetivo:** Disponibilizar o comando `/comandos` no bot `@atualizar_repositorio_bot` com um menu de botões inline para operações seguras de manutenção do clone local `repositorio/`, eliminando a necessidade de acesso SSH para diagnósticos e destravamentos rotineiros.
- **Escopo — o que É incluído:**
  - Executor seguro (`runner_service.py` ou extensão controlada em `git_service.py`) usando `asyncio.create_subprocess_exec` com listas fixas (`shell=False`, sem `sudo`).
  - Menu `/comandos` com ações em whitelist:
    1. **📊 Status do repositório** (`git status --short` + branch + commits à frente/atrás);
    2. **🔄 Sincronizar com remoto** (`fetch` + `pull --rebase --autostash`);
    3. **📜 Últimos commits** (`git log -n 5 --oneline`);
    4. **🧹 Descartar alterações não salvas** (`git restore` com confirmação explícita e backup prévio obrigatório se o `README.md` estiver modificado);
    5. **🤖 Diagnosticar último erro (IA)** (quando houver falha, envia erro + `status` para `diagnosticar_erro_git()`).
- **Escopo — o que NÃO é incluído:**
  - Execução de comandos arbitrários digitados pelo usuário (zero shell livre).
  - Uso de `sudo` ou reinício do `systemd` pelo próprio bot.
  - Alteração direta do `README.md` fora dos fluxos já existentes.
- **Conclusão principal:** O modelo de whitelist por botões + `shell=False` + `asyncio.Lock` + backup prévio garante autonomia operacional no Telegram sem abrir brechas de segurança.

---

## 2. Viabilidade Técnica

- **O que já existe (funcionando):**
  - `git_service.py` já possui `status()`, `fetch()`, `pull_rebase()` (com `--autostash`), `commits_pendentes()` e mascaramento de `GITLAB_TOKEN`.
  - `escrita_service.py` já fornece `lock_escrita()` (`asyncio.Lock`) e `ocupado()`.
  - `backup_service.py` já cria backups com timestamp em `backup/`.
  - `llm_assistente_service.py` já possui `diagnosticar_erro_git()`.
- **O que será adicionado:**
  - Novo handler `/comandos` (em `bot/handlers/manutencao.py` ou `publicacao.py`) registrado em `commands.py` (`COMANDOS_MENU` + `create_application()`).
  - Método `ultimos_commits(limite=5)` e `descartar_alteracoes()` em `git_service.py` (usando `subprocess.run` com lista fixa, `shell=False`).
- **Impacto em cada módulo:**
  - `bot/services/git_service.py` (região protegida §3.1): novos métodos de leitura (`ultimos_commits`) e limpeza controlada (`descartar_alteracoes`).
  - `bot/handlers/commands.py` (região protegida §3.1): inclusão de `("comandos", "Comandos de manutenção segura")` em `COMANDOS_MENU` e registro do handler.
  - `bot/handlers/manutencao.py` (novo): fluxo `/comandos` com botões inline e confirmação para `descartar_alteracoes`.

---

## 3. Fluxo Detalhado

1. Usuário autorizado envia `/comandos`.
2. Bot verifica `TELEGRAM_ALLOWED_USER_IDS` e exibe teclado inline:
   - `[📊 Status]` `[🔄 Sincronizar]`
   - `[📜 Últimos commits]` `[🧹 Descartar alterações]`
   - `[❌ Fechar]`
3. Ao clicar em **Status**, **Sincronizar** ou **Últimos commits**:
   - Verifica `escrita_service.ocupado()` e adquire `escrita_service.lock_escrita()`.
   - Executa a operação em `repositorio/` e exibe o resultado sanitizado (sem tokens).
   - Se ocorrer `GitError` e `Config.llm_habilitada()`, anexa o diagnóstico da IA (`🤖 Diagnóstico (IA):`).
4. Ao clicar em **🧹 Descartar alterações**:
   - Exibe confirmação explícita (`✅ Confirmar descarte` / `❌ Cancelar`).
   - Se confirmado: cria backup prévio do `README.md` (`backup_service`), executa `git restore .`, registra no `historico.jsonl` e informa o caminho do backup.

---

## 4. Próximos Passos

1. Aprovação explícita deste planejamento (§10 do `AGENTS.md`).
2. Implementar `ultimos_commits()` e `descartar_alteracoes()` em `bot/services/git_service.py`.
3. Criar `bot/handlers/manutencao.py` e registrar `/comandos` em `bot/handlers/commands.py`.
4. Criar testes herméticos em `bot/tests/test_manutencao.py` (mockando `subprocess.run`, `backup_service` e Telegram).
5. Validar com `py_compile`, import de `create_application` e `pytest bot/tests/ -q`.
6. Atualizar `CHANGELOG.md` e `prompts/nova-conversa.md`.

---

## 5. Referências

- [AGENTS.md](file:///home/roberto/projetos/atualizar-repositorio-comunidades/AGENTS.md) — Regras de backup, regiões protegidas, testes herméticos e Git.
- [docs/requisitos.md](file:///home/roberto/projetos/atualizar-repositorio-comunidades/docs/requisitos.md) — Escopo do projeto.
- Referência de segurança: `/home/roberto/projetos/agendatiparamnt-bot/AGENTS.md` e `bot/services/runner.py`.

---

## 6. Conformidade com AGENTS.md

- **Backup (Seção 2):** Backup obrigatório em `backup/` antes de qualquer `git restore` que afete `README.md`.
- **Regiões protegidas (Seção 3.1):** Comentário `# ALTERADO [data]: <motivo>` em `git_service.py` e `commands.py`.
- **Testes herméticos (Seção 7):** Mock completo de `subprocess.run` e API do Telegram; zero rede.
- **Handlers e ConversationHandler (Seção 8):** Callbacks de `/comandos` com prefixo próprio (`mnt_`) tratados no handler dedicado, sem conflitar com o `ConversationHandler` principal.
- **Validação (Seção 9):** `py_compile`, `create_application` e `pytest bot/tests/`.

---

## 7. Análise de Riscos de Funcionamento e Mitigações

| ID | Risco | Gravidade | Causa potencial | Efeito observável | Mitigação (Requisito de Aceite) | Teste de regressão |
|---|---|---|---|---|---|---|
| **R1** | Injeção de comando ou execução arbitrária | **Alta** | Uso de `shell=True` ou entrada de texto livre | Execução indevida no host | **R1:** Apenas lista fixa de argumentos (`shell=False`) acionada por callbacks em whitelist. | Teste garantindo que nenhum comando usa `shell=True`. |
| **R2** | Perda de edições no `README.md` ao descartar alterações | **Alta** | `git restore` sem backup prévio | Perda definitiva de trabalho não publicado | **R2:** Confirmação explícita em botão + backup obrigatório via `backup_service` antes do `restore`. | Teste verificando criação de `.bak` antes do `restore`. |
| **R3** | Condição de corrida com `/nova`, `/editar` ou `/publicar` | **Média** | Execução simultânea em `repositorio/` | Estado inconsistente do Git | **R3:** Verificação de `ocupado()` e uso obrigatório de `escrita_service.lock_escrita()`. | Teste verificando recusa quando `ocupado()` é `True`. |
| **R4** | Vazamento de `GITLAB_TOKEN` na saída de erro | **Alta** | Erro do `git` exibido bruto no Telegram | Exposição de credencial | **R4:** Uso exclusivo do mascaramento já existente em `git_service.py`. | Teste verificando mascaramento de token em `GitError`. |

**Risco residual aceito:** Operações de manutenção que exijam privilégios fora de `repositorio/` (como `systemctl restart`) continuam sendo feitas via SSH pelo mantenedor.

---

## Arquivos que serão alterados ou consultados

**Novos arquivos:**
- `bot/handlers/manutencao.py`
- `bot/tests/test_manutencao.py`

**Arquivos alterados:**
- `bot/services/git_service.py` (região protegida §3.1)
- `bot/handlers/commands.py` (região protegida §3.1)
- `CHANGELOG.md`, `prompts/nova-conversa.md`

**Arquivos consultados:**
- `AGENTS.md`, `bot/services/escrita_service.py`, `bot/services/backup_service.py`

---

## Dependências e Edge Cases

- **Dependências:** Nenhuma dependência externa nova.
- **Edge cases:**
  - **EC1 — Usuário não autorizado:** bloqueio imediato via `TELEGRAM_ALLOWED_USER_IDS`.
  - **EC2 — Bot ocupado (`ocupado() == True`):** informa que há outra operação em andamento.
  - **EC3 — `repositorio/` já limpo ao pedir descarte:** informa que não há alterações pendentes sem criar backup desnecessário.
