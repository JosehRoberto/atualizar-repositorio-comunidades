"""Testes herméticos para os serviços de LLM e assistente IA."""

import pytest

from bot.config import Config
from bot.services import llm_assistente_service, llm_http_client


def test_config_llm_habilitada(monkeypatch):
    monkeypatch.setattr(Config, "GEMINI_API_KEY", "")
    monkeypatch.setattr(Config, "OPENROUTER_API_KEY", "")
    assert Config.llm_habilitada() is False

    monkeypatch.setattr(Config, "GEMINI_API_KEY", "chave-teste")
    assert Config.llm_habilitada() is True


def test_mascarar_chave():
    assert llm_http_client._mascarar_chave("erro com segredo123", "segredo123") == "erro com ***"


def test_extrair_json():
    assert llm_assistente_service.extrair_json('{"nome": "PyBelem"}') == {"nome": "PyBelem"}
    assert llm_assistente_service.extrair_json('```json\n["A", "B"]\n```') == ["A", "B"]
    assert llm_assistente_service.extrair_json("texto inválido") is None


@pytest.mark.parametrize(
    "url,esperado",
    [
        ("https://pybelem.org", True),
        ("http://comunidade.org/links", True),
        ("file:///etc/passwd", False),
        ("http://localhost:8080", False),
        ("http://127.0.0.1/admin", False),
        ("http://192.168.0.1", False),
    ],
)
def test_validar_url_externa_ssrf(url, esperado):
    assert llm_assistente_service.validar_url_externa(url) is esperado


@pytest.mark.asyncio
async def test_chamar_llm_fallback_openrouter(monkeypatch):
    monkeypatch.setattr(Config, "GEMINI_API_KEY", "g-key")
    monkeypatch.setattr(Config, "OPENROUTER_API_KEY", "o-key")

    async def fake_gemini(*args, **kwargs):
        return False, "Timeout"

    async def fake_openrouter(*args, **kwargs):
        return True, '{"ok": true}'

    monkeypatch.setattr(llm_assistente_service, "gerar_texto_gemini", fake_gemini)
    monkeypatch.setattr(llm_assistente_service, "gerar_texto_openrouter", fake_openrouter)

    ok, resp = await llm_assistente_service.chamar_llm("sys", "user")
    assert ok is True
    assert resp == '{"ok": true}'


@pytest.mark.asyncio
async def test_interpretar_entrada_comunidade_e_rejeicao_json_invalido(monkeypatch):
    async def fake_chamar_llm(sys_p, user_t):
        return True, '{"acao": "editar", "nome": "PyBelém", "secao_sugerida": null, "links": [{"tipo": "Site", "url": "https://pybelem.org"}]}'

    monkeypatch.setattr(llm_assistente_service, "chamar_llm", fake_chamar_llm)
    dados = await llm_assistente_service.interpretar_entrada_comunidade(
        "Atualiza site da PyBelém", ["Python"], ["Site", "GitHub"]
    )
    assert dados is not None
    assert dados["acao"] == "editar"
    assert dados["nome"] == "PyBelém"

    async def fake_invalido(sys_p, user_t):
        return True, "não é json"

    monkeypatch.setattr(llm_assistente_service, "chamar_llm", fake_invalido)
    assert await llm_assistente_service.interpretar_entrada_comunidade("x", [], []) is None


@pytest.mark.asyncio
async def test_buscar_semantico_e_diagnostico_git(monkeypatch):
    async def fake_chamar_llm(sys_p, user_t):
        if "Consulta:" in user_t:
            return True, '["XibéSec", "Inexistente"]'
        return True, "Conflito no pull --rebase. Use /restaurar se necessário."

    monkeypatch.setattr(llm_assistente_service, "chamar_llm", fake_chamar_llm)

    res = await llm_assistente_service.buscar_semantico("segurança", ["XibéSec", "PyBelém"])
    assert res == ["XibéSec"]

    diag = await llm_assistente_service.diagnosticar_erro_git("CONFLICT (content)", "publicar")
    assert diag is not None and "/restaurar" in diag


@pytest.mark.asyncio
async def test_chamar_llm_respeita_provider_e_fallback_desabilitado(monkeypatch):
    monkeypatch.setattr(Config, "GEMINI_API_KEY", "g-key")
    monkeypatch.setattr(Config, "OPENROUTER_API_KEY", "o-key")
    monkeypatch.setattr(Config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(Config, "LLM_FALLBACK_ENABLED", False)

    async def fake_gemini(*args, **kwargs):
        return False, "Erro"

    async def fake_openrouter(*args, **kwargs):
        return True, "não deveria chamar"

    monkeypatch.setattr(llm_assistente_service, "gerar_texto_gemini", fake_gemini)
    monkeypatch.setattr(llm_assistente_service, "gerar_texto_openrouter", fake_openrouter)

    ok, _ = await llm_assistente_service.chamar_llm("sys", "user")
    assert ok is False
