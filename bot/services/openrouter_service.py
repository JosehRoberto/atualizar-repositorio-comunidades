"""Cliente da API OpenRouter para fallback ou uso primário."""

from bot.config import Config
from bot.services.llm_http_client import executar_chat_openai_compat

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"


async def gerar_texto_openrouter(
    system_prompt: str,
    user_text: str,
    *,
    temperature: float = 0.1,
    max_tokens: int = 2000,
    timeout_s: float | None = None,
) -> tuple[bool, str]:
    """Executa requisição textual no OpenRouter."""
    return await executar_chat_openai_compat(
        api_url=OPENROUTER_API_URL,
        api_key=Config.OPENROUTER_API_KEY,
        model=Config.OPENROUTER_MODEL,
        system_prompt=system_prompt,
        user_text=user_text,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout_s=timeout_s or Config.LLM_TIMEOUT_S,
        extra_headers={"X-Title": "atualizar-repositorio-comunidades"},
    )
