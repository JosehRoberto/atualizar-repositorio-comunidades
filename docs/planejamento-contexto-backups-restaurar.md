# Planejamento Estratégico: Contexto das Alterações na Lista de Backups (`/restaurar`)

**Data:** 02/12/2026
**Versão:** 1.0
**Status:** Aguardando aprovação
**Referência:** `bot/handlers/publicacao.py`, `bot/services/historico_service.py`

---

## 1. Resumo Executivo

- **Objetivo:** Exibir, ao lado de cada arquivo `.bak` listado pelo comando `/restaurar`, o contexto da alteração realizada logo após aquele backup (ex.: `1. README_20261202_123213.bak — antes de: editar Norte4j (WhatsApp atualizado)`).
- **Escopo incluído:**
  - Helper `_mapa_contexto_backups(historico_path)` em `bot/handlers/publicacao.py` que lê `historico_service.ler_historico()` e mapeia `Path(reg.backup_path).name` → resumo da operação.
  - Atualização de `texto_backups(backups, contextos=None)` (com parâmetro opcional para manter retrocompatibilidade com testes existentes) e chamada em `cmd_restaurar()`.
- **Escopo NÃO incluído:**
  - Alteração no formato dos arquivos `.bak` ou do `historico.jsonl`.
- **Conclusão principal:** Como `RegistroHistorico` já armazena `backup_path`, `acao`, `comunidade` e `detalhe`, basta cruzar o nome do arquivo `.bak` com o histórico na montagem de `texto_backups()`.

---

## 2. Viabilidade Técnica

- **O que já existe (funcionando):**
  - `historico_service.ler_historico()` retorna todos os `RegistroHistorico` com `backup_path`, `acao`, `comunidade` e `detalhe`.
  - `texto_backups(backups)` e `cmd_restaurar()` em `bot/handlers/publicacao.py`.
- **Onde o dado é coletado e usado:**
  - Coletado em `menu.py` (`persistir`) ao gravar `backup_path` no `historico.jsonl`.
  - Lido em `publicacao.py` (`cmd_restaurar`) ao chamar `texto_backups(backups, _mapa_contexto_backups(_historico_path()))`.

---

## 3. Fluxo Detalhado

1. **`_mapa_contexto_backups(historico_path: Path) -> dict[str, str]`:**
   - Lê `historico_service.ler_historico(historico_path)` dentro de `try/except (OSError, ValueError)` (retornando `{}` em caso de falha).
   - Para cada registro com `reg.backup_path`:
     - Extrai `chave = Path(reg.backup_path).name`.
     - Monta descrição curta: ex. `f"{reg.acao} {reg.comunidade}"` (e `f" ({reg.detalhe})"` se `reg.detalhe` existir).
     - Armazena `mapa[chave] = f"antes de: {desc}"`.
2. **`texto_backups(backups: list[Path], contextos: dict[str, str] | None = None) -> str`:**
   - Para cada backup `i, caminho`:
     - Se `contextos` tiver `caminho.name`, exibe `f"{i}. `{caminho.name}` — {contexto}"`; caso contrário, mantém `f"{i}. `{caminho.name}`"`.

---

## 4. Próximos Passos

1. Implementar `_mapa_contexto_backups()` e atualizar `texto_backups()` / `cmd_restaurar()` em `bot/handlers/publicacao.py` (região protegida §3.1).
2. Adicionar testes herméticos em `bot/tests/test_publicacao.py` (com contexto, sem contexto/histórico inexistente).
3. Validar com `py_compile`, import de `create_application` e `pytest bot/tests/`.
4. Atualizar `CHANGELOG.md` e `prompts/nova-conversa.md`.

---

## 5. Referências

- `bot/handlers/publicacao.py`
- `bot/services/historico_service.py`
- `AGENTS.md` (§3.1, §7, §9, §10)

---

## Arquivos que serão alterados ou consultados

- `bot/handlers/publicacao.py` *(região protegida §3.1)*: `_mapa_contexto_backups()`, `texto_backups()` e `cmd_restaurar()`.
- `bot/services/historico_service.py` *(consulta)*.
- `bot/tests/test_publicacao.py`: testes herméticos para listagem com contexto e fallback.
- `CHANGELOG.md`, `prompts/nova-conversa.md`: atualização documental.

## Dependências e Edge Cases

- **Edge cases:**
  - Histórico inexistente ou corrompido → `contextos = {}`, listagem funciona normalmente sem contexto.
  - Backups antigos sem registro correspondente no `historico.jsonl` → exibidos apenas com o nome do arquivo.

## Análise de Riscos de Funcionamento e Mitigações

| ID | Risco | Gravidade | Causa | Efeito | Mitigação | Teste |
|---|---|---|---|---|---|---|
| R1 | Erro ao ler `historico.jsonl` impedir `/restaurar` | Média | Exceção de I/O ou JSON inválido | Usuário fica sem acesso ao `/restaurar` | Capturar `(OSError, ValueError)` em `_mapa_contexto_backups` e retornar `{}` | `test_texto_backups_sem_historico` |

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
