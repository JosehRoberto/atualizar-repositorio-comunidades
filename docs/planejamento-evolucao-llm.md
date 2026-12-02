# Planejamento Estratégico: Evolução com Modelos de IA (LLM)

**Data:** 02/12/2026
**Versão:** 1.0
**Status:** Aguardando aprovação explícita (§10 do `AGENTS.md`)
**Foco:** Camada opcional de IA (LLM) para entrada assistida, descoberta de links, busca semântica, descrição de MR e saneamento, mantendo escrita determinística no `README.md`.

---

## 1. Resumo Executivo

- **Objetivo:** Integrar uma camada opcional de modelos de IA (LLM) ao bot `@atualizar_repositorio_bot`, reaproveitando o padrão HTTP leve já validado no projeto de referência (`/home/roberto/projetos/agendatipara-bot`), com foco em:
  1. **Atualização e cadastro rápido por texto livre** (ex.: alterar a URL de um link de comunidade existente ou inserir nova comunidade com seus links em uma única mensagem);
  2. **Auto-descoberta de links a partir de uma URL** (Site, LinkTree, bio) quando necessário;
  3. **Sugestão inteligente de seção** (existente ou proposta de nova seção);
  4. **Busca semântica** no `/buscar` e `/editar`;
  5. **Diagnóstico assistido de erros Git** (analisar bloqueios, conflitos, `pull`/`rebase`/`push` ou travas que impeçam a atualização e orientar a resolução segura);
  6. **Descrição enriquecida para Merge Requests** no `/publicar` (Branch + MR) e **assistente de saneamento** no `/validar`.
- **Escopo — o que É incluído:**
  - Serviços HTTP compatíveis com OpenAI (`llm_http_client.py`, `gemini_service.py`, `openrouter_service.py` como fallback) e orquestrador de prompts (`llm_assistente_service.py`).
  - Integração não destrutiva nos fluxos `/nova`, `/editar`, `/buscar`, `/publicar` (MR e erros Git) e `/validar`.
  - Feature flag / degradação graciosa: se `GEMINI_API_KEY` e `OPENROUTER_API_KEY` não estiverem configuradas, o bot continua operando 100% no modo determinístico atual.
- **Escopo — o que NÃO é incluído:**
  - **OCR ou extração de URLs a partir de imagens** (removido do escopo: a base principal já está no `README.md` e o foco é texto/URLs).
  - Escrita direta pela LLM no `repositorio/README.md` ou execução automática de comandos Git destrutivos pela LLM.
  - Alteração da seção **Observatório Amazônico** (`| Serviço | Link |`).
  - Execução automática de `/publicar` sem confirmação explícita do usuário no Telegram.
- **Conclusão principal:** A LLM atua exclusivamente como **camada de interpretação e sugestão** na entrada de dados. Toda persistência continua passando obrigatoriamente por `ComunidadeSchema`, `validacao_service`, `backup_service`, `readme_service` (edição cirúrgica) e **preview + aprovação explícita** do usuário.

---

## 2. Viabilidade Técnica

- **O que já existe (funcionando):**
  - Fluxo conversacional completo (`state_manager.py`, `menu.py`, `publicacao.py`) com preview e aprovação.
  - Validações de schema (`ComunidadeSchema`), URLs, duplicidades e integridade (`validacao_service.py`).
  - Busca exata e fuzzy (`busca_service.py`), templates de links (`link_template.py`) e criação de seções (`readme_service.ReadmeDoc.criar_secao`).
  - Padrão de cliente LLM já testado no `agendatipara-bot` (`llm_http_client.py`, `gemini_service.py`, `openrouter_service.py`), usando apenas `httpx`/`requests` sem SDKs pesados.
- **O que não é necessário:**
  - Criar novo banco de dados ou alterar o formato do `README.md` ou do `historico.jsonl`.
  - Substituir o fluxo atual por botões; a IA entra como **atalho/assistente** complementar.
- **Onde o dado é coletado e usado:**
  - Entrada livre (texto) no `/nova` ou `/editar` (ex.: *"troca o Instagram da comunidade X para @novo"*) → `llm_assistente_service` retorna JSON estruturado → preenche `ConversaUsuario` → segue para `PREVIEW` e aprovação.
  - `/buscar` e `/editar` → fallback semântico quando `busca_service` não encontra match exato/fuzzy suficiente.
  - Erros de execução Git (`escrita_service.py` / `publicacao.py`) → `llm_assistente_service.diagnosticar_erro_git()` analisa a saída do erro (sem expor tokens) e explica a causa + passos seguros ao usuário.
  - `/publicar` (Branch + MR) → gera corpo do MR a partir do diff/histórico, mantendo o título `<Comunidade>: <Alteração>`.
  - `/validar` → gera resumo acionável dos erros/avisos já detectados pelo `validacao_service`.
- **Impacto em cada módulo:**
  - `bot/config.py` e `bot/.env.example`: novas variáveis opcionais (`GEMINI_API_KEY`, `GEMINI_MODEL`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `LLM_TIMEOUT_S`).
  - `bot/services/`: novos módulos `llm_http_client.py`, `gemini_service.py`, `openrouter_service.py`, `llm_assistente_service.py` (sem tocar na lógica cirúrgica do `readme_service.py`).
  - `bot/handlers/state_manager.py` e `bot/handlers/menu.py`: suporte a entrada livre/foto no `/nova` e botão de auto-descoberta por URL.
  - `bot/handlers/publicacao.py`: corpo enriquecido no MR (opcional/fallback para texto padrão).

---

## 3. Fluxo Detalhado

### 3.1 Estados envolvidos (`bot/handlers/state_manager.py`)
- Nenhum estado existente é removido; `ORDEM_POR_ACAO` é preservada.
- Adição controlada de estado opcional:
  - `NOVA_ENTRADA_LIVRE` (ou tratamento híbrido em `NOVA_SECAO` / comando `/nova` com botão `"✨ Cadastro rápido (IA)"` quando LLM estiver habilitada).
- **Sequência no Cadastro/Edição Expressa (`/nova` ou `/editar` → `"✨ Entrada rápida (IA)"`):**
  1. Usuário envia texto livre (ex.: *"Atualiza o site da PyBelém para https://pybelem.org"* ou dados de nova comunidade).
  2. `llm_assistente_service` consulta Gemini (fallback OpenRouter) e retorna JSON estruturado (`acao`, `nome`, `secao_sugerida`, `links: [{tipo, url}]`).
  3. `validacao_service` e `link_template` validam/normalizam os campos.
  4. `ConversaUsuario` é preenchido e o fluxo salta diretamente para `PREVIEW` (`✅ Aplicar` / `✏️ Editar` / `🔀 Trocar seção` / `❌ Cancelar`).
  5. Se a extração falhar ou faltar campo obrigatório, o bot informa o que faltou e redireciona para o fluxo guiado padrão.

### 3.2 Auto-descoberta por URL
- Em `NOVA_LINKS` ou `EDITAR_LINKS`, se o usuário enviar uma URL de site/LinkTree e acionar `"🔍 Extrair links da página (IA)"`, o bot baixa o HTML com timeout curto, extrai `<a href>` e passa à LLM para classificar os links no catálogo canônico, apresentando-os para confirmação antes de adicionar ao rascunho.

### 3.3 Busca semântica (`/buscar` e `/editar`)
- `busca_service.buscar_comunidades()` executa primeiro o match exato e fuzzy (`difflib`). Apenas se não houver candidatos (ou se o usuário pedir busca semântica), consulta a LLM com a lista de nomes/seções existentes para ranquear até 5 candidatos, exibindo os mesmos botões numerados já usados hoje.

### 3.4 Diagnóstico de erros Git, Descrição de MR e `/validar`
- **Diagnóstico de erros Git (`publicacao.py` / `escrita_service.py`):** quando um comando Git falhar (ex.: conflito no `pull --rebase`, lock de arquivo, divergência de branch ou erro de push), o erro já sanitizado (sem tokens) pode ser analisado pela LLM para exibir ao usuário uma explicação clara da causa e os próximos passos recomendados (ex.: usar `/restaurar` ou resolver manualmente), sem executar comandos destrutivos automaticamente.
- **Descrição de MR (`publicacao.py` → `pub_mr`):** após gerar o diff, a LLM gera a descrição em Markdown do MR (com fallback silencioso para a descrição padrão atual se a API falhar).
- **Assistente no `/validar`:** após exibir o relatório técnico do `validacao_service`, se houver erros/avisos e a LLM estiver ativa, oferece um resumo com sugestões práticas de correção.

---

## 4. Próximos Passos

- **Ações não necessárias:** alterar `readme_service.py`, `backup_service.py` ou `historico_service.py`.
- **Ações obrigatórias antes/durante a implementação (após aprovação):**
  1. Atualizar `bot/.env.example` e `bot/config.py` com as chaves opcionais de LLM.
  2. Implementar `llm_http_client.py`, `gemini_service.py`, `openrouter_service.py` e `llm_assistente_service.py`.
  3. Integrar nos handlers (`state_manager.py`, `menu.py`, `publicacao.py`) preservando o fluxo determinístico.
  4. Escrever testes herméticos em `bot/tests/` mockando todas as chamadas HTTP à LLM.
  5. Validar com `py_compile`, import de `create_application` e `pytest bot/tests/ -v`.
  6. Atualizar `docs/requisitos.md`, `CHANGELOG.md` e `prompts/nova-conversa.md`.
  7. Reiniciar `atualizar-repositorio-bot.service` após deploy.

---

## 5. Referências

- [docs/requisitos.md](file:///home/roberto/projetos/atualizar-repositorio-comunidades/docs/requisitos.md) — Escopo canônico, catálogo de badges e validações.
- [prompts/nova-conversa.md](file:///home/roberto/projetos/atualizar-repositorio-comunidades/prompts/nova-conversa.md) — Estado atual do bot.
- [AGENTS.md](file:///home/roberto/projetos/atualizar-repositorio-comunidades/AGENTS.md) — Regras de backup, regiões protegidas, testes herméticos, Git e deploy.
- Projeto de referência (somente leitura): `/home/roberto/projetos/agendatipara-bot/bot/services/llm_http_client.py`, `gemini_service.py`, `openrouter_service.py`.

---

## 6. Conformidade com AGENTS.md

- **Backup e rollback (Seção 2):** Mantido integralmente; nenhuma escrita no `README.md` ocorre sem backup prévio em `backup/`.
- **Regiões protegidas (Seção 3.1):** Alterações em `bot/config.py`, `bot/handlers/state_manager.py`, `bot/handlers/menu.py` e `bot/handlers/publicacao.py` receberão comentário `# ALTERADO [data]: <motivo>` e testes correspondentes.
- **Segredos (Seção 5):** `GEMINI_API_KEY` e `OPENROUTER_API_KEY` lidas apenas via `bot/.env` em `bot/config.py`; nunca logadas (logger `httpx`/`httpcore` em `WARNING`).
- **Testes herméticos (Seção 7):** Nenhuma chamada real de rede em testes; todas as requisições à LLM e downloads HTML serão mockados.
- **Handlers e ConversationHandler (Seção 8):** Nenhum `CallbackQueryHandler` global para callbacks do fluxo; `post_init` mantido único em `create_application()`.
- **Validação (Seção 9):** `py_compile`, import de `create_application` e `pytest bot/tests/ -v` obrigatórios.
- **Planejamento (Seção 10):** Aguardando aprovação explícita antes de iniciar a implementação.
- **Checklist e Git (Seções 11 e 12):** Commit apenas sob autorização explícita, seguindo o formato padrão (§12.4).
- **Deploy (Seção 13):** Reinício do `atualizar-repositorio-bot.service` em instância única.
- **Documentação (Seções 15 e 16):** Atualização de `CHANGELOG.md` e `prompts/nova-conversa.md` ao final.

---

## 7. Análise de Riscos de Funcionamento e Mitigações

| ID | Risco | Gravidade | Causa potencial | Efeito observável | Mitigação (Requisito de Aceite) | Teste de regressão |
|---|---|---|---|---|---|---|
| **R1** | LLM inventar links, seções inexistentes ou quebrar schema do `README.md` | **Alta** | Resposta alucinada ou JSON malformado da API | Dados inválidos no rascunho ou erro ao aplicar no README | **R1:** Parse estrito de JSON + validação obrigatória via `ComunidadeSchema`, `validacao_service` e `link_template` antes do `PREVIEW`; seções inexistentes não são criadas automaticamente sem confirmação. | Teste unitário com JSON inválido/links fora do catálogo sendo rejeitados com fallback seguro. |
| **R2** | Indisponibilidade, timeout ou falta de cota da API de LLM travar o bot | **Alta** | Chamada síncrona longa ou exceção não tratada em `gemini_service` / `openrouter_service` | Bot para de responder no `/nova`, `/buscar`, `/publicar` ou `/validar` | **R2:** Chamadas `async` com timeout curto (`LLM_TIMEOUT_S`), fallback automático Gemini → OpenRouter e degradação graciosa para o fluxo determinístico atual. | Teste mockando timeout/HTTP 500 na LLM verificando que o fluxo padrão continua funcionando. |
| **R3** | Vazamento de `GEMINI_API_KEY` / `OPENROUTER_API_KEY` em logs ou mensagens | **Alta** | Log de traceback HTTP ou retorno bruto de erro ao usuário no Telegram | Exposição de credenciais no `journalctl` ou no chat | **R3:** Mascaramento de tokens em mensagens de erro (mesmo padrão do `git_service.py`) e logger `httpx`/`httpcore` em `WARNING`. | Teste verificando que exceções HTTP não expõem a chave na mensagem retornada. |
| **R4** | Quebra do `ConversationHandler` por novo estado/callback | **Média** | Callback não registrado no estado correto em `menu.py` ou `state_manager.py` | Botões param de responder após seleção com IA | **R4:** Registrar callbacks estritamente dentro dos estados do `ConversationHandler` e sincronizar `conversa.estado` antes de retornar. | Teste de fluxo completo `/nova` (IA) → `PREVIEW` → `✅ Aplicar`. |
| **R5** | SSRF ou travamento ao baixar HTML de URL enviada pelo usuário | **Média** | URL maliciosa/interna ou página gigante na auto-descoberta de links | Acesso a rede local ou alto consumo de memória | **R5:** Validar esquema `http`/`https`, bloquear IPs locais/privados, limitar tamanho da resposta e usar timeout curto. | Teste rejeitando URLs `file://`, `localhost` e `127.0.0.1`. |

**Risco residual aceito:** A qualidade da interpretação semântica em textos muito ambíguos depende do modelo configurado; o usuário sempre revisa e corrige no `PREVIEW` antes de aplicar qualquer alteração.

---

## Arquivos que serão alterados ou consultados

**Novos arquivos:**
- `bot/services/llm_http_client.py`
- `bot/services/gemini_service.py`
- `bot/services/openrouter_service.py`
- `bot/services/llm_assistente_service.py`
- `bot/tests/test_llm_services.py`
- `bot/tests/test_llm_assistente_service.py`

**Arquivos alterados:**
- `bot/config.py` (região protegida §3.1)
- `bot/.env.example`
- `bot/handlers/state_manager.py` (região protegida §3.1)
- `bot/handlers/menu.py` (região protegida §3.1)
- `bot/handlers/publicacao.py` (região protegida §3.1)
- `bot/tests/test_config.py`, `bot/tests/test_menu.py`, `bot/tests/test_publicacao.py`
- `docs/requisitos.md`, `CHANGELOG.md`, `prompts/nova-conversa.md`

**Arquivos consultados (somente leitura):**
- `AGENTS.md`
- `/home/roberto/projetos/agendatipara-bot/bot/services/llm_http_client.py`
- `/home/roberto/projetos/agendatipara-bot/bot/services/gemini_service.py`
- `/home/roberto/projetos/agendatipara-bot/bot/services/openrouter_service.py`

---

## Dependências e Edge Cases

- **Dependências:** `httpx` (já presente via `python-telegram-bot>=20`), `pydantic>=2`, chaves opcionais `GEMINI_API_KEY` / `OPENROUTER_API_KEY` no `bot/.env`. Nenhuma dependência externa pesada será adicionada.
- **Edge cases:**
  - **EC1 — LLM desabilitada (sem chaves no `.env`):** botões/atalhos de IA ficam ocultos ou informam indisponibilidade, mantendo 100% do fluxo manual.
  - **EC2 — Texto livre sem comunidade ou links identificáveis:** bot informa os campos faltantes e oferece seguir pelo fluxo guiado.
  - **EC3 — URL de site fora do ar ou bloqueando scraping:** auto-descoberta falha graciosamente e pede os links manualmente.
  - **EC4 — Busca semântica sem resultados:** retorna mensagem padrão de "nenhuma comunidade encontrada".
  - **EC5 — Falha na geração de descrição de MR:** `/publicar` (Branch + MR) usa a descrição padrão determinística sem interromper a publicação.
