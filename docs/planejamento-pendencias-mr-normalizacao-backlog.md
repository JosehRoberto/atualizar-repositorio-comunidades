# Planejamento Estratégico: Fluxo de Branch/MR, Normalização do Marcador e Backlog do `/validar`

**Data:** 02/12/2026
**Versão:** 1.0
**Status:** Aguardando aprovação
**Referência:** `prompts/nova-conversa.md` (§9, itens 5, 6 e 7)

---

## 1. Resumo Executivo

- **Objetivo:** Planejar a resolução das 3 pendências restantes do roadmap (`v0.9.0`):
  1. **Fluxo de branch / Merge Request** como alternativa ao `push` direto em `/publicar`.
  2. **Normalização inicial do marcador `:triangular_flag_on_post:`** no clone `repositorio/README.md` (deixando apenas **Divas Digitais** marcada).
  3. **Revisão do backlog do `🧩 Validar README`** (URL do Discord repetida entre *AWS User Group Castanhal* e *XibéSec*; marcador múltiplo).
- **Escopo incluído:**
  - Opção de publicar via **Branch + Merge Request** no fluxo `/publicar` (`bot/handlers/publicacao.py` + `bot/services/git_service.py`), mantendo o `push` direto como opção.
  - Execução controlada da normalização do marcador `:triangular_flag_on_post:` para **Divas Digitais** e saneamento do backlog apontado pelo `/validar` com backup prévio obrigatório.
- **Escopo NÃO incluído:**
  - Alteração de outras seções/linhas do `README.md` além do marcador e da URL duplicada (alteração cirúrgica).
  - Deploy automático via commit (deploy continua via `sudo systemctl restart`).
- **Conclusão principal:** `git_service.py` já possui `criar_branch` e `criar_merge_request` implementados; a evolução exige apenas integrá-los ao fluxo de confirmação de `/publicar` e executar a higienização inicial do README sob backup e lock.

---

## 2. Viabilidade Técnica

- **O que já existe (funcionando):**
  - `bot/services/git_service.py`: métodos `criar_branch(nome_branch)` e `criar_merge_request(branch, titulo, descricao)` (API v4 GitLab, header `PRIVATE-TOKEN`).
  - `bot/services/readme_service.py`: `ReadmeDoc.normalizar_marcador("Divas Digitais")` já implementado e testado.
  - `bot/services/validacao_service.py`: `validar_readme()` já detecta marcador múltiplo e URLs duplicadas.
  - `bot/handlers/publicacao.py`: `/publicar` já opera sob `asyncio.Lock` (`escrita_service.lock_escrita()`), faz commit local e `pull --rebase`.
- **O que não é necessário:**
  - Reimplementar autenticação GitLab ou parser de README.
- **Onde o dado é coletado e usado:**
  - Em `PUBLICAR_CONFIRMACAO` (`bot/handlers/publicacao.py`), o usuário escolhe entre **Push direto (`master`)** ou **Criar Branch + MR**.
  - Na normalização/backlog, o dado é o próprio `repositorio/README.md` (com backup prévio em `backup/`).

---

## 3. Fluxo Detalhado

### 3.1 Fluxo de Branch / Merge Request (`/publicar`)

- **Estados envolvidos (`bot/handlers/state_manager.py`):**
  - `Acao.PUBLICAR`: mantém `EstadoConversa.PUBLICAR_CONFIRMACAO`. Não há necessidade de novos estados se a escolha for feita diretamente nos botões de confirmação:
    - `✅ Push direto (master)` (`pub_ok`)
    - `🔀 Criar Branch + MR` (`pub_mr`)
    - `❌ Cancelar` (`pub_cancelar`)
- **Sequência quando `pub_mr` é selecionado:**
  1. Sob `escrita_service.lock_escrita()`:
     - Commita alterações pendentes (se houver) via `servico.commit(...)`.
     - Gera nome de branch determinístico com timestamp (`atualizacao/YYYYMMDD-HHMMSS`).
     - Cria a branch (`servico.criar_branch(branch)`), faz `push` da branch (`servico.push(branch)`) e abre o MR (`servico.criar_merge_request(branch, titulo, descricao)`).
     - Registra no `historico_service` e retorna o link do MR ao usuário.
     - Retorna a working tree local para `master` após o push da branch.

### 3.2 Normalização do Marcador & Backlog do `/validar`

1. **Backup obrigatório:** `backup/README_YYYYMMDD_HHMMSS.bak` antes de qualquer alteração.
2. **Normalização do marcador:** executar `doc.normalizar_marcador("Divas Digitais")` (ou aguardar a primeira inserção via `/nova`, que já normaliza).
3. **URL duplicada (*AWS User Group Castanhal* vs *XibéSec*):** consultar o usuário sobre qual das duas comunidades deve manter/corrigir a URL do Discord antes de editar.
4. **Validação:** rodar `/validar` (ou `validar_readme(doc)`) confirmando 0 erros.

---

## 4. Próximos Passos

- **Ações não necessárias:** `git_service.criar_branch`, `git_service.criar_merge_request` e `readme_service.normalizar_marcador` já estão prontos.
- **Ações obrigatórias após aprovação:**
  1. Implementar opção `pub_mr` em `bot/handlers/publicacao.py` (região protegida §3.1).
  2. Adicionar testes herméticos em `bot/tests/test_publicacao.py` (mockando `criar_branch`, `push`, `criar_merge_request`).
  3. Validar com `py_compile`, import de `create_application` e `pytest bot/tests/`.
  4. Executar normalização/backlog do `repositorio/README.md` com backup prévio (após confirmação da URL do Discord).
  5. Atualizar `CHANGELOG.md` e `prompts/nova-conversa.md`.

---

## 5. Referências

- `docs/requisitos.md` (§2.5 Marcador, §2.7 Git/GitLab, §2.8 Validações)
- `prompts/nova-conversa.md` (§9 Próximos Passos)
- `AGENTS.md` (§2 Backup, §3.1 Regiões protegidas, §5 Segredos, §7 Testes, §10 Planejamento)

---

## Arquivos que serão alterados ou consultados

- `bot/handlers/publicacao.py` *(região protegida §3.1 — `# ALTERADO [data]: <motivo>`)*: adicionar botão e handler `pub_mr` (Branch + MR).
- `bot/services/git_service.py` *(consulta / eventual ajuste de retorno para checkout de volta à `master`)*.
- `bot/tests/test_publicacao.py`: testes herméticos para publicação via Branch + MR e tratamento de erro da API GitLab.
- `repositorio/README.md` *(com backup prévio em `backup/`)*: normalização do marcador e correção da URL duplicada (mediante confirmação).
- `CHANGELOG.md`, `prompts/nova-conversa.md`: atualização documental.

## Dependências e Edge Cases

- **Dependências:** `GITLAB_TOKEN` com escopo `api` e `write_repository` (já validado); `asyncio.Lock` em `escrita_service`.
- **Edge cases:**
  - Falha no `push` da branch ou na criação do MR: deve mascarar token em logs/mensagens e retornar o repositório local para `master`.
  - Branch com mesmo nome já existente: timestamp `YYYYMMDD-HHMMSS` minimiza colisão.
  - Concorrência: execução protegida pelo `lock_escrita()`.

## Análise de Riscos de Funcionamento e Mitigações

| ID | Risco | Gravidade | Causa | Efeito | Mitigação | Teste |
|---|---|---|---|---|---|---|
| R1 | Repositório local ficar preso na branch temporária após MR | Alta | `criar_branch` faz checkout para a nova branch e não volta para `master` | Próximas edições/publicações ocorreriam fora de `master` | Fazer checkout de volta para `master` em bloco `finally` após `push`/MR | `test_publicar_mr_retorna_para_master` |
| R2 | Vazamento de `GITLAB_TOKEN` em erro de MR/push | Crítica | Exceção de `requests` ou `git` contendo URL/header | Exposição de credencial | Usar `git_service` que já mascara token e capturar `GitError` | `test_publicar_mr_erro_mascara_token` |
| R3 | Edição do README sem backup prévio | Alta | Escrita direta em `repositorio/README.md` | Perda de estado anterior | Criar `backup/README_YYYYMMDD_HHMMSS.bak` antes de qualquer escrita | Verificação manual + `backup_service` |

## Conformidade com AGENTS.md

- **Backup:** Seção 2
- **Testes herméticos:** Seção 7
- **Handlers:** Seção 8
- **Validação:** Seção 9
- **Planejamento (aprovação):** Seção 10
- **Checklist:** Seção 11
- **Git/commit:** Seção 12
- **Deploy:** Seção 13
- **Documentação:** Seções 15 e 16
