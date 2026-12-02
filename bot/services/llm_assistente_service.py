"""Orquestrador de funções assistidas por LLM (entrada livre, links, busca, Git, MR e validação)."""

import ipaddress
import json
import logging
import re
import urllib.parse
from html.parser import HTMLParser
from typing import Any

import httpx

from bot.config import Config
from bot.services.gemini_service import gerar_texto_gemini
from bot.services.openrouter_service import gerar_texto_openrouter

logger = logging.getLogger(__name__)

_MAX_HTML_BYTES = 512_000


class _LinkExtractor(HTMLParser):
    """Extrator simples de links `<a href>` de páginas HTML."""

    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._texto: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            attr_map = dict(attrs)
            href = (attr_map.get("href") or "").strip()
            if href and not href.startswith(("#", "javascript:", "mailto:")):
                self._href = href
                self._texto = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._texto.append(data.strip())

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href is not None:
            label = " ".join(t for t in self._texto if t)[:80]
            self.links.append((self._href, label))
            self._href = None
            self._texto = []


def validar_url_externa(url: str) -> bool:
    """Valida URL contra SSRF (apenas http/https públicos; bloqueia localhost e IPs privados)."""
    try:
        parsed = urllib.parse.urlparse(url.strip())
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False
    except ValueError:
        pass
    return True


def extrair_json(texto: str) -> dict[str, Any] | list[Any] | None:
    """Extrai objeto ou lista JSON de uma resposta textual da LLM."""
    limpo = texto.strip()
    bloco = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", limpo)
    if bloco:
        limpo = bloco.group(1).strip()
    try:
        return json.loads(limpo)
    except json.JSONDecodeError:
        return None


async def chamar_llm(system_prompt: str, user_text: str) -> tuple[bool, str]:
    """Chama o provedor configurado (LLM_PROVIDER) e faz fallback se habilitado."""
    if not Config.llm_habilitada():
        return False, "LLM não configurada."

    ordem = (
        ["openrouter", "gemini"] if Config.LLM_PROVIDER == "openrouter" else ["gemini", "openrouter"]
    )
    if not Config.LLM_FALLBACK_ENABLED:
        ordem = ordem[:1]

    for provedor in ordem:
        if provedor == "gemini" and Config.GEMINI_API_KEY:
            ok, resp = await gerar_texto_gemini(system_prompt, user_text)
            if ok:
                return True, resp
            logger.warning("Falha no Gemini (%s).", resp)
        elif provedor == "openrouter" and Config.OPENROUTER_API_KEY:
            ok, resp = await gerar_texto_openrouter(system_prompt, user_text)
            if ok:
                return True, resp
            logger.warning("Falha no OpenRouter (%s).", resp)

    return False, "Nenhum provedor de LLM disponível respondeu."


async def interpretar_entrada_comunidade(
    texto: str,
    secoes_disponiveis: list[str],
    tipos_link_disponiveis: list[str],
) -> dict[str, Any] | None:
    """Interpreta texto livre para cadastro ou atualização de comunidade em JSON."""
    system_prompt = (
        "Você é um assistente que extrai dados estruturados de comunidades de tecnologia.\n"
        "Responda APENAS com JSON válido (sem markdown extra) no formato:\n"
        '{"acao": "nova" | "editar", "nome": "string", "secao_sugerida": "string ou null", '
        '"links": [{"tipo": "string", "url": "string"}]}\n'
        f"Seções existentes: {', '.join(secoes_disponiveis)}.\n"
        f"Tipos de link permitidos: {', '.join(tipos_link_disponiveis)}.\n"
        "Se não tiver certeza da seção, use null. Não invente URLs que não estejam no texto."
    )
    ok, resp = await chamar_llm(system_prompt, texto)
    if not ok:
        return None
    dados = extrair_json(resp)
    if not isinstance(dados, dict):
        return None
    return dados


async def extrair_links_de_url(
    url: str,
    tipos_link_disponiveis: list[str],
) -> list[dict[str, str]]:
    """Baixa HTML público com segurança e classifica links oficiais via LLM."""
    if not validar_url_externa(url):
        return []
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "atualizar-repositorio-bot/1.0"})
        if resp.status_code >= 400:
            return []
        html_texto = resp.text[:_MAX_HTML_BYTES]
    except Exception as exc:  # noqa: BLE001
        logger.warning("Erro ao baixar URL %s: %s", url, exc)
        return []

    parser = _LinkExtractor()
    parser.feed(html_texto)
    if not parser.links:
        return []

    amostra = "\n".join(f"- {href} ({label})" for href, label in parser.links[:60])
    system_prompt = (
        "Classifique os links oficiais da comunidade encontrados na página.\n"
        "Responda APENAS com JSON válido: "
        '[{"tipo": "string", "url": "string"}]\n'
        f"Tipos permitidos: {', '.join(tipos_link_disponiveis)}.\n"
        "Ignore links de rodapé genéricos, políticas de privacidade ou anúncios."
    )
    ok, resp_llm = await chamar_llm(system_prompt, f"URL base: {url}\nLinks:\n{amostra}")
    if not ok:
        return []
    dados = extrair_json(resp_llm)
    if not isinstance(dados, list):
        return []
    return [
        {"tipo": str(item.get("tipo", "")).strip(), "url": str(item.get("url", "")).strip()}
        for item in dados
        if isinstance(item, dict) and item.get("tipo") and item.get("url")
    ]


async def buscar_semantico(consulta: str, nomes_comunidades: list[str]) -> list[str]:
    """Retorna até 5 nomes de comunidades mais relevantes semanticamente para a consulta."""
    if not nomes_comunidades:
        return []
    system_prompt = (
        "Dada a consulta do usuário e a lista de comunidades, retorne APENAS um JSON array "
        'com até 5 nomes exatos da lista que melhor correspondem (ex.: ["Nome A", "Nome B"]). '
        "Se nenhum corresponder, retorne []."
    )
    user_text = f"Consulta: {consulta}\nComunidades:\n" + "\n".join(nomes_comunidades[:300])
    ok, resp = await chamar_llm(system_prompt, user_text)
    if not ok:
        return []
    dados = extrair_json(resp)
    if not isinstance(dados, list):
        return []
    validos = set(nomes_comunidades)
    return [str(n) for n in dados if str(n) in validos][:5]


async def diagnosticar_erro_git(erro_git: str, operacao: str = "git") -> str | None:
    """Analisa erro de execução Git e sugere causa e passos seguros em pt-BR."""
    system_prompt = (
        "Você é um especialista em Git auxiliando o mantenedor de um bot no Telegram. "
        "Explique de forma concisa (máximo 6 linhas, em pt-BR) a causa provável do erro "
        "e os passos seguros para resolver (ex.: usar /restaurar, verificar divergência). "
        "Nunca sugira expor tokens."
    )
    ok, resp = await chamar_llm(system_prompt, f"Operação: {operacao}\nErro:\n{erro_git[:1500]}")
    return resp if ok else None


async def gerar_descricao_mr(resumo_alteracoes: str) -> str | None:
    """Gera corpo em Markdown para Merge Request no GitLab."""
    system_prompt = (
        "Gere uma descrição curta e clara em Markdown (pt-BR, máximo 8 linhas) para um "
        "Merge Request de atualização do README de comunidades de tecnologia."
    )
    ok, resp = await chamar_llm(system_prompt, resumo_alteracoes[:2000])
    return resp if ok else None


async def resumir_validacao(relatorio_validacao: str) -> str | None:
    """Gera resumo acionável dos problemas encontrados pelo /validar."""
    system_prompt = (
        "Resuma os problemas encontrados na validação do README (pt-BR, máximo 6 linhas) "
        "e sugira ações práticas de correção para o mantenedor."
    )
    ok, resp = await chamar_llm(system_prompt, relatorio_validacao[:2000])
    return resp if ok else None
