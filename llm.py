"""
Single place for Gemini calls: system instruction, request timeout, automatic retries
on rate limits / server errors, and reader-friendly error messages.

Note: Google recommends leaving temperature at its default (1.0) for Gemini 3 models,
so it is deliberately not set here.
"""

import logging
from typing import Optional

try:
    from google import genai
    from google.genai import errors, types
except ImportError:  # reported to the reader by generate_text()
    genai = errors = types = None


class LLMError(Exception):
    """An error whose message is safe to show to the reader."""


def generate_text(
    prompt: str,
    api_key: str,
    model: str,
    system_instruction: Optional[str] = None,
    timeout_s: int = 60,
) -> str:
    if genai is None:
        raise LLMError("The `google-genai` package is not installed. Run `pip install google-genai`.")

    http_options = types.HttpOptions(
        timeout=timeout_s * 1000,
        retry_options=types.HttpRetryOptions(
            attempts=4, initial_delay=2.0, max_delay=20.0, http_status_codes=[429, 500, 502, 503, 504]
        ),
    )
    client = genai.Client(api_key=api_key, http_options=http_options)
    gen_config = types.GenerateContentConfig(system_instruction=system_instruction) if system_instruction else None

    try:
        response = client.models.generate_content(model=model, contents=prompt, config=gen_config)
    except errors.APIError as e:
        code = getattr(e, "code", None)
        logging.error(f"Gemini API error ({model}) code={code}: {e}")
        if code == 429:
            raise LLMError("Gemini is rate-limiting this key (free-tier limit). Wait a minute, or pick another model.") from e
        if code in (400, 401, 403):
            raise LLMError("Gemini rejected the request. Check that your API key is correct and can use this model.") from e
        if code == 404:
            raise LLMError(f"Model '{model}' was not found. Pick another model in the sidebar.") from e
        if code and code >= 500:
            raise LLMError("Gemini is temporarily unavailable. Try again shortly.") from e
        raise LLMError(f"Gemini returned an error ({code}).") from e
    except Exception as e:
        logging.error(f"Gemini call failed ({model}): {e}")
        raise LLMError("Could not reach Gemini (timeout or network error). Try again.") from e

    text = (response.text or "").strip()
    if not text:
        raise LLMError("Gemini returned an empty answer (it may have blocked the response). Try rephrasing, or another model.")
    return text
