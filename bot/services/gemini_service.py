"""Cliente da API Google Gemini (AI Studio) via endpoint compatível com OpenAI."""

from bot.config import Config
from bot.services.llm_http_client import executar_chat_openai_compat

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"


async def gerar_texto_gemini(
    system_prompt: str,
    user_text: str,
    *,
    temperature: float = 0.1,
    max_tokens: int = 2000,
    timeout_s: float | None = None,
) -> tuple[bool, str]:
    """Executa requisição textual no Google Gemini."""
    return await executar_chat_openai_compat(
        api_url=GEMINI_API_URL,
        api_key=Config.GEMINI_API_KEY,
        model=Config.GEMINI_MODEL,
        system_prompt=system_prompt,
        user_text=user_text,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout_s=timeout_s or Config.LLM_TIMEOUT_S,
    )
