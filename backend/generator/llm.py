"""LLM client: one primary provider (OpenAI, Anthropic, Gemini, OpenRouter). Configurable model and temperature."""

import os
from typing import Optional


def _get_provider() -> str:
    return os.environ.get("LLM_PROVIDER", "openai").lower()


def complete(
    system_prompt: str,
    user_prompt: str,
    model: Optional[str] = None,
    temperature: float = 0.2,
    max_tokens: int = 4096,
) -> str:
    """Single completion. Returns generated text. No training on user code."""
    provider = _get_provider()
    if provider == "openai":
        return _openai_complete(system_prompt, user_prompt, model, temperature, max_tokens)
    if provider == "anthropic":
        return _anthropic_complete(system_prompt, user_prompt, model, temperature, max_tokens)
    if provider == "gemini":
        return _gemini_complete(system_prompt, user_prompt, model, temperature, max_tokens)
    if provider == "openrouter":
        return _openrouter_complete(system_prompt, user_prompt, model, temperature, max_tokens)
    return _openai_complete(system_prompt, user_prompt, model, temperature, max_tokens)


def _openai_complete(
    system_prompt: str,
    user_prompt: str,
    model: Optional[str],
    temperature: float,
    max_tokens: int,
) -> str:
    try:
        from openai import OpenAI
    except ImportError:
        return "[Error: openai package not installed]"
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return "[Error: OPENAI_API_KEY not set]"
    client = OpenAI(api_key=api_key)
    model = model or os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    if resp.choices and resp.choices[0].message.content:
        return resp.choices[0].message.content
    return ""


def _anthropic_complete(
    system_prompt: str,
    user_prompt: str,
    model: Optional[str],
    temperature: float,
    max_tokens: int,
) -> str:
    try:
        import anthropic
    except ImportError:
        return "[Error: anthropic package not installed]"
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return "[Error: ANTHROPIC_API_KEY not set]"
    client = anthropic.Anthropic(api_key=api_key)
    model = model or os.environ.get("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
    resp = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
        temperature=temperature,
    )
    if resp.content and len(resp.content) > 0:
        return resp.content[0].text
    return ""


def _gemini_complete(
    system_prompt: str,
    user_prompt: str,
    model: Optional[str],
    temperature: float,
    max_tokens: int,
) -> str:
    try:
        import google.generativeai as genai
    except ImportError:
        return "[Error: google-generativeai package not installed]"
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return "[Error: GEMINI_API_KEY not set]"
    genai.configure(api_key=api_key)
    model_name = model or os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")
    gen_model = genai.GenerativeModel(
        model_name=model_name,
        system_instruction=system_prompt,
        generation_config=genai.types.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        ),
    )
    resp = gen_model.generate_content(user_prompt)
    if resp and resp.text:
        return resp.text
    return ""


def _openrouter_complete(
    system_prompt: str,
    user_prompt: str,
    model: Optional[str],
    temperature: float,
    max_tokens: int,
) -> str:
    """OpenRouter: OpenAI-compatible API at https://openrouter.ai/api/v1. Model format: e.g. openai/gpt-4o-mini."""
    try:
        from openai import OpenAI
    except ImportError:
        return "[Error: openai package not installed]"
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        return "[Error: OPENROUTER_API_KEY not set]"
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )
    model_id = model or os.environ.get("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    resp = client.chat.completions.create(
        model=model_id,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    if resp.choices and resp.choices[0].message.content:
        return resp.choices[0].message.content
    return ""
