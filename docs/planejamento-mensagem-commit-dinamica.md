# Planejamento Estratégico: Mensagem de Commit Dinâmica no `/publicar`

**Data:** 02/12/2026
**Versão:** 1.0
**Status:** Aguardando aprovação
**Referência:** `bot/handlers/publicacao.py`, `bot/services/historico_service.py`

---

## 1. Resumo Executivo

- **Objetivo:** Substituir a mensagem de commit fixa (`MENSAGEM_COMMIT = "Atualiza comunidades via bot"`) no `/publicar` por uma mensagem dinâmica derivada das operações registradas no `historico_service` desde o último commit.
- **Escopo incluído:**
  - Leitura dos registros recentes de `historico_service.ler_historico()` em `bot/handlers/publicacao.py`.
  - Geração de mensagem descritiva (ex.: `"Adicionada <Comunidade> em <Seção>"`, `"Editada <Comunidade>"`, `"Removida <Comunidade>"` ou resumo múltiplo se houver mais de uma operação não publicada).
  - Fallback seguro para `MENSAGEM_COMMIT` quando não houver registro aplicável no histórico.
- **Escopo NÃO incluído:**
  - Alteração do formato do arquivo `historico.jsonl`.
  - Alteração no `git_service.commit()`.
- **Conclusão principal:** O `historico_service` já grava `acao`, `comunidade`, `secao` e `commit` em cada operação; basta um helper puro `_montar_mensagem_commit(historico_path)` em `publicacao.py` (com fallback para `MENSAGEM_COMMIT`).

---

## 2. Viabilidade Técnica

- **O que já existe (funcionando):**
  - `historico_service.ler_historico(caminho)` retorna `list[RegistroHistorico]` em ordem cronológica.
  - Cada `RegistroHistorico` possui `acao` (`nova`, `editar`, `remover`, `restaurar`, `publicar`, `publicar_mr`), `comunidade`, `secao` e `commit`.
- **O que não é necessário:**
  - Não é necessário alterar `menu.py`, `state_manager.py` nem `historico_service.py`.
- **Onde o dado é coletado e usado:**
  - Coletado em `menu.py` (`persistir`) e `publicacao.py` (`restaurar_confirmacao`).
  - Usado em `publicacao.py` (`publicar_confirmacao`) ao chamar `servico.commit(Config.README_PATH, mensagem)` e também como título do Merge Request no fluxo `pub_mr`.

---

## 3. Fluxo Detalhado

- **Helper `_montar_mensagem_commit(historico_path: Path) -> str`:**
  1. Lê os registros com `historico_service.ler_historico(historico_path)`.
  2. Percorre de trás para frente coletando operações de escrita (`nova`, `editar`, `remover`, `restaurar`) até encontrar o último registro de publicação (`publicar` ou `publicar_mr`).
  3. Se não houver operações pendentes no histórico, retorna `MENSAGEM_COMMIT` (`"Atualiza comunidades via bot"`).
  4. Se houver **1** operação:
     - `nova`: `f"Adicionada {reg.comunidade} em {reg.secao}"` (ou sem seção se vazia)
     - `editar`: `f"Editada {reg.comunidade}"`
     - `remover`: `f"Removida {reg.comunidade}"`
     - `restaurar`: `"Restaura README a partir de backup"`
  5. Se houver **N > 1** operações:
     - Usa a lista resumida (ex.: `"Atualiza comunidades via bot (N alterações)"` ou lista dos nomes até o limite de 72 caracteres na primeira linha).
- **Integração em `publicar_confirmacao`:**
  - Passa `mensagem = _montar_mensagem_commit(_historico_path())` para `servico.commit(...)` e para `servico.criar_merge_request(..., mensagem, ...)`.

---

## 4. Próximos Passos

- **Ações não necessárias:** `historico_service` e `git_service` não precisam de alterações.
- **Ações obrigatórias após aprovação:**
  1. Implementar `_montar_mensagem_commit()` em `bot/handlers/publicacao.py` (região protegida §3.1).
  2. Adicionar testes herméticos em `bot/tests/test_publicacao.py` (1 operação de cada tipo, múltiplas operações, histórico vazio).
  3. Validar com `py_compile`, import de `create_application` e `pytest bot/tests/`.
  4. Atualizar `CHANGELOG.md` e `prompts/nova-conversa.md`.

---

## 5. Referências

- `bot/handlers/publicacao.py`
- `bot/services/historico_service.py`
- `AGENTS.md` (§3.1 Regiões protegidas, §7 Testes herméticos, §9 Validação, §10 Planejamento)

---

## Arquivos que serão alterados ou consultados

- `bot/handlers/publicacao.py` *(região protegida §3.1 — `# ALTERADO [data]: <motivo>`)*: adicionar `_montar_mensagem_commit()` e usá-lo em `publicar_confirmacao`.
- `bot/services/historico_service.py` *(consulta)*.
- `bot/tests/test_publicacao.py`: testes herméticos para geração da mensagem de commit dinâmica e fallback.
- `CHANGELOG.md`, `prompts/nova-conversa.md`: atualização documental.

## Dependências e Edge Cases

- **Dependências:** `historico_service.ler_historico()`.
- **Edge cases:**
  - Histórico inexistente ou vazio → fallback para `MENSAGEM_COMMIT`.
  - Múltiplas edições antes de um `/publicar` → mensagem resumida sem estourar 72 caracteres no título do commit.
  - Caracteres especiais ou quebras de linha no nome → sanitizar `\n`/`\r` para espaço.

## Análise de Riscos de Funcionamento e Mitigações

| ID | Risco | Gravidade | Causa | Efeito | Mitigação | Teste |
|---|---|---|---|---|---|---|
| R1 | Mensagem de commit vazia ou com quebra de linha | Baixa | Nome de comunidade ausente ou com `\n` | Commit inválido ou mensagem malformada | Sanitizar quebras de linha e usar fallback `MENSAGEM_COMMIT` | `test_mensagem_commit_fallback_e_sanitizacao` |
| R2 | Erro ao ler `historico.jsonl` corrompido travar `/publicar` | Média | Exceção de I/O ou JSON inválido | Impede publicação no GitLab | Capturar `OSError`/`ValueError` e retornar `MENSAGEM_COMMIT` | `test_mensagem_commit_historico_inexistente` |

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
