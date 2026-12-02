# Planejamento Estratégico: Prévia da Mensagem de Commit e Padrão `<Comunidade>: <Alteração>`

**Data:** 02/12/2026
**Versão:** 1.0
**Status:** Aguardando aprovação
**Referência:** `bot/handlers/publicacao.py`, `bot/services/historico_service.py`, `bot/handlers/menu.py`

---

## 1. Resumo Executivo

- **Objetivo:**
  1. Exibir a mensagem de commit gerada na tela de confirmação do `/publicar` (`cmd_publicar`) antes de o usuário clicar em `✅ Publicar` ou `🔀 Branch + MR`.
  2. Adotar o padrão `<Nome da comunidade>: <Alteração realizada>` (ex.: `Norte4j: WhatsApp atualizado`, `IA Pará: adicionada em Inteligência Artificial`, `X: removida`).
- **Escopo incluído:**
  - Campo opcional `detalhe: str | None = None` em `RegistroHistorico` (`bot/services/historico_service.py`), retrocompatível com `historico.jsonl` existente.
  - Preenchimento do `detalhe` no `bot/handlers/menu.py` (ou derivação a partir do fluxo de edição/adição/remoção).
  - Atualização de `_montar_mensagem_commit()` e `cmd_publicar()` em `bot/handlers/publicacao.py`.
- **Escopo NÃO incluído:**
  - Reprocessamento de registros antigos do `historico.jsonl`.
- **Conclusão principal:** Com um campo opcional `detalhe` em `RegistroHistorico` e a exibição da prévia em `cmd_publicar()`, o usuário passa a validar exatamente a mensagem do commit antes de publicar.

---

## 2. Viabilidade Técnica

- **O que já existe (funcionando):**
  - `_montar_mensagem_commit(_historico_path())` em `bot/handlers/publicacao.py`.
  - `RegistroHistorico` em `bot/services/historico_service.py` (dataclass serializada em JSONL).
- **O que não é necessário:**
  - Não é necessário alterar `state_manager.py` nem `git_service.py`.
- **Onde o dado é coletado e usado:**
  - Coletado em `menu.py` (`persistir`) e salvo no `historico.jsonl`.
  - Lido em `publicacao.py` tanto em `cmd_publicar()` (para exibir a prévia) quanto em `publicar_confirmacao()` (para commitar/criar MR).

---

## 3. Fluxo Detalhado

1. **`historico_service.py`:**
   - Adicionar `detalhe: str | None = None` em `RegistroHistorico` (com default `None` para retrocompatibilidade).
2. **`menu.py`:**
   - Em `persistir()`, aceitar `detalhe: str | None = None` e repassar para `RegistroHistorico`.
   - Em `nova_secao` / `editar` / `remover`: passar `detalhe` descritivo quando disponível (ex.: `f"{tipo} atualizado"`, `f"{tipo} removido"`, `f"{tipo} adicionado"`, `"nome atualizado"`, `f"adicionada em {secao}"`, `"removida"`).
3. **`publicacao.py`:**
   - Em `_montar_mensagem_commit()`: se `reg.detalhe` estiver preenchido e `nome` existir, retornar `f"{nome}: {detalhe}"`; caso contrário, manter o fallback atual (`f"{nome}: {acao}"` ou `MENSAGEM_COMMIT`).
   - Em `cmd_publicar()`: chamar `_montar_mensagem_commit(_historico_path())` e incluir `📝 Commit: \`<mensagem>\`` na mensagem de confirmação.

---

## 4. Próximos Passos

1. Atualizar `bot/services/historico_service.py` (região protegida §3.1).
2. Atualizar `bot/handlers/menu.py` e `bot/handlers/publicacao.py` (região protegida §3.1).
3. Adicionar testes herméticos em `bot/tests/test_publicacao.py` e `bot/tests/test_historico_service.py`.
4. Validar com `py_compile`, import de `create_application` e `pytest bot/tests/`.
5. Atualizar `CHANGELOG.md` e `prompts/nova-conversa.md`.

---

## 5. Referências

- `bot/handlers/publicacao.py`
- `bot/services/historico_service.py`
- `bot/handlers/menu.py`
- `AGENTS.md` (§3.1, §7, §9, §10)

---

## Arquivos que serão alterados ou consultados

- `bot/services/historico_service.py` *(região protegida §3.1)*: campo opcional `detalhe: str | None = None`.
- `bot/handlers/menu.py` *(região protegida §3.1)*: repasse de `detalhe` em `persistir()`.
- `bot/handlers/publicacao.py` *(região protegida §3.1)*: padrão `<Comunidade>: <Alteração>` em `_montar_mensagem_commit()` e prévia em `cmd_publicar()`.
- `bot/tests/test_publicacao.py`, `bot/tests/test_historico_service.py`: testes herméticos.
- `CHANGELOG.md`, `prompts/nova-conversa.md`: atualização documental.

## Dependências e Edge Cases

- **Dependências:** `RegistroHistorico` em `historico_service.py`.
- **Edge cases:**
  - Registros antigos no `historico.jsonl` sem o campo `detalhe` → `detalhe=None` (retrocompatível).
  - Caracteres Markdown no nome da comunidade ao exibir no `cmd_publicar` → usar code span `` `...` `` ou `escape_markdown`.

## Análise de Riscos de Funcionamento e Mitigações

| ID | Risco | Gravidade | Causa | Efeito | Mitigação | Teste |
|---|---|---|---|---|---|---|
| R1 | Quebra ao ler registros antigos de `historico.jsonl` | Média | Registros anteriores não têm a chave `detalhe` | Falha na desserialização | Definir `detalhe: str | None = None` com default | `test_ler_historico_sem_detalhe` |
| R2 | Erro de `Can't parse entities` no `cmd_publicar` | Média | Nome com `_` ou `*` fora de code span | Mensagem do `/publicar` não é enviada | Exibir dentro de backticks `` `...` `` (code span) | `test_cmd_publicar_exibe_mensagem_commit` |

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
