"""Cliente HTTP compatível com OpenAI para chamadas assíncronas a LLMs."""

import logging

import httpx

logger = logging.getLogger(__name__)


def _mascarar_chave(texto: str, api_key: str) -> str:
    """Remove ocorrências da chave de API de mensagens de erro."""
    if api_key and api_key in texto:
        return texto.replace(api_key, "***")
    return texto


async def executar_chat_openai_compat(
    *,
    api_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_text: str,
    temperature: float = 0.1,
    max_tokens: int = 2000,
    timeout_s: float = 25.0,
    extra_headers: dict[str, str] | None = None,
) -> tuple[bool, str]:
    """Executa requisição chat/completions e retorna `(ok, conteudo_ou_erro)`."""
    if not api_key:
        return False, "Chave de API não configurada."

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if extra_headers:
        headers.update(extra_headers)

    payload = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=timeout_s) as client:
            resp = await client.post(api_url, headers=headers, json=payload)
        if resp.status_code >= 400:
            detalhe = _mascarar_chave(resp.text[:300], api_key)
            return False, f"HTTP {resp.status_code}: {detalhe}"

        data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            return False, "Resposta sem choices."
        content = (choices[0].get("message") or {}).get("content") or ""
        if not content.strip():
            return False, "Conteúdo vazio na resposta."
        return True, content.strip()
    except httpx.TimeoutException:
        return False, f"Timeout após {timeout_s}s."
    except Exception as exc:  # noqa: BLE001
        return False, _mascarar_chave(str(exc), api_key)
