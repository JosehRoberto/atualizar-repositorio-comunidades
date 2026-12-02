# Planejamento Estratégico: Preenchimento de `detalhe` no `menu.py` e Marco de `restaurar` no Commit

**Data:** 02/12/2026
**Versão:** 1.0
**Status:** Aguardando aprovação
**Referência:** `bot/handlers/menu.py`, `bot/handlers/publicacao.py`, `bot/handlers/state_manager.py`

---

## 1. Resumo Executivo

- **Objetivo:**
  1. Preencher automaticamente o campo `detalhe` no `historico_service` a partir de `bot/handlers/menu.py` ao adicionar/alterar/remover links ou editar nome (ex.: `"WhatsApp atualizado"`, `"Discord removido"`).
  2. Tratar `restaurar` como marco de reinício em `_montar_mensagem_commit()` (`bot/handlers/publicacao.py`), ignorando operações anteriores ao `restaurar` para não inflar a contagem de alterações.
- **Escopo incluído:**
  - Campo opcional `detalhe_edicao: str | None = None` em `ConversaUsuario` (`state_manager.py`), limpo no `reset()`.
  - Preenchimento de `detalhe_edicao` nos handlers de link/nome em `menu.py` e repasse para `persistir(..., detalhe=conversa.detalhe_edicao)`.
  - Parada no loop reverso de `_montar_mensagem_commit()` ao encontrar `reg.acao == "restaurar"` quando já houver operações posteriores.
- **Escopo NÃO incluído:**
  - Alteração no formato do `historico.jsonl` ou nos fluxos de `/buscar` e `/listar`.
- **Conclusão principal:** Com essas duas alterações, o `/publicar` exibirá exatamente `<Comunidade>: <Alteração>` (ex.: `Norte4j: WhatsApp atualizado`), mesmo após um `/restaurar`.

---

## 2. Viabilidade Técnica

- **O que já existe (funcionando):**
  - `RegistroHistorico.detalhe` (`historico_service.py`) e `persistir(..., detalhe=...)` (`menu.py`).
  - `_montar_mensagem_commit()` (`publicacao.py`).
- **Onde o dado é coletado e usado:**
  - Coletado em `menu.py` nos handlers de edição de link/nome (`link_valor`, `link_remocao_confirmacao`, `editar_novo_nome`) e salvo em `conversa.detalhe_edicao`.
  - Repassado em `aprovacao()` → `persistir(..., detalhe=conversa.detalhe_edicao)`.
  - Lido em `publicacao.py` (`_montar_mensagem_commit`).

---

## 3. Fluxo Detalhado

1. **`state_manager.py`:**
   - Adicionar `detalhe_edicao: str | None = None` em `ConversaUsuario` e zerar em `reset()`.
2. **`menu.py`:**
   - Ao alterar um link (`link_valor` com `link_indice is not None`): `conversa.detalhe_edicao = f"{tipo} atualizado"`.
   - Ao adicionar um link (`link_valor` com `link_indice is None`): `conversa.detalhe_edicao = f"{tipo} adicionado"`.
   - Ao remover um link (`link_remocao_confirmacao`): `conversa.detalhe_edicao = f"{tipo} removido"`.
   - Ao editar nome (`editar_novo_nome`): `conversa.detalhe_edicao = "nome atualizado"`.
   - Se houver múltiplas edições na mesma sessão (ex.: nome e links), `detalhe_edicao` pode ser `"nome e links atualizados"` ou o último detalhe registrado.
   - Em `aprovacao()`, passar `detalhe=conversa.detalhe_edicao` para `persistir()`.
3. **`publicacao.py`:**
   - Em `_montar_mensagem_commit()`, no loop reverso:
     - Se encontrar `reg.acao in ("publicar", "publicar_mr")`: `break`.
     - Se encontrar `reg.acao == "restaurar"`:
       - Se `pendentes` já tiver itens (ou seja, houve edições *após* o restore), `break` (ignora o restore e tudo antes dele).
       - Se `pendentes` estiver vazio (o restore foi a única ação), adiciona `reg` e `break`.

---

## 4. Próximos Passos

1. Atualizar `bot/handlers/state_manager.py`, `bot/handlers/menu.py` e `bot/handlers/publicacao.py` (regiões protegidas §3.1).
2. Adicionar testes herméticos em `bot/tests/test_publicacao.py` (cenário `editar → restaurar → editar`).
3. Validar com `py_compile`, import de `create_application` e `pytest bot/tests/`.
4. Atualizar `CHANGELOG.md` e `prompts/nova-conversa.md`.

---

## 5. Referências

- `bot/handlers/menu.py`, `bot/handlers/publicacao.py`, `bot/handlers/state_manager.py`
- `AGENTS.md` (§3.1, §7, §9, §10)

---

## Arquivos que serão alterados ou consultados

- `bot/handlers/state_manager.py` *(região protegida §3.1)*: campo `detalhe_edicao` em `ConversaUsuario`.
- `bot/handlers/menu.py` *(região protegida §3.1)*: preenchimento de `detalhe_edicao` e repasse em `persistir()`.
- `bot/handlers/publicacao.py` *(região protegida §3.1)*: tratamento de `restaurar` como marco em `_montar_mensagem_commit()`.
- `bot/tests/test_publicacao.py`: teste do cenário `editar → restaurar → editar`.
- `CHANGELOG.md`, `prompts/nova-conversa.md`: atualização documental.

## Dependências e Edge Cases

- **Edge cases:**
  - `restaurar` sem nenhuma edição posterior → mensagem `"Restaura README a partir de backup"`.
  - `editar → restaurar → editar` → mensagem reflete apenas a última edição (`"Norte4j: WhatsApp atualizado"`).
  - Cancelamento no meio do fluxo → `reset()` limpa `detalhe_edicao`.

## Análise de Riscos de Funcionamento e Mitigações

| ID | Risco | Gravidade | Causa | Efeito | Mitigação | Teste |
|---|---|---|---|---|---|---|
| R1 | `detalhe_edicao` vazar entre sessões | Baixa | Esquecer de limpar no `reset()` | Mensagem de commit errada na próxima edição | Limpar `self.detalhe_edicao = None` em `ConversaUsuario.reset()` | `test_reset_limpa_campos` |
| R2 | `restaurar` único não gerar mensagem | Baixa | `break` antes de adicionar `reg` | Fallback genérico em vez de `"Restaura README..."` | Só dar `break` sem adicionar se `pendentes` não estiver vazio | `test_restaurar_como_marco` |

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
