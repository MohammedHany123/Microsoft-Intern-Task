"""
LLM client module.
Sends the sanitised function source to the local Ollama server
(OpenAI-compatible API) and returns raw test code.  No API key required.
"""

import re
import sys
from openai import OpenAI, APIError, APIConnectionError, RateLimitError

from config import (
    OLLAMA_BASE_URL,
    MODEL_NAME,
    TEMPERATURE,
    MAX_TOKENS,
    TOP_P,
    SEED,
    SYSTEM_PROMPT,
)


def _build_user_prompt(source_code: str) -> str:
    """Wrap the function source in a clear user message."""
    return (
        "Generate unit tests for the following Python function.\n"
        "Output ONLY the test code — nothing else.\n\n"
        f"{source_code}"
    )


def _strip_markdown_fences(text: str) -> str:
    """Remove ```python ... ``` fences the model may still emit."""
    text = re.sub(r"^```(?:python)?\s*\n?", "", text, flags=re.MULTILINE)
    text = re.sub(r"\n?```\s*$", "", text, flags=re.MULTILINE)
    return text.strip()


def generate_tests(source_code: str) -> str:
    """
    Call the LLM and return only the generated unit-test source code.

    Parameters
    ----------
    source_code : str
        Sanitised Python source containing the function under test.

    Returns
    -------
    str
        Valid Python unit-test code, or an error message starting with 'Error:'.
    """
    client = OpenAI(
        base_url=OLLAMA_BASE_URL,
        api_key="ollama",  # Ollama doesn't require a real key, but the client expects something
    )

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            top_p=TOP_P,
            seed=SEED,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": _build_user_prompt(source_code)},
            ],
        )
    except APIConnectionError:
        print("Error: Unable to reach the Ollama server. "
              "Make sure 'ollama serve' is running.",
              file=sys.stderr)
        sys.exit(1)
    except RateLimitError:
        print("Error: Rate limit hit. Please wait and retry.",
              file=sys.stderr)
        sys.exit(1)
    except APIError as exc:
        print(f"Error: Ollama API returned an error — {exc}", file=sys.stderr)
        sys.exit(1)

    raw: str = response.choices[0].message.content or ""
    raw = _strip_markdown_fences(raw)

    # If the model itself says "Error:" pass it through
    if raw.startswith("Error:"):
        return raw

    return raw
